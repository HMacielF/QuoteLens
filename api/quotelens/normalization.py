"""Normalize Content Understanding fields without inferring missing quote terms."""
from __future__ import annotations

import math
import re
from decimal import Decimal, localcontext

SERVICE_FIELDS = {
    "installation": "InstallationStatus", "removal": "RemovalStatus",
    "sink_cutout": "SinkCutoutStatus", "backsplash": "BacksplashStatus",
    "plumbing": "PlumbingStatus", "delivery": "DeliveryStatus",
    "edge_finishing": "EdgeFinishingStatus", "sink_included": "SinkIncludedStatus",
}
SERVICE_TERMS = {
    "installation": r"install(?:ation)?", "removal": r"removal|tear[ -]?out",
    "sink_cutout": r"sink cut[ -]?outs?", "backsplash": r"backsplash",
    "plumbing": r"plumbing", "delivery": r"delivery",
    "edge_finishing": r"edge finish(?:ing)?", "sink_included": r"(?:physical )?sink",
}
STATUS_TERMS = {
    "included": r"included(?: in (?:the )?(?:quoted )?(?:price|total))?",
    "excluded": r"excluded|not included",
    "extra": r"(?:an )?(?:additional|extra|separate) charge|charged separately",
}
STATUSES = ("included", "extra", "excluded", "not_specified")
VALUE_TYPES = {
    "string": "valueString", "date": "valueDate", "time": "valueTime",
    "number": "valueNumber", "integer": "valueInteger", "boolean": "valueBoolean",
    "array": "valueArray", "object": "valueObject", "json": "valueJson",
}


def field_value(field: dict):
    return field.get(VALUE_TYPES.get(field.get("type"), ""))


def text(value) -> str | None:
    return (value.strip() or None) if isinstance(value, str) else None


