"""The report as PDF, from the blocks of document.py. Requires fpdf2 (extra [pdf]).

Same look as the reports of StructureLab_HFS: sober, one dark blue accent for titles, rules and table headers, alternate
shaded rows, a system TrueType font at small sizes.
"""
import logging
from pathlib import Path
from typing import Any

from ..errors import CfsDesignError
from .glossary import STATUS_TEXT, fmt

_SIZES = {"title": 14.0, "h1": 11.0, "h2": 9.0, "h3": 8.0, "body": 7.0, "small": 6.0}
_LINE = 3.6                                        # mm per line of body text
_GAP = {"h1": 4.0, "h2": 3.0, "h3": 1.5}
_ROOM = {"h1": 32, "h2": 34, "h3": 20}             # a title never stays alone at the foot of a page
_ACCENT = (31, 56, 100)
_HEADER_TEXT = (255, 255, 255)
_ZEBRA = (244, 246, 249)
_RULE = (200, 206, 216)
_MUTED = (90, 98, 110)
_STATUS_COLOR = {"PASS": (46, 125, 50), "FAIL": (192, 0, 0)}
_PENDING_COLOR = (191, 120, 0)
_FONTS = (  # (regular, bold); the first pair found on this machine is embedded
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
)
_LATIN1 = {"φ": "phi", "λ": "lambda", "ε": "eps", "α": "alpha", "β": "beta", "ξ": "xi", "ψ": "psi", "π": "pi", "Δ": "D", "δ": "d",
           "√": "raíz", "≤": "<=", "≥": ">=", "—": "-", "–": "-", "−": "-", "ℓ": "l", "⁴": "^4", "⁶": "^6", "•": "-", "→": "->",
           "θ": "theta", "μ": "mu", "ᵏ": "k"}
_TABLE_MIN_FONT = 5.5                              # pt: a wide table takes smaller letters before it breaks a word


