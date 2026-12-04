"""Azure Content Understanding transport and QuoteLens review-draft adapter."""
from __future__ import annotations

import os
import re
import time
from urllib.parse import urlsplit

import requests
from azure.core.exceptions import AzureError
from azure.identity import DefaultAzureCredential

from .models import ExtractedQuote
from .normalization import normalize, number

API_VERSION = "2025-11-01"
MAX_PDF_BYTES = 20 * 1024 * 1024


class IngestionError(Exception):
    """An error message safe to present to a caller."""


def validate_pdf(pdf: bytes) -> None:
    if len(pdf) > MAX_PDF_BYTES or not pdf.startswith(b"%PDF-"):
        raise IngestionError("Supply a PDF with a valid header and a size of at most 20 MB.")


def analyze_pdf(pdf: bytes, *, timeout: float = 120) -> dict:
    """Submit once and return the full terminal response. Submission may incur charges."""
    validate_pdf(pdf)
    endpoint = os.getenv("QUOTELENS_CU_ENDPOINT", "").strip().rstrip("/")
    analyzer = os.getenv("QUOTELENS_CU_ANALYZER_ID", "").strip()
    if not re.fullmatch(r"https://[a-zA-Z0-9-]+\.(?:cognitiveservices\.azure\.com|services\.ai\.azure\.com)", endpoint):
        raise IngestionError("Set QUOTELENS_CU_ENDPOINT to the Azure AI Services resource HTTPS endpoint.")
    if not re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", analyzer):
        raise IngestionError("Set QUOTELENS_CU_ANALYZER_ID to the existing analyzer ID.")

    return _submit_pdf(
        pdf, endpoint, f"/contentunderstanding/analyzers/{analyzer}:analyzeBinary",
        r"/contentunderstanding/analyzerResults/[a-zA-Z0-9._-]+",
        {"api-version": API_VERSION, "stringEncoding": "codePoint"},
        os.getenv("QUOTELENS_CU_KEY"), timeout,
    )


def _submit_pdf(pdf, endpoint, submit_path, result_pattern, params, key, timeout) -> dict:
    credential = None if key else DefaultAzureCredential()
    deadline = time.monotonic() + timeout

    def request(method: str, url: str, *, headers: dict | None = None, **kwargs) -> requests.Response:
        try:
            auth = (
                {"Ocp-Apim-Subscription-Key": key}
                if key
                else {"Authorization": "Bearer " + credential.get_token(
                    "https://cognitiveservices.azure.com/.default"
                ).token}
            )
        except AzureError:
            raise IngestionError("Azure authentication failed. Check Azure CLI login or managed identity.") from None
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise IngestionError("Azure analysis timed out.")
        try:
            response = requests.request(
                method, url, headers={**(headers or {}), **auth}, timeout=min(30, remaining),
                allow_redirects=False, **kwargs
            )
        except requests.Timeout:
            raise IngestionError("Azure analysis request timed out.") from None
        except requests.RequestException:
            raise IngestionError("Could not connect to the Azure analysis service.") from None
        expected = 202 if method == "POST" else 200
        if response.status_code != expected:
            raise IngestionError(f"Azure returned HTTP {response.status_code}. Check analyzer configuration and access.")
        return response

    try:
        response = request(
            "POST", endpoint + submit_path, params=params,
            headers={"Content-Type": "application/pdf"}, data=pdf,
        )
        location = response.headers.get("Operation-Location", "")
        parsed = urlsplit(location)
        if (
            f"{parsed.scheme}://{parsed.netloc}" != endpoint
            or not re.fullmatch(result_pattern, parsed.path)
        ):
            raise IngestionError("Azure returned an invalid operation location.")
        while True:
            retry_after = response.headers.get("Retry-After", "")
            delay = int(retry_after) if retry_after.isascii() and retry_after.isdigit() else 1
            remaining = deadline - time.monotonic()
            if remaining <= 0 or delay >= remaining:
                raise IngestionError("Azure analysis timed out.")
            time.sleep(max(0.1, delay))
            response = request("GET", location)
            try:
                body = response.json()
            except ValueError:
                raise IngestionError("Azure returned invalid JSON.") from None
            status = body.get("status") if isinstance(body, dict) else None
            status = status.casefold() if isinstance(status, str) else None
            if status in ("succeeded", "failed", "canceled"):
                return body
            if status not in ("running", "notstarted"):
                raise IngestionError("Azure returned an unknown analysis status.")
    finally:
        if credential is not None:
            credential.close()


def to_review_draft(data: dict) -> ExtractedQuote:
    """Map the normalized result to the existing API's editable draft fields."""
    vendor, material, pricing = data["vendor"], data["material"], data["pricing"]
    services = {
        "installation": "installation",
        "removal": "tearOut",
        "sink_cutout": "sinkCutout",
        "backsplash": "backsplash",
    }
    return ExtractedQuote.model_validate({
        "contractor": {"name": vendor["name"] or ""},
        "quoteNumber": data["quote_id"] or "",
        "quoteDate": data["quote_date"] or "",
        "materialType": material["type"] or "",
        "color": material["name"] or "",
        "edgeProfile": material["edge_type"] or "",
        "squareFootage": material["square_feet"],
        "totalPrice": pricing["total"] if pricing["currency"] == "USD" else None,
        "services": {target: {"status": data["services"][source]} for source, target in services.items()},
        "lineItems": [
            {"description": row["description"], "price": row["total"] if (row["total"] or 0) >= 0 else None}
            for row in data["line_items"] if row["description"]
        ],
    })


