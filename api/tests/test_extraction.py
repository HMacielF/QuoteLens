import json

import pytest

from quotelens import ai_extraction, service
from quotelens.extraction import SAMPLES
from quotelens.files import MemoryFileStore
from quotelens.models import ExtractedQuote, QuoteStatus
from quotelens.store import MemoryStore

PDF = b"%PDF-1.7 test"


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setenv("EXTRACTION_ENDPOINT", "https://example.openai.azure.com")
    monkeypatch.setenv("EXTRACTION_DEPLOYMENT", "test-model")


def reply(data):
    return {"status": "completed", "output": [
        {"type": "reasoning"},
        {"type": "message", "content": [{"type": "output_text", "text": json.dumps(data)}]},
    ]}


def upload():
    store = MemoryStore()
    comparison = service.create_comparison(store, "u1", "Kitchen")
    return service.add_quote(store, MemoryFileStore(), "u1", comparison.id, "q.pdf", PDF)


def test_model_result_is_used_and_bad_numbers_are_dropped(configured, monkeypatch):
    data = ExtractedQuote.model_validate(SAMPLES[0]).model_dump(mode="json")
    data.update(totalPrice=1234.5, squareFootage=0, lineItems=[{"description": "Free sink", "price": -320}])
    sent = {}
    monkeypatch.setattr(ai_extraction, "_send", lambda body: sent.update(body) or reply(data))

    quote = upload()

    assert (quote.totalPrice, quote.squareFootage, quote.lineItems[0].price) == (1234.5, None, None)
    assert quote.extractionSource == "model"
    assert sent["store"] is False and sent["model"] == "test-model"


def test_unreadable_pdf_leaves_an_empty_quote_to_fill_in(configured, monkeypatch):
    def boom(body):
        raise OSError("service down")

    monkeypatch.setattr(ai_extraction, "_send", boom)

    quote = upload()

    assert quote.status == QuoteStatus.details_ready
    assert quote.extractionSource == "failed"
    assert quote.totalPrice is None and quote.contractor.name == ""


def test_schema_covers_every_extracted_field():
    assert set(ai_extraction.SCHEMA["properties"]) == set(ExtractedQuote.model_fields)


def test_mock_is_used_without_settings(monkeypatch):
    monkeypatch.delenv("EXTRACTION_ENDPOINT", raising=False)
    assert upload().extractionSource == "mock"
