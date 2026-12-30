"""Calculation report (memoria) in text and PDF, in Spanish: it presents a result and never recalculates (M6-5)."""
from .document import report_blocks
from .pdf import pdf_bytes
from .text import render_text

__all__ = ["pdf_bytes", "render_text", "report_blocks"]