def extract_review_draft(pdf: bytes, *, threshold: float = 0.8, timeout: float = 120) -> tuple[ExtractedQuote, dict]:
    """Backend entry point. The caller must keep the result in the review stage."""
    deadline = time.monotonic() + timeout
    response = analyze_pdf(pdf, timeout=timeout)
    try:
        normalized = normalize(response, threshold=threshold)
        supplement_invoice(pdf, normalized, threshold=threshold, timeout=deadline - time.monotonic())
        return to_review_draft(normalized), normalized
    except ValueError:
        raise IngestionError("Azure did not return a usable quote draft.") from None


def supplement_invoice(pdf: bytes, draft: dict, *, threshold: float, timeout: float) -> None:
    """Use Document Intelligence for missing or uncertain standard draft fields."""
    endpoint = os.getenv("QUOTELENS_DI_ENDPOINT", "").strip().rstrip("/")
    if not endpoint:
        return

    vendor, pricing = draft["vendor"], draft["pricing"]
    fields = (
        ("VendorName", "VendorName", vendor, "name", "valueString"),
        ("InvoiceId", "InvoiceId", draft, "quote_id", "valueString"),
        ("TotalAmount", "InvoiceTotal", pricing, "total", "valueCurrency"),
    )
    flags = draft["review_flags"]
    pending = [
        field for field in fields if field[2][field[3]] is None
        or any(
            flag["reason"] in {"low_confidence", "invalid_confidence"}
            and flag["field"].split(".")[0] == field[0] for flag in flags
        )
        or (field[0] == "TotalAmount" and pricing["currency"] is None)
    ]
    if not pending:
        return

    try:
        if timeout <= 0 or not re.fullmatch(r"https://[a-zA-Z0-9-]+\.cognitiveservices\.azure\.com", endpoint):
            raise IngestionError("Document Intelligence endpoint or time budget is unavailable.")
        result = _submit_pdf(
            pdf, endpoint, "/documentintelligence/documentModels/prebuilt-invoice:analyze",
            r"/documentintelligence/documentModels/prebuilt-invoice/analyzeResults/[a-zA-Z0-9._-]+",
            {"api-version": "2024-11-30"}, os.getenv("QUOTELENS_DI_KEY"), min(timeout, 45),
        )
        documents = result["analyzeResult"]["documents"]
        if result["status"].casefold() != "succeeded" or len(documents) != 1:
            raise IngestionError("Document Intelligence did not return one invoice.")
        invoice = documents[0]["fields"]
        if not isinstance(invoice, dict):
            raise IngestionError("Document Intelligence returned invalid invoice fields.")
    except (IngestionError, KeyError, TypeError, AttributeError, IndexError):
        flags.append({"field": "Document Intelligence", "reason": "secondary_extraction_unavailable"})
        draft["needs_review"] = True
        return

    for primary, secondary, target, key, value_type in pending:
        field = invoice.get(secondary)
        if not isinstance(field, dict):
            continue
        confidence = field.get("confidence")
        if type(confidence) not in (int, float) or not threshold <= confidence <= 1:
            continue
        value = field.get(value_type)
        currency = None
        if primary == "TotalAmount":
            if not isinstance(value, dict):
                continue
            currency = value.get("currencyCode")
            value = number(value.get("amount"))
            if value is None or value <= 0 or not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
                continue
        elif not isinstance(value, str) or not value.strip():
            continue
        else:
            value = value.strip()

        current = target[key]
        current_currency = pricing["currency"]
        if (current is not None and current != value) or (currency and current_currency and current_currency != currency):
            original = f"{current_currency or ''} {current}".strip() if currency else str(current)
            candidate = f"{currency} {value}" if currency else str(value)
            flags.append({
                "field": primary, "reason": "extraction_disagreement",
                "detail": f"Content Understanding: {original[:160]}. Document Intelligence: {candidate[:160]}.",
            })
        elif currency and any(flag["reason"] == "conflicting_currencies" for flag in flags):
            continue
        elif current is None or (currency and current_currency is None):
            target[key] = value
            if currency:
                pricing["currency"] = currency
                area = draft["material"]["square_feet"]
                if area:
                    cost = number(value / area)
                    pricing["effective_cost_per_sqft"] = round(cost, 2) if cost is not None else None
                if pricing["subtotal"] is not None and pricing["tax"] is not None:
                    if abs(round(pricing["subtotal"] + pricing["tax"] - value, 2)) > 0.01:
                        flags.append({"field": primary, "reason": "subtotal_tax_mismatch"})
            resolved = {primary, "CurrencyCode"} if currency else {primary}
            flags[:] = [
                flag for flag in flags
                if not (flag["field"] in resolved and flag["reason"] == "missing_required")
            ]
            flags.append({"field": primary, "reason": "secondary_extraction_value"})
    draft["needs_review"] = bool(flags)
