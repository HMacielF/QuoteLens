"""Command-line entry point for analysis and offline normalization."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from dotenv import load_dotenv

from .ingestion import IngestionError, MAX_PDF_BYTES, analyze_pdf
from .normalization import normalize


def write_json(path: Path, data: dict) -> None:
    payload = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(payload + "\n")
            output.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m quotelens")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="Submit a PDF to Azure (billable)")
    analyze.add_argument("input", type=Path)
    analyze.add_argument("--raw-output", type=Path, help="Default: the output stem plus .raw.json")
    analyze.add_argument("--timeout", type=float, default=120)
    analyze.add_argument("--env-file", type=Path, default=Path(".env"))
    offline = commands.add_parser("normalize", help="Normalize a saved Azure response locally")
    offline.add_argument("input", type=Path)
    for command in (analyze, offline):
        command.add_argument("--output", type=Path, required=True)
        command.add_argument("--confidence-threshold", type=float, default=0.8)

    args = parser.parse_args(argv)
    try:
        if not 0 <= args.confidence_threshold <= 1:
            raise IngestionError("Confidence threshold must be between zero and one.")
        paths = [args.input, args.output]
        if args.command == "analyze":
            raw = args.raw_output or args.output.with_suffix(".raw.json")
            paths.append(raw)
        if len({path.resolve() for path in paths}) != len(paths):
            raise IngestionError("The input, normalized output, and raw output must be distinct files.")
        if args.command == "analyze":
            if not 0 < args.timeout < float("inf"):
                raise IngestionError("Timeout must be a positive number of seconds.")
            if args.input.suffix.lower() != ".pdf" or not args.input.is_file():
                raise IngestionError("Supply an existing local .pdf file.")
            if any(not path.parent.is_dir() or path.is_dir() for path in (raw, args.output)):
                raise IngestionError("Use output file paths in existing directories.")
            load_dotenv(args.env_file)
            with args.input.open("rb") as pdf:
                response = analyze_pdf(pdf.read(MAX_PDF_BYTES + 1), timeout=args.timeout)
            write_json(raw, response)
            if response.get("status") != "Succeeded":
                raise IngestionError("Azure analysis failed or was canceled. Inspect the saved raw response.")
        else:
            response = json.loads(args.input.read_text(encoding="utf-8"))
        data = normalize(response, threshold=args.confidence_threshold)
        write_json(args.output, data)
    except OSError as error:
        print(f"Ingestion failed: local file I/O error ({error.strerror}).", file=sys.stderr)
        return 1
    except (IngestionError, ValueError) as error:
        print(f"Ingestion failed: {error}", file=sys.stderr)
        return 1
    print(f"Saved draft to {args.output} ({len(data['review_flags'])} review flags).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
