"""CLI: python -m cfs_design.run template.json [--output result.json] [--report memoria.txt] [--pdf memoria.pdf]

Prints the JSON result to stdout. Writes a file only with --output, --report or --pdf. Exit codes: 0 result
produced (PASS, FAIL or INCOMPLETE), 2 invalid input or a file that cannot be written.
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .errors import CfsDesignError
from .execution import execute_template, parse_member
from .reporting import pdf_bytes, render_text, report_blocks


def _write(args: argparse.Namespace, payload: dict[str, Any], result: dict[str, Any], text: str) -> None:
    """The files asked for: the JSON result and the calculation report."""
    files: dict[Path, bytes] = {}
    if args.output:
        files[args.output] = (text + "\n").encode("utf-8")
    if args.report or args.pdf:
        blocks = report_blocks(parse_member(payload), result, args.input.name)
        if args.report:
            files[args.report] = render_text(blocks).encode("utf-8")
        if args.pdf:
            files[args.pdf] = pdf_bytes(blocks)
    for path, content in files.items():
        try:
            path.write_bytes(content)
        except OSError as error:                      # a missing folder, or a PDF open in another program
            raise CfsDesignError(f"cannot write {path}: {error}", code="OUTPUT_FILE_ERROR") from error


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="structurelab-cfs", description="AISI S100-24 cold-formed steel member check (LRFD)")
    parser.add_argument("input", type=Path, help="member template JSON with its etabs block")
    parser.add_argument("--output", type=Path, help="write the result here instead of only printing it")
    parser.add_argument("--report", type=Path, help="write the calculation report (memoria) here as text")
    parser.add_argument("--pdf", type=Path, help='write the calculation report (memoria) here as PDF; needs the extra "[pdf]"')
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):           # φ, λ, θ: a redirected output on Windows is not UTF-8 by default
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise CfsDesignError("the input must be a JSON object", code="VALIDATION_ERROR")
        result = execute_template(payload, args.input.resolve().parent)
        text = json.dumps(result, ensure_ascii=False, indent=2)
        _write(args, payload, result, text)
    except (OSError, json.JSONDecodeError) as error:
        print(json.dumps({"error": {"code": "INPUT_FILE_ERROR", "message": str(error)}}, ensure_ascii=False), file=sys.stderr)
        return 2
    except CfsDesignError as error:
        print(json.dumps({"error": error.to_dict()}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
