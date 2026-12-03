"""Score model extraction against known values.

    python scripts/score_extraction.py expected.json

expected.json maps a PDF path (relative to that file) to the values it prints, e.g.
{"a.pdf": {"contractor": "Granite Pros", "totalPrice": 3200, "squareFootage": 45}}
A null value means the PDF does not state it, so the model must leave it empty.
Needs the EXTRACTION_ settings (see quotelens/ai_extraction.py).
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from quotelens.ai_extraction import extract_with_model, is_configured


def matches(field, expected, actual):
    if field == "contractor":
        simple = lambda text: re.sub(r"[^a-z]", "", text.lower())
        return simple(expected) in simple(actual)
    if expected is None or actual is None:
        return expected is None and actual is None
    return abs(expected - actual) < 0.01


def main(path):
    if not is_configured():
        sys.exit("Set EXTRACTION_ENDPOINT and EXTRACTION_DEPLOYMENT first.")
    root = pathlib.Path(path).resolve().parent
    right, total = {}, {}
    for name, expected in json.loads(pathlib.Path(path).read_text()).items():
        quote = extract_with_model(pathlib.Path(name).name, (root / name).read_bytes())
        wrong = []
        for field, value in expected.items():
            actual = quote.contractor.name if field == "contractor" else getattr(quote, field)
            ok = matches(field, value, actual)
            right[field] = right.get(field, 0) + ok
            total[field] = total.get(field, 0) + 1
            if not ok:
                wrong.append(f"{field}: expected {value!r}, got {actual!r}")
        print(f"{'ok  ' if not wrong else 'MISS'} {name}" + "".join(f"\n       {line}" for line in wrong))
    print()
    for field in total:
        print(f"{field:<15}{right[field]}/{total[field]}")


if __name__ == "__main__":
    main(sys.argv[1])
