"""DSM against EWM for every section of the catalog (closing criterion of M7 in docs/ROADMAP.md).

Not a validation: both methods are of S100-24 and the repo computes both. The report shows how much the choice of `method` moves
the strength, and where. Material and lengths are fixed; Fn is close to Fy with the short length.

Run: python -m tests.contrast.dsm_ewm   (tests/test_design_examples.py checks the file is current)
"""
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from cfs_design.engine import run_member
from cfs_design.execution import parse_member
from cfs_design.models import CaseDemand
from cfs_design.sections.catalog import catalog
from tests.contrast.report import MATERIAL, comma

OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "comparison-dsm-ewm.md"
LENGTHS = (300.0, 2000.0)
"""Lx = Ly = Lz, mm."""
NAMES = {"compression": "Compresión", "flexure_x": "Flexión x"}
LOCAL = {"compression": ("E3", "Pnl_kN"), "flexure_x": ("F3", "Mnl_kNm")}
CASES = [CaseDemand(name="N", Pu=1.0), CaseDemand(name="M", Mux=1.0)]


def _checks(name: str, length: float) -> dict[tuple[str, str], dict[str, Any]]:
    """(check, method) -> check of the engine."""
    member = parse_member({"section": {"name": name}, "material": MATERIAL, "method": "both",
                           "flexure": {"Cb": 1.0, "twisting_prevented": True},
                           "lengths": {"Lx": length, "Ly": length, "Lz": length}})
    result = run_member(member, CASES).model_dump(mode="json")
    return {(c["check"], c["method"]): c for case in result["cases"] for c in case["checks"] if c["check"] in NAMES}


def _range(values: list[float]) -> str:
    return " / ".join(comma(v, 2) for v in (min(values), statistics.mean(values), max(values)))


def _governing(counts: Counter[str]) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))


def render(_: object = None) -> str:
    lines = [
        "# DSM frente a EWM en el catálogo",
        "",
        "Resistencia de cada perfil de `Sections.xlsx` por los dos métodos de S100-24. No es una validación: el repo calcula",
        "los dos. Lo genera `tests/contrast/dsm_ewm.py`; no se edita a mano.",
        "",
        f"Material: {MATERIAL}. Cb = 1, giro impedido, Lm = Lcrd (DC-12), Lx = Ly = Lz = L.",
        "",
        "- **Local:** Pnℓ o Mnℓ por EWM entre el mismo valor por DSM.",
        "- **Diseño:** φPn o φMn por EWM entre DSM. El distorsional (E4, F4) y φ son iguales en los dos métodos, así que la diferencia se",
        "  reduce donde gobierna el distorsional.",
        "- **Gobierna:** número de perfiles por disposición que da el menor valor.",
        "",
        "Lectura:",
        "",
        "- **Compresión, EWM ≥ DSM (salvo diferencias de décimas de %), más cuanto más esbelta es el alma.** El DSM usa el menor Pcrℓ de",
        "  las placas (2.3.2) y con él penaliza toda la sección; el EWM reduce solo el ancho del elemento esbelto. El Pcrℓ analítico no",
        "  cuenta la restricción entre alma y ala, así que el DSM con franjas finitas (M8) dará valores mayores.",
        "- **Flexión, EWM < DSM en los perfiles robustos.** El DSM de 2024 incluye la reserva inelástica (Mp); el EWM se queda en My,",
        "  porque F2.1.1 y F3.1.1 no se aplican (M7-2).",
        "",
        "Razones EWM/DSM: mínima / media / máxima. *Perfil* es el de la mayor razón de diseño.",
        "",
        "| Comprobación | L (mm) | Hoja | n | Local | Diseño | Perfil | Gobierna DSM | Gobierna EWM |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    sheets: dict[str, list[str]] = {}
    for name, entry in catalog().items():
        if entry.t_design:
            sheets.setdefault(entry.sheet, []).append(name)
    for length in LENGTHS:
        for sheet, names in sheets.items():
            results = [_checks(name, length) for name in names]
            for check, label in NAMES.items():
                pairs = [(r[check, "DSM"], r[check, "EWM"]) for r in results]
                if not all(c["capacity"] for pair in pairs for c in pair):
                    raise RuntimeError(f"{sheet}: a section without strength in {check}")
                section, key = LOCAL[check]
                local = [e["result"][section][key] / d["result"][section][key] for d, e in pairs]
                design = [e["capacity"] / d["capacity"] for d, e in pairs]
                governing = [_governing(Counter(c[i]["result"]["governing"] for c in pairs)) for i in (0, 1)]
                lines.append(f"| {label} | {length:.0f} | {sheet} | {len(pairs)} | {_range(local)} | {_range(design)} | "
                             f"{names[design.index(max(design))]} | {governing[0]} | {governing[1]} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(render(), encoding="utf-8")
    sys.stdout.write(f"written {OUTPUT}\n")
