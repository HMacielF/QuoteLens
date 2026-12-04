import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from quotelens import ingestion
from quotelens.__main__ import main
from quotelens.normalization import normalize

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic-cu-response.json"
ENDPOINT = "https://example.cognitiveservices.azure.com"
LOCATION = f"{ENDPOINT}/contentunderstanding/analyzerResults/example?api-version=2025-11-01"
PDF = b"%PDF-1.7\n"


@pytest.fixture
def response():
    return json.loads(FIXTURE.read_text())


@pytest.fixture
def azure(monkeypatch):
    monkeypatch.setenv("QUOTELENS_CU_ENDPOINT", ENDPOINT)
    monkeypatch.setenv("QUOTELENS_CU_ANALYZER_ID", "test-analyzer")
    monkeypatch.setenv("QUOTELENS_CU_KEY", "mock-key")
    monkeypatch.setattr(ingestion.time, "sleep", lambda _: None)
    request = Mock()
    monkeypatch.setattr(ingestion.requests, "request", request)
    return request


def test_normalize_sample(response):
    draft = normalize(response)
    assert draft["quote_id"] == "30781"
    assert draft["quote_date"] == "2025-10-01"
    assert draft["vendor"]["name"] == "Architecture Stones"
    assert draft["material"]["square_feet"] == 14.2
    assert draft["material"]["sink_cutout_count"] == 2
    assert draft["pricing"] == {
        "subtotal": 2642.40, "tax": 137.54, "total": 2779.94,
        "currency": "USD", "effective_cost_per_sqft": 195.77,
    }
    assert [row["description"] for row in draft["line_items"]] == ["Countertop bundle", "Backsplash"]
    assert draft["line_items"][1]["quantity"] == 3
    assert draft["line_items"][1]["unit"] == "sq ft"
    assert draft["services"]["sink_cutout"] == "included"
    assert draft["services"]["sink_included"] == "not_specified"
    assert draft["services"]["plumbing"] == "not_specified"
    assert draft["services"]["delivery"] == "excluded"
    assert draft["services"]["installation"] == "not_specified"
    assert draft["needs_review"]
    assert draft["field_metadata"]["InstallationStatus"]["original_value"] == "included"
    assert draft["field_metadata"]["InstallationStatus"]["evidence_text"] == ["Install scheduled next week."]
    backend_draft = ingestion.to_review_draft(draft)
    assert backend_draft.totalPrice == 2779.94
    assert backend_draft.services.sinkCutout.status == "included"


def test_missing_fields(response):
    response["result"]["contents"][0]["fields"] = {}
    draft = normalize(response)
    assert draft["material"]["square_feet"] is None
    assert draft["pricing"]["total"] is None
    assert set(draft["services"].values()) == {"not_specified"}
    assert draft["needs_review"]


@pytest.mark.parametrize("body", [[], {}, {"status": "Failed"}, {"status": "Succeeded", "result": {"contents": [{}]}}])
def test_malformed_response(body):
    with pytest.raises(ValueError):
        normalize(body)


def test_review_flags(response):
    fields = response["result"]["contents"][0]["fields"]
    fields["VendorName"]["confidence"] = 0.7
    fields["InstallationStatus"]["valueString"] = "possibly"
    fields["SquareFootage"]["valueNumber"] = -10
    fields["SubtotalAmount"]["valueString"] = "$2,642.4.0"
    fields["TotalTaxAmount"]["valueNumber"] = 1
    fields["SinkCutoutCount"]["valueInteger"] = 1.5
    draft = normalize(response)
    assert draft["services"]["installation"] == "not_specified"
    reasons = {(flag["field"], flag["reason"]) for flag in draft["review_flags"]}
    assert ("VendorName", "low_confidence") in reasons
    assert ("InstallationStatus", "unsupported_service_status") in reasons
    for field in ("SquareFootage", "SubtotalAmount", "SinkCutoutCount"):
        assert (field, "invalid_number") in reasons
    fields["SubtotalAmount"]["valueString"] = "$2,642.40"
    reasons = normalize(response, threshold=0.6)["review_flags"]
    assert {"field": "TotalAmount", "reason": "subtotal_tax_mismatch"} in reasons
    assert all(flag["reason"] != "low_confidence" for flag in reasons)


@pytest.mark.parametrize("pdf", [b"", b"not pdf", PDF + b"0" * ingestion.MAX_PDF_BYTES])
def test_pdf_validation(pdf, azure):
    with pytest.raises(ingestion.IngestionError, match="Supply a PDF"):
        ingestion.analyze_pdf(pdf)
    azure.assert_not_called()


