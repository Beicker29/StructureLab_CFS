"""The report as plain text, from the blocks of document.py."""
from typing import Any

from .glossary import STATUS_TEXT, fmt


def _table(headers: list[str], rows: list[list[Any]]) -> list[str]:
    cells = [[str(h) for h in headers]] + [[fmt(v) for v in row] for row in rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(headers))]
    lines = ["  ".join(c.ljust(w) for c, w in zip(row, widths, strict=True)).rstrip() for row in cells]
    return [lines[0], "  ".join("-" * w for w in widths), *lines[1:]]


def _title(b: dict[str, Any]) -> list[str]:
    ratio = "" if b["ratio"] is None else f"   Demanda/capacidad máx. = {b['ratio']:.3f}"
    return [f"# Memoria de cálculo — {b['member']}", *(f"{k}: {v}" for k, v in b["meta"]), "",
            f"RESULTADO: {STATUS_TEXT[b['status']]}{ratio}"]


def _block(b: dict[str, Any]) -> list[str]:
    match b["kind"]:
        case "title":
            return _title(b)
        case "h1":
            return ["", f"## {b['text']}", ""]
        case "h2":
            return ["", f"### {b['text']}", ""]
        case "h3":
            return ["", f"#### {b['text']}", ""]
        case "table":
            return [*_table(b["headers"], b["rows"]), ""]
        case "kv":
            return [*(f"{k}: {v}" for k, v in b["items"]), ""]
        case "note":
            return [f"- {b['text']}"]
        case "alert":
            return [f"! {b['text']}"]
        case _:
            return [b["text"]]


def render_text(blocks: list[dict[str, Any]]) -> str:
    return "\n".join(line for b in blocks for line in _block(b)) + "\n"