class _Renderer:
    """One PDF: each kind of block has its own method."""

    def __init__(self, FPDF: Any):
        renderer = self

        class Report(FPDF):  # type: ignore[misc]  # fpdf2 is optional, imported when a PDF is requested
            running = ""

            def header(self) -> None:
                if self.page_no() == 1:
                    return
                self.set_font(renderer.font, "", _SIZES["small"])
                self.set_text_color(*_MUTED)
                self.cell(0, 4, renderer.clean(self.running), new_x="LMARGIN", new_y="NEXT")
                self.set_draw_color(*_RULE)
                self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
                self.set_text_color(0, 0, 0)
                self.ln(3)

            def footer(self) -> None:
                self.set_y(-10)
                self.set_font(renderer.font, "", _SIZES["small"])
                self.set_text_color(*_MUTED)
                self.cell(0, 4, renderer.clean(f"StructureLab_CFS · AISI S100-24 (LRFD) · página {self.page_no()} / {{nb}}"), align="R")
                self.set_text_color(0, 0, 0)

        self.pdf = Report(orientation="P", format="A4")
        self.pdf.set_margins(15, 12, 15)
        self.pdf.set_auto_page_break(True, margin=14)
        self.unicode_font = next((pair for pair in _FONTS if all(Path(f).is_file() for f in pair)), None)
        self.font = "Body" if self.unicode_font else "Helvetica"
        if self.unicode_font:
            self.pdf.add_font("Body", "", self.unicode_font[0])
            self.pdf.add_font("Body", "B", self.unicode_font[1])

    def clean(self, text: str) -> str:
        """Page numbers stay on one line; without a system font the PDF uses Helvetica, which only has Latin-1."""
        text = text.replace("p. ", "p.\u00a0")
        if self.unicode_font:
            return text
        for symbol, plain in _LATIN1.items():
            text = text.replace(symbol, plain)
        return text.encode("latin-1", "replace").decode("latin-1")

    def text(self, text: str, size: float, bold: bool = False, gap: float = 0.0) -> None:
        self.pdf.set_font(self.font, "B" if bold else "", size)
        self.pdf.ln(gap)
        self.pdf.multi_cell(0, size * 0.5 + 0.4, self.clean(text), new_x="LMARGIN", new_y="NEXT", align="L")

    def rule(self, width: float, below: float) -> None:
        pdf, y = self.pdf, self.pdf.get_y() + 0.7
        pdf.set_draw_color(*_ACCENT)
        pdf.set_line_width(width)
        pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
        pdf.set_line_width(0.2)
        pdf.set_y(y + below)

    def heading(self, kind: str, text: str) -> None:
        pdf = self.pdf
        if pdf.get_y() + _ROOM[kind] > pdf.page_break_trigger:
            pdf.add_page()
        pdf.set_text_color(*_ACCENT)
        self.text(text, _SIZES[kind], bold=True, gap=_GAP[kind])
        pdf.set_text_color(0, 0, 0)
        if kind == "h1":
            self.rule(0.3, 2)
        else:
            pdf.ln(0.8)

    def title(self, b: dict[str, Any]) -> None:
        """The member, its data in two columns and a bar with the result and the largest ratio."""
        pdf = self.pdf
        pdf.running = f"Memoria de cálculo — {b['member']}"
        pdf.set_text_color(*_ACCENT)
        self.text("Memoria de cálculo", _SIZES["small"], bold=True)
        self.text(b["member"], _SIZES["title"], bold=True)
        pdf.set_text_color(0, 0, 0)
        self.rule(0.5, 2)
        self.kv(b["meta"])
        ratio = "" if b["ratio"] is None else f"     Demanda/capacidad máx. = {b['ratio']:.3f}"
        pdf.set_fill_color(*_STATUS_COLOR.get(b["status"], _PENDING_COLOR))
        pdf.set_text_color(*_HEADER_TEXT)
        pdf.set_font(self.font, "B", _SIZES["h1"])
        pdf.cell(0, 8, self.clean(f"  RESULTADO: {STATUS_TEXT[b['status']]}{ratio}"), fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        pdf.ln(2)

    def kv(self, items: list[tuple[str, str]]) -> None:
        pdf = self.pdf
        for key, value in items:
            pdf.set_font(self.font, "B", _SIZES["body"])
            pdf.set_text_color(*_MUTED)
            pdf.cell(42, _LINE + 0.4, self.clean(key))
            pdf.set_text_color(0, 0, 0)
            pdf.set_font(self.font, "", _SIZES["body"])
            pdf.multi_cell(0, _LINE + 0.4, self.clean(str(value)), new_x="LMARGIN", new_y="NEXT", align="L")
        pdf.ln(1.5)

    def paragraph(self, kind: str, text: str) -> None:
        pdf = self.pdf
        pdf.set_text_color(*{"note": _MUTED, "alert": _PENDING_COLOR}.get(kind, (0, 0, 0)))
        self.text(("•  " if kind == "note" else "") + text, _SIZES["body"], bold=kind == "alert")
        pdf.set_text_color(0, 0, 0)
        pdf.ln(0.6)

    def table(self, headers: list[str], rows: list[list[Any]]) -> None:
        """Header in the accent color, repeated on every page, and alternate shaded rows."""
        pdf = self.pdf
        heads = [self.clean(h) for h in headers]
        texts = [[self.clean(fmt(v)) for v in row] for row in rows]
        numeric = [bool(rows) and all(isinstance(r[i], (int, float)) for r in rows) for i in range(len(headers))]
        size = _SIZES["body"]
        widths = self.widths(heads, texts, size)
        while widths is None and size > _TABLE_MIN_FONT:
            size -= 0.25
            widths = self.widths(heads, texts, size)
        widths = widths or self.widths(heads, texts, size, force=True)
        assert widths is not None
        line = size * 0.5 + 0.1
        head = self.height(heads, widths, size, True, line)
        heights = [self.height(row, widths, size, False, line) for row in texts]
        if pdf.get_y() + head + sum(heights[:1]) > pdf.page_break_trigger:
            pdf.add_page()
        pdf.set_draw_color(*_RULE)
        pdf.set_line_width(0.15)
        self.row(heads, widths, size, line, head, fill=_ACCENT, header=True)
        for index, (row, height) in enumerate(zip(texts, heights, strict=True)):
            if pdf.get_y() + height > pdf.page_break_trigger:
                pdf.add_page()
                self.row(heads, widths, size, line, head, fill=_ACCENT, header=True)
            self.row(row, widths, size, line, height, fill=_ZEBRA if index % 2 else None, numeric=numeric)
        pdf.set_line_width(0.2)
        pdf.ln(2)

    def widths(self, heads: list[str], texts: list[list[str]], size: float, force: bool = False) -> list[float] | None:
        """Natural widths if they fit; otherwise each column keeps its longest word and the rest is shared by what each one
        lacks. None when the longest words do not fit at this size (unless forced)."""
        pdf, pad = self.pdf, 2 * self.pdf.c_margin + 1
        natural, minimum = [], []
        for i, head in enumerate(heads):
            pdf.set_font(self.font, "B", size)
            full, word = pdf.get_string_width(head), max(pdf.get_string_width(p) for p in head.split(" "))
            pdf.set_font(self.font, "", size)
            for row in texts:
                full = max(full, pdf.get_string_width(row[i]))
                word = max([word, *(pdf.get_string_width(p) for p in row[i].split(" "))])
            natural.append(full + pad)
            minimum.append(word + pad)
        total = pdf.w - pdf.l_margin - pdf.r_margin
        if sum(natural) <= total:
            return natural
        spare = total - sum(minimum)
        if spare < 0:
            return [total * m / sum(minimum) for m in minimum] if force else None
        lack = [n - m for n, m in zip(natural, minimum, strict=True)]
        return [m + spare * k / sum(lack) for m, k in zip(minimum, lack, strict=True)]

    def height(self, row: list[str], widths: list[float], size: float, bold: bool, line: float) -> float:
        pdf = self.pdf
        pdf.set_font(self.font, "B" if bold else "", size)
        counts = [len(pdf.multi_cell(w, line, text, dry_run=True, output="LINES", align="L")) if text else 1
                  for w, text in zip(widths, row, strict=True)]
        return max(counts) * line + 1.0

    def row(self, row: list[str], widths: list[float], size: float, line: float, height: float, *,
            fill: tuple[int, int, int] | None = None, header: bool = False, numeric: list[bool] | None = None) -> None:
        pdf = self.pdf
        x, y = pdf.l_margin, pdf.get_y()
        pdf.set_font(self.font, "B" if header else "", size)
        pdf.set_text_color(*(_HEADER_TEXT if header else (0, 0, 0)))
        if fill is not None:
            pdf.set_fill_color(*fill)
        for i, (width, text) in enumerate(zip(widths, row, strict=True)):
            pdf.rect(x, y, width, height, style="D" if fill is None else "DF")
            pdf.set_xy(x, y + 0.5)
            pdf.multi_cell(width, line, text, align="R" if numeric and numeric[i] else "L")
            x += width
        pdf.set_text_color(0, 0, 0)
        pdf.set_xy(pdf.l_margin, y + height)

    def draw(self, blocks: list[dict[str, Any]]) -> None:
        self.pdf.add_page()
        for b in blocks:
            match b["kind"]:
                case "title":
                    self.title(b)
                case "h1" | "h2" | "h3":
                    self.heading(b["kind"], b["text"])
                case "kv":
                    self.kv(b["items"])
                case "table":
                    self.table(b["headers"], b["rows"])
                case _:
                    self.paragraph(b["kind"], b["text"])


def pdf_bytes(blocks: list[dict[str, Any]]) -> bytes:
    """The PDF in memory; raises CfsDesignError when fpdf2 is not installed."""
    try:
        from fpdf import FPDF
    except ImportError as error:
        raise CfsDesignError('the PDF report needs fpdf2: pip install -e ".[pdf]"', code="PDF_DEPENDENCY_MISSING") from error
    logging.getLogger("fontTools").setLevel(logging.ERROR)      # chatter of the font subsetting
    renderer = _Renderer(FPDF)
    renderer.draw(blocks)
    return bytes(renderer.pdf.output())