def test_submit_poll_and_save(response, azure, tmp_path):
    azure.side_effect = [
        Mock(status_code=202, headers={"Operation-Location": LOCATION}),
        Mock(status_code=200, headers={}, json=lambda: {"status": "Running"}),
        Mock(status_code=200, headers={}, json=lambda: response),
    ]
    pdf = tmp_path / "quote.pdf"
    pdf.write_bytes(PDF)
    output = tmp_path / "quote.json"
    assert main(["analyze", str(pdf), "--output", str(output)]) == 0
    assert json.loads(output.with_suffix(".raw.json").read_text()) == response
    assert json.loads(output.read_text())["quote_id"] == "30781"
    assert [call.args[0] for call in azure.call_args_list] == ["POST", "GET", "GET"]
    assert azure.call_args_list[0].kwargs["data"] == PDF
    assert azure.call_args_list[0].kwargs["headers"]["Content-Type"] == "application/pdf"


@pytest.mark.parametrize("failure,message", [(Mock(status_code=403), "HTTP 403"), (requests.Timeout(), "timed out")])
def test_api_errors(azure, failure, message):
    azure.side_effect = [failure]
    with pytest.raises(ingestion.IngestionError, match=message):
        ingestion.analyze_pdf(PDF)


def test_unsafe_poll_location(azure):
    azure.return_value = Mock(status_code=202, headers={"Operation-Location": "https://example.com"})
    with pytest.raises(ingestion.IngestionError, match="invalid operation location"):
        ingestion.analyze_pdf(PDF)
    azure.assert_called_once()


def test_polling_deadline(azure):
    azure.return_value = Mock(status_code=202, headers={"Operation-Location": LOCATION, "Retry-After": "60"})
    with pytest.raises(ingestion.IngestionError, match="timed out"):
        ingestion.analyze_pdf(PDF, timeout=1)
    azure.assert_called_once()


def test_service_span_cannot_hide_qualifier(response):
    document = response["result"]["contents"][0]
    document["markdown"] = "Installation included only when purchased separately."
    document["fields"]["InstallationStatus"]["spans"] = [
        {"offset": 0, "length": len("Installation included")}
    ]
    assert normalize(response)["services"]["installation"] == "not_specified"


@pytest.mark.parametrize("analyzer_status", ["excluded", "extra"])
def test_separately_billed_service_is_extra_not_excluded(response, analyzer_status):
    document = response["result"]["contents"][0]
    line = "Installation: additional charge"
    document["markdown"] = line
    document["fields"]["InstallationStatus"] = {
        "type": "string", "valueString": analyzer_status, "spans": [{"offset": 0, "length": len(line)}]
    }
    assert normalize(response)["services"]["installation"] == "extra"


def test_nested_currency_fields_from_saved_analyzer(response):
    def money(amount, code="USD"):
        return {"type": "object", "valueObject": {
            "Amount": {"type": "number", "valueNumber": amount, "confidence": 0.7},
            "CurrencyCode": {"type": "string", "valueString": code},
        }}

    fields = response["result"]["contents"][0]["fields"]
    del fields["CurrencyCode"]
    fields.update(SubtotalAmount=money(2642.40), TotalTaxAmount=money(137.54), TotalAmount=money(2779.94))
    row = fields["LineItems"]["valueArray"][0]["valueObject"]
    row["QuantityUnit"] = row.pop("Unit")
    row["TotalAmount"] = money(2779.94)
    row["UnitPrice"] = money(200)
    draft = normalize(response)
    assert draft["pricing"]["currency"] == "USD"
    assert draft["pricing"]["total"] == 2779.94
    assert draft["pricing"]["effective_cost_per_sqft"] == 195.77
    assert draft["line_items"][0]["unit"] == "sq ft"
    assert draft["line_items"][0]["total"] == 2779.94
    assert draft["line_items"][0]["total_currency"] == "USD"
    assert {"field": "TotalAmount.Amount", "reason": "low_confidence"} in draft["review_flags"]
    fields["TotalTaxAmount"] = money(137.54, "CAD")
    draft = normalize(response)
    assert draft["pricing"]["currency"] is None
    assert draft["pricing"]["effective_cost_per_sqft"] is None
    assert {"field": "CurrencyCode", "reason": "conflicting_currencies"} in draft["review_flags"]


