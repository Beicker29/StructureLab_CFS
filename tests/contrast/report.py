"""Shared parts of the external contrasts (Yu 2019, AISI Manual 2013): units, member runs, attribution and tables.

The references are not oracles: each script writes a report where the user adjudicates every difference.
"""
import math
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from cfs_design.codes.aisi_s100_24 import appendix_2 as a2
from cfs_design.engine import run_member
from cfs_design.execution import parse_member
from cfs_design.models import CaseDemand

IN, KIP, KSI = 25.4, 4448.2216152605, 6.894757293168
IN2, IN3, IN4, IN6 = IN**2, IN**3, IN**4, IN**6
KIP_IN = KIP * IN                                     # N·mm per kip-in
MATERIAL = "ASTM A653 SS Grade 50 Class 1"           # Fy does not enter the contrasted magnitudes

SAME = "igual"
F_FSM = "distinta: franjas finitas (referencia) vs fórmula (repo)"

Row = tuple[str, float, float, str, str]      # magnitude, book, repo, unit, formulation
Example = tuple[str, str, list[Row]]


def member(H: float, B: float, D: float, t: float, R: float, **extra: Any) -> dict[str, Any]:
    payload = {"section": {"shape": "C_LIPPED", "H": H * IN, "B": B * IN, "D": D * IN, "t": t * IN, "R": R * IN},
               "material": MATERIAL, **extra}
    return run_member(parse_member(payload), [CaseDemand(name="contrast", Pu=1.0, Mux=1.0)]).model_dump(mode="json")


def flange(result: dict[str, Any]) -> a2.FlangeProperties:
    el, t = result["section"]["elements"], result["section"]["dimensions"]["t"]
    return a2.flange_properties_c(el["b_mid"], el["d_mid"], t)


def flange_rows(f: a2.FlangeProperties, book: dict[str, float]) -> list[Row]:
    units = {"Af": ("in²", IN2), "Jf": ("in⁴", IN4), "Ixf": ("in⁴", IN4), "Iyf": ("in⁴", IN4), "Ixyf": ("in⁴", IN4),
             "xof": ("in", IN), "xhf": ("in", IN), "yof": ("in", IN)}
    return [(f"{k} (Tabla 2.3.3-1)", v, getattr(f, k) / units[k][1], units[k][0], SAME) for k, v in book.items()]


def attribution(book: float, repo: float, formulation: str) -> tuple[str, str]:
    diff = (repo / book - 1) * 100 if book else math.nan
    text = f"{diff:+.1f} %"
    if abs(diff) <= 0.5:
        return text, "coincide (redondeo o constantes)"
    if not formulation.startswith("igual"):
        return text, "formulación distinta (primera instancia)"
    if formulation.startswith("igual salvo"):
        return text, "sin explicar por E, G; revisar"
    return text, "sin explicar; revisar"


def fmt(v: float) -> str:
    return f"{v:.4g}" if abs(v) < 1e4 else f"{v:.0f}"


def existing_verdicts(output: Path) -> dict[tuple[str, str], str]:
    """(example title, magnitude) -> the user's verdict already written in the report."""
    if not output.exists():
        return {}
    verdicts, title = {}, ""
    for line in output.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
        cells = line.split("|")
        if len(cells) == 10 and cells[1].strip() not in {"Magnitud", "---"} and cells[8].strip():
            verdicts[(title, cells[1].strip())] = cells[8].strip()
    return verdicts


def comma(value: float, decimals: int) -> str:
    """Decimal comma for the numbers inside the Spanish text of a description."""
    return f"{value:.{decimals}f}".replace(".", ",")


def example_tables(examples: Sequence[Callable[[], Example]], verdicts: dict[tuple[str, str], str], reference: str) -> list[str]:
    """One table per example and the summary of attributions."""
    lines: list[str] = []
    counts: dict[str, int] = {}
    for build in examples:
        title, description, rows = build()
        lines += ["", f"## {title}", "", description, "",
                  f"| Magnitud | {reference} | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for name, book, repo, unit, formulation in rows:
            diff, cause = attribution(book, repo, formulation)
            counts[cause] = counts.get(cause, 0) + 1
            verdict = verdicts.get((title, name), "")
            lines.append(f"| {name} | {fmt(book)} | {fmt(repo)} | {unit} | {diff} | {formulation} | {cause} | {verdict} |")
    lines += ["", "## Resumen", "", "| Atribución preliminar | Filas |", "| --- | --- |"]
    return lines + [f"| {k} | {v} |" for k, v in sorted(counts.items())]