def number(value, *, currency: bool = False) -> float | None:
    if isinstance(value, str):
        value = value.strip()
        if currency and value.startswith("$"):
            value = value[1:].strip()
        if not re.fullmatch(r"-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", value):
            return None
        value = value.replace(",", "")
    elif type(value) not in (int, float):
        return None
    try:
        result = float(value)
    except (ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def normalize(response: dict, *, threshold: float = 0.8) -> dict:
    if not 0 <= threshold <= 1:
        raise ValueError("Confidence threshold must be between zero and one.")
    result = response.get("result") if isinstance(response, dict) else None
    contents = result.get("contents") if isinstance(result, dict) else None
    if not isinstance(response, dict) or response.get("status") != "Succeeded":
        raise ValueError("Azure analysis did not succeed.")
    if not isinstance(contents, list) or len(contents) != 1 or not isinstance(contents[0], dict):
        raise ValueError("Expected one Azure document result.")
    document = contents[0]
    fields = document.get("fields")
    encoding = result.get("stringEncoding", "codePoint")
    if not isinstance(fields, dict):
        raise ValueError("Azure document result is missing its structured fields.")

    flags = []
    metadata = {}
    evidence_lines = {}

    def flag(field: str, reason: str) -> None:
        flags.append({"field": field, "reason": reason})

    def read(name: str, container: dict = fields, *, path: str | None = None):
        path = path or name
        field = container.get(name)
        if field is None:
            return None
        if not isinstance(field, dict) or not isinstance(field.get("type"), str) or field["type"] not in VALUE_TYPES:
            flag(path, "malformed_field")
            return None
        value = field_value(field)
        confidence = field.get("confidence")
        if confidence is not None:
            if type(confidence) not in (int, float) or not 0 <= confidence <= 1:
                flag(path, "invalid_confidence")
                confidence = None
            elif confidence < threshold:
                flag(path, "low_confidence")
        spans = field.get("spans")
        markdown = document.get("markdown")
        snippets = []
        lines = []
        if encoding == "codePoint" and isinstance(markdown, str) and isinstance(spans, list):
            for span in spans:
                if isinstance(span, dict):
                    offset, length = span.get("offset"), span.get("length")
                    if type(offset) is int and type(length) is int and 0 <= offset < offset + length <= len(markdown):
                        end = offset + length
                        snippets.append(markdown[offset:end])
                        line_start = markdown.rfind("\n", 0, offset) + 1
                        line_end = markdown.find("\n", end)
                        lines.append(markdown[line_start:] if line_end < 0 else markdown[line_start:line_end])
        evidence_lines[path] = lines
        metadata[path] = {
            "original_value": value, "confidence": confidence,
            "source": field.get("source"), "spans": spans, "evidence_text": snippets,
        }
        return value

    def read_text(name: str, *, identifier: bool = False) -> str | None:
        value = read(name)
        if identifier and type(value) is int:
            return str(value)
        parsed = text(value)
        if value is not None and parsed is None:
            flag(name, "invalid_text")
        return parsed

    def read_money(name: str, container: dict = fields, *, path: str | None = None):
        path = path or name
        value = read(name, container, path=path)
        if isinstance(value, dict):
            return (
                read("Amount", value, path=f"{path}.Amount"),
                read("CurrencyCode", value, path=f"{path}.CurrencyCode"),
            )
        return value, None

    def read_number(name: str, *, positive: bool = False, integer: bool = False) -> float | None:
        value = read(name)
        if value is None:
            return None
        parsed = number(value)
        if parsed is None or parsed < 0 or (positive and parsed == 0) or (integer and not parsed.is_integer()):
            flag(name, "invalid_number")
            return None
        return parsed

    quote_id = read_text("InvoiceId", identifier=True)
    vendor_name = read_text("VendorName")
    area = read_number("SquareFootage", positive=True)
    cutouts = read_number("SinkCutoutCount", integer=True)
    prices = {}
    codes = {"CurrencyCode": read("CurrencyCode")}
    for name in ("SubtotalAmount", "TotalTaxAmount", "TotalAmount"):
        value, code = read_money(name)
        parsed = number(value, currency=True)
        if value is not None and (parsed is None or parsed < 0 or (name == "TotalAmount" and parsed == 0)):
            flag(name, "invalid_number")
            parsed = None
        prices[name] = parsed
        codes[f"{name}.CurrencyCode"] = code
    subtotal, tax, total = (prices[name] for name in ("SubtotalAmount", "TotalTaxAmount", "TotalAmount"))
    currencies = set()
    for path, code in codes.items():
        if code is not None:
            if isinstance(code, str) and re.fullmatch(r"[A-Za-z]{3}", code.strip()):
                currencies.add(code.strip().upper())
            else:
                flag(path, "invalid_currency_code")
    if len(currencies) > 1:
        flag("CurrencyCode", "conflicting_currencies")
    currency = next(iter(currencies)) if len(currencies) == 1 else None
    for name, value in (
        ("VendorName", vendor_name), ("InvoiceId", quote_id), ("SquareFootage", area),
        ("TotalAmount", total), ("CurrencyCode", currency),
    ):
        if value is None:
            flag(name, "missing_required")
    effective = None
    with localcontext() as context:
        context.prec = 34
        if len(currencies) <= 1 and subtotal is not None and tax is not None and total is not None:
            if abs(Decimal(str(subtotal)) + Decimal(str(tax)) - Decimal(str(total))) > Decimal("0.01"):
                flag("TotalAmount", "subtotal_tax_mismatch")
        if len(currencies) <= 1 and total is not None and area is not None:
            ratio = float(Decimal(str(total)) / Decimal(str(area)))
            if math.isfinite(ratio):
                effective = round(ratio, 2)
            else:
                flag("SquareFootage", "invalid_effective_cost")

    services = {}
    for service, name in SERVICE_FIELDS.items():
        raw = read(name)
        status = text(raw)
        status = status.casefold() if status else None
        if status not in (*STATUSES, None) or (raw is not None and status is None):
            flag(name, "unsupported_service_status")
        if status in ("included", "extra", "excluded"):
            term = SERVICE_TERMS[service]
            lines = evidence_lines[name]
            grounded = [
                candidate
                for candidate, wording in STATUS_TERMS.items()
                if any(re.fullmatch(
                    rf"(?:{term})(?:\s*[:–—-]\s*|\s+(?:is |are )?)(?:{wording})[.!]?",
                    line.strip(), flags=re.IGNORECASE,
                ) for line in lines)
            ]
            # The analyzer may call a separately billed service "excluded"; the quote's wording wins.
            if grounded == ["extra"] and status == "excluded":
                status = "extra"
            if grounded != [status]:
                flag(name, "unverified_service_evidence")
                status = None
        if service == "installation" and status not in ("included", "extra", "excluded"):
            flag(name, "installation_uncertain")
        services[service] = status if status in STATUSES else "not_specified"

    rows = read("LineItems")
    line_items = []
    if rows is not None and not isinstance(rows, list):
        flag("LineItems", "invalid_line_items")
    for index, item in enumerate(rows if isinstance(rows, list) else []):
        path = f"LineItems[{index}]"
        if not isinstance(item, dict) or item.get("type") != "object" or not isinstance(item.get("valueObject"), dict):
            flag(path, "invalid_line_item")
            continue
        item_fields = item["valueObject"]
        row = {}
        for output, name in (
            ("description", "Description"), ("quantity", "Quantity"),
            ("unit", "QuantityUnit" if "QuantityUnit" in item_fields else "Unit"),
            ("unit_price", "UnitPrice"),
            ("total", "TotalAmount" if "TotalAmount" in item_fields else "Amount"),
        ):
            if output in ("unit_price", "total"):
                value, code = read_money(name, item_fields, path=f"{path}.{name}")
                row[f"{output}_currency"] = text(code)
            else:
                value = read(name, item_fields, path=f"{path}.{name}")
            if output in ("description", "unit"):
                row[output] = text(value)
            else:
                row[output] = number(value, currency=output != "quantity")
            if (value is not None and row[output] is None) or (output == "quantity" and (row[output] or 0) < 0):
                flag(f"{path}.{name}", "invalid_line_item_value")
                row[output] = None
        if row["description"] is None:
            flag(f"{path}.Description", "missing_line_item_description")
        # Unit rates can exclude discounts or extras, so an apparent discrepancy is a review flag.
        quantity, unit_price, amount = row["quantity"], row["unit_price"], row["total"]
        item_currencies = {code.upper() for code in (row["unit_price_currency"], row["total_currency"]) if code}
        if len(item_currencies) > 1:
            flag(path, "conflicting_currencies")
        elif quantity is not None and unit_price is not None and amount is not None:
            if abs(Decimal(str(quantity)) * Decimal(str(unit_price)) - Decimal(str(amount))) > Decimal("0.01"):
                flag(path, "line_item_amount_mismatch")
        line_items.append(row)

    data = {
        "quote_id": quote_id,
        "quote_date": read_text("InvoiceDate"),
        "quote_validity": read_text("QuoteValidity"),
        "estimated_lead_time": read_text("EstimatedLeadTime"),
        "vendor": {"name": vendor_name, "address": read_text("VendorAddress")},
        "material": {
            "name": read_text("MaterialName"), "type": read_text("MaterialType"),
            "square_feet": area, "edge_type": read_text("EdgeType"),
            "sink_cutout_count": int(cutouts) if cutouts is not None else None,
            "sink_cutout_description": read_text("SinkCutoutDescription"),
            "backsplash_description": read_text("BacksplashDescription"),
        },
        "pricing": {
            "subtotal": subtotal, "tax": tax, "total": total,
            "currency": currency.upper() if currency else None, "effective_cost_per_sqft": effective,
        },
        "services": services,
        "line_items": line_items,
        "field_metadata": metadata,
    }
    if result.get("warnings"):
        flag("analysis", "azure_warnings")
    return {**data, "needs_review": bool(flags), "review_flags": flags}