def test_live_upload_route_requires_review_before_comparing(response, monkeypatch):
    import azure.functions as func

    import function_app
    from quotelens import service
    from quotelens.files import MemoryFileStore
    from quotelens.models import ConfirmQuoteRequest, ExtractedQuote
    from quotelens.store import MemoryStore

    store, files = MemoryStore(), MemoryFileStore()
    monkeypatch.setattr(function_app, "_store", store)
    monkeypatch.setattr(function_app, "_files", files)
    monkeypatch.setenv("ALLOW_DEV_USER", "true")
    monkeypatch.delenv("WEBSITE_AUTH_ENABLED", raising=False)
    monkeypatch.setenv("QUOTELENS_EXTRACTION_MODE", "content_understanding")
    analyze = Mock(return_value=response)

    def analyze_after_storage(pdf, **kwargs):
        assert pdf == PDF
        assert len(files.files) == analyze.call_count + 1
        return analyze(pdf, **kwargs)

    monkeypatch.setattr(ingestion, "analyze_pdf", analyze_after_storage)
    user = "owner"
    comparison = service.create_comparison(store, user, "Vanity")
    handler = next(fn.get_user_function() for fn in function_app.app.get_functions() if fn.get_function_name() == "extract_quote")
    uploads = []
    for position in (1, 2):
        request = func.HttpRequest(
            "POST", f"http://localhost/api/comparisons/{comparison.id}/quotes",
            headers={"x-user-id": user, "x-file-name": f"estimate-{position}.pdf"},
            route_params={"id": comparison.id}, body=PDF,
        )
        result = handler(request)
        assert result.status_code == 201
        quote = json.loads(result.get_body())
        assert quote["extractionSource"] == "content_understanding"
        assert quote["status"] == "details_ready"
        assert quote["totalPrice"] == 2779.94
        assert quote["services"]["installation"]["status"] == "not_specified"
        assert {"field": "InstallationStatus", "reason": "installation_uncertain", "detail": None} in quote["extractionReviewFlags"]
        uploads.append(quote)
    assert analyze.call_count == 2
    with pytest.raises(service.ApiError, match="Confirm every quote"):
        service.build_comparison(store, user, comparison.id)
    for position, quote in enumerate(uploads):
        edited = ExtractedQuote.model_validate(quote).model_dump()
        edited["totalPrice"] = 2600 + 100 * position
        service.confirm_quote(store, user, quote["id"], ConfirmQuoteRequest.model_validate(edited))
    results = service.build_comparison(store, user, comparison.id).results
    assert results.lowestStatedQuoteIds == [uploads[0]["id"]]
    assert results.priceDifference == 100


def test_unavailable_analyzer_leaves_pdf_and_manual_review_draft(monkeypatch):
    from quotelens import service
    from quotelens.files import MemoryFileStore
    from quotelens.store import MemoryStore

    store, files = MemoryStore(), MemoryFileStore()
    monkeypatch.setenv("QUOTELENS_EXTRACTION_MODE", "content_understanding")
    analyze = Mock(side_effect=ingestion.IngestionError("Azure analysis request timed out."))
    monkeypatch.setattr(ingestion, "analyze_pdf", analyze)
    comparison = service.create_comparison(store, "owner", "Vanity")
    draft = service.add_quote(store, files, "owner", comparison.id, "quote.pdf", PDF)
    assert files.files[draft.pdfBlobPath] == PDF
    assert draft.status == "details_ready"
    assert draft.totalPrice is None
    assert "enter the quote details manually" in draft.extractionError
    assert draft.extractionSource == "failed"
    analyze.assert_called_once()


def test_document_intelligence_fills_missing_fields_and_surfaces_conflicting_total(response, monkeypatch):
    fields = response["result"]["contents"][0]["fields"]
    del fields["VendorName"]
    fields["TotalAmount"]["confidence"] = 0.5
    monkeypatch.setenv("QUOTELENS_DI_ENDPOINT", ENDPOINT)
    monkeypatch.setattr(ingestion, "analyze_pdf", Mock(return_value=response))
    analyze = Mock(return_value={"status": "succeeded", "analyzeResult": {"documents": [{"fields": {
        "VendorName": {"confidence": 0.96, "valueString": "Architecture Stones"},
        "InvoiceTotal": {"confidence": 0.95, "valueCurrency": {"amount": 2700, "currencyCode": "USD"}},
    }}]}})
    monkeypatch.setattr(ingestion, "_submit_pdf", analyze)

    review, draft = ingestion.extract_review_draft(PDF)
    assert review.contractor.name == "Architecture Stones"
    assert review.totalPrice == 2779.94
    flag = next(item for item in draft["review_flags"] if item["reason"] == "extraction_disagreement")
    assert "USD 2779.94" in flag["detail"] and "USD 2700.0" in flag["detail"]
    assert analyze.call_args.args[2].endswith("prebuilt-invoice:analyze")

    del fields["TotalAmount"]["confidence"]
    fields["VendorName"] = {"type": "string", "valueString": "Architecture Stones"}
    analyze.reset_mock()
    ingestion.extract_review_draft(PDF)
    analyze.assert_not_called()
