"""The API's behavior, kept separate from HTTP so it can be tested directly."""
from __future__ import annotations

import logging
import os

from .comparison import build_results
from .extraction import SAMPLES, extract_quote, extraction_source
from .files import LINK_MINUTES, FileStore, pdf_path
from .ingestion import IngestionError, MAX_PDF_BYTES, extract_review_draft
from .models import (
    MAX_QUOTES_PER_COMPARISON,
    MIN_QUOTES_PER_COMPARISON,
    Comparison,
    ComparisonStatus,
    ConfirmQuoteRequest,
    ExtractedQuote,
    ExtractionReviewFlag,
    Quote,
    QuoteStatus,
    now_iso,
)
from .store import Store


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def _require_comparison(store: Store, user_id: str, comparison_id: str) -> Comparison:
    comparison = store.get_comparison(user_id, comparison_id)
    if comparison is None:
        raise ApiError(404, "Comparison not found")
    return comparison


def _require_quote(store: Store, user_id: str, quote_id: str) -> Quote:
    quote = store.get_quote(user_id, quote_id)
    if quote is None:
        raise ApiError(404, "Quote not found")
    return quote


def _mark_stale(comparison: Comparison) -> None:
    comparison.status = ComparisonStatus.draft
    comparison.results = None


def create_comparison(store: Store, user_id: str, title: str) -> Comparison:
    comparison = Comparison(userId=user_id, title=title.strip())
    store.save_comparison(comparison)
    return comparison


def get_comparison(store: Store, user_id: str, comparison_id: str) -> dict:
    comparison = _require_comparison(store, user_id, comparison_id)
    quotes = store.list_quotes(user_id, comparison_id)
    return {**comparison.model_dump(mode="json"), "quotes": [q.model_dump(mode="json") for q in quotes]}


def add_quote(store: Store, files: FileStore, user_id: str, comparison_id: str, file_name: str, pdf: bytes) -> Quote:
    comparison = _require_comparison(store, user_id, comparison_id)
    if not pdf.startswith(b"%PDF-"):
        raise ApiError(415, "QuoteLens reads PDF estimates only")
    if len(pdf) > MAX_PDF_BYTES:
        raise ApiError(413, "PDF is larger than 20 MB")
    position = len(comparison.quoteIds)
    if position >= MAX_QUOTES_PER_COMPARISON:
        raise ApiError(409, f"A comparison can hold up to {MAX_QUOTES_PER_COMPARISON} quotes")

    mode = os.getenv("QUOTELENS_EXTRACTION_MODE", "auto").strip().lower()
    if mode not in ("auto", "mock", "content_understanding"):
        raise ApiError(503, "Quote extraction is unavailable because its mode is misconfigured.")
    source = extraction_source() if mode == "auto" else mode
    quote = Quote(userId=user_id, comparisonId=comparison_id, fileName=file_name, extractionSource=source)
    quote.pdfBlobPath = pdf_path(user_id, comparison_id, quote.id)
    files.save(quote.pdfBlobPath, pdf)  # before the record, so a saved quote always has its file
    store.save_quote(quote)
    comparison.quoteIds.append(quote.id)
    _mark_stale(comparison)
    store.save_comparison(comparison)

    try:
        if mode == "content_understanding":
            extracted, draft = extract_review_draft(pdf)
            quote.extractionReviewFlags = [
                ExtractionReviewFlag.model_validate(flag) for flag in draft["review_flags"][:100]
            ]
            currency = draft["pricing"]["currency"]
            if currency and currency != "USD":
                quote.extractionReviewFlags.append(
                    ExtractionReviewFlag(field="CurrencyCode", reason="unsupported_comparison_currency")
                )
        elif mode == "mock":
            extracted = ExtractedQuote.model_validate(SAMPLES[position % len(SAMPLES)])
        else:
            extracted = extract_quote(file_name, pdf, position)
    except IngestionError as error:
        logging.warning("Content Understanding could not read a QuoteLens upload: %s", error)
        extracted = ExtractedQuote()
        quote.extractionSource = "failed"  # the web app shows its unreadable-PDF notice for this
        quote.extractionError = "Automatic extraction could not read this PDF. Open the PDF and enter the quote details manually."
    except Exception:
        logging.exception("Extraction failed for quote %s", quote.id)
        extracted = ExtractedQuote(notes="QuoteLens could not read this PDF. Enter its details.")
        quote.extractionSource = "failed"
    quote = quote.model_copy(update={**dict(extracted), "status": QuoteStatus.details_ready, "extractedAt": now_iso()})
    store.save_quote(quote)
    return quote


def get_pdf_link(store: Store, files: FileStore, user_id: str, quote_id: str) -> dict:
    quote = _require_quote(store, user_id, quote_id)
    if not quote.pdfBlobPath:
        raise ApiError(404, "The original PDF for this quote was not saved")
    return {"url": files.link(quote.pdfBlobPath, quote.fileName), "expiresInMinutes": LINK_MINUTES}


def get_status(store: Store, user_id: str, comparison_id: str) -> dict:
    _require_comparison(store, user_id, comparison_id)
    quotes = store.list_quotes(user_id, comparison_id)
    return {
        "comparisonId": comparison_id,
        "files": [{"quoteId": q.id, "fileName": q.fileName, "status": q.status.value} for q in quotes],
        "readyForReview": bool(quotes) and all(q.status != QuoteStatus.reading for q in quotes),
    }


def confirm_quote(store: Store, user_id: str, quote_id: str, reviewed: ConfirmQuoteRequest) -> Quote:
    quote = _require_quote(store, user_id, quote_id)
    if quote.status in (QuoteStatus.reading, QuoteStatus.failed):
        raise ApiError(409, "This quote has no extracted details to confirm")
    confirmed = quote.model_copy(update={**dict(reviewed), "status": QuoteStatus.confirmed, "confirmedAt": now_iso()})
    store.save_quote(confirmed)
    comparison = _require_comparison(store, user_id, quote.comparisonId)
    if comparison.results is not None:
        _mark_stale(comparison)
        store.save_comparison(comparison)
    return confirmed


def build_comparison(store: Store, user_id: str, comparison_id: str) -> Comparison:
    comparison = _require_comparison(store, user_id, comparison_id)
    quotes = store.list_quotes(user_id, comparison_id)
    confirmed = [q for q in quotes if q.status == QuoteStatus.confirmed]
    if len(confirmed) != len(quotes):
        raise ApiError(409, "Confirm every quote before comparing")
    if len(confirmed) < MIN_QUOTES_PER_COMPARISON:
        raise ApiError(409, f"A comparison needs at least {MIN_QUOTES_PER_COMPARISON} quotes")
    comparison.results = build_results(confirmed)
    comparison.status = ComparisonStatus.ready
    store.save_comparison(comparison)
    return comparison
