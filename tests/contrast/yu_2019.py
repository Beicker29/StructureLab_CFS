"""External contrast: worked examples of Yu, LaBoube & Chen, Cold-Formed Steel Design, 5th ed. (Wiley, 2019).

The book follows AISI S100-16 and the 2017 AISI Design Manual, not S100-24. It is not an oracle:
this script imports cfs_design, computes the repo values and writes docs/validation-yu-2019.md
next to the book values (transcribed with their page) for the user to adjudicate each difference.

Rules (user, 2026-11-06):
- When the formulation differs (S100-16 vs S100-24, linear vs D1 section method, E/G constants), a
  difference is attributed in the first place to that formulation difference.
- An example that uses CUFSM (finite strip) for any of its values is not used for comparison: the
  repo has no numerical buckling analysis until M8. It is only listed with the reason.

Run: python tests/contrast/yu_2019.py   (tests/test_design_examples.py checks the file is current)
"""
import math
import sys
from pathlib import Path
from typing import Any

from cfs_design.codes.aisi_s100_24 import appendix_2 as a2
from cfs_design.codes.aisi_s100_24 import shear as g2
from cfs_design.codes.aisi_s100_24 import web_crippling as wc
from cfs_design.engine import run_member
from cfs_design.execution import parse_member
from cfs_design.models import CaseDemand

OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "validation-yu-2019.md"
IN, KIP, KSI = 25.4, 4448.2216152605, 6.894757293168
IN2, IN3, IN4 = IN**2, IN**3, IN**4
KIP_IN = KIP * IN                                     # N·mm per kip-in
MATERIAL = "ASTM A653 SS Grade 50 Class 1"           # Fy does not enter the contrasted magnitudes

SAME = "igual"
F_EDITION = "distinta: S100-16 vs S100-24"
F_METHOD = "distinta: método lineal (libro) vs D1 (repo)"
F_CONST = "igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa)"

Row = tuple[str, float, float, str, str]      # magnitude, book, repo, unit, formulation

# examples that use CUFSM somewhere: not used for comparison (rule of 2026-11-06)
EXCLUDED = (
    ("Ejemplo 3.9, pp. 113-114", "9CS2.5×059: Pcrd y Mcrd por CUFSM (además de las tablas del Manual)"),
    ("Ejemplo 3.10, pp. 114-115", "C/U con labios 8 × 8 × 1,34: Mcrℓ, Mcrd, eje neutro e inercia por CUFSM"),
    ("Ejemplo 4.12, pp. 160-162", "Vigueta 800S200-97: Mcrℓ y Mcrd por CUFSM"),
    ("Ejemplo 5.3, pp. 245-247", "Canal sin labio 8 × 3 × 0,135: Pcrℓ por CUFSM (además, forma fuera de DC-9)"),
)


def _member(H: float, B: float, D: float, t: float, R: float, **extra: Any) -> dict[str, Any]:
    payload = {"section": {"shape": "C_LIPPED", "H": H * IN, "B": B * IN, "D": D * IN, "t": t * IN, "R": R * IN},
               "material": MATERIAL, **extra}
    return run_member(parse_member(payload), [CaseDemand(name="contrast", Pu=1.0)]).model_dump(mode="json")


def _flange(result: dict[str, Any]) -> a2.FlangeProperties:
    el, t = result["section"]["elements"], result["section"]["dimensions"]["t"]
    return a2.flange_properties_c(el["b_mid"], el["d_mid"], t)


def _flange_rows(f: a2.FlangeProperties, book: dict[str, float]) -> list[Row]:
    units = {"Af": ("in²", IN2), "Jf": ("in⁴", IN4), "Ixf": ("in⁴", IN4), "Iyf": ("in⁴", IN4), "Ixyf": ("in⁴", IN4),
             "xof": ("in", IN), "xhf": ("in", IN), "yof": ("in", IN)}
    return [(f"{k} (Tabla 2.3.3-1)", v, getattr(f, k) / units[k][1], units[k][0], SAME) for k, v in book.items()]


def example_3_8() -> tuple[str, str, list[Row]]:
    """C 10 x 3.5 x 0.72 x 0.075 in; R = 3/32 in from w = 3.50 - 2(R + t) = 3.1624 (Ex. 4.5, p. 138)."""
    r = _member(10.0, 3.5, 0.72, 0.075, 0.09375, flexure={"Cb": 1.0})
    f, t, ho = _flange(r), 0.075 * IN, 10.0 * IN
    d = r["buckling"]["flexure_x"]["distortional"]
    ld = d["Ld_mm"]
    rows = _flange_rows(f, {"Af": 0.308, "Ixf": 0.00708, "Iyf": 0.376, "Ixyf": 0.0249, "xof": 1.428, "yof": -0.0567,
                            "xhf": -1.997, "Jf": 0.000578})
    rows += [
        ("Lcrd flexión x (Ec. 2.3.3.2-4)", 27.07, d["Lcrd_mm"] / IN, "in", F_CONST),
        ("k̄φfe (Ec. 2.3.3.1-3)", 0.429, a2.k_phi_fe(f, ld) / KIP, "kip", F_CONST),
        ("k̄φwe (Ec. 2.3.3.2-5)", 0.391, a2.k_phi_we_flexure_perpendicular(t, ho, ld) / KIP, "kip", F_EDITION),
        ("k̃φfg (Ec. 2.3.3.2-6)", 0.0220, a2.k_phi_fg_flexure(f, ld) / IN2, "in²", F_EDITION),
        ("k̃φwg (Ec. 2.3.3.2-7)", 0.00286, a2.k_phi_wg_flexure_perpendicular(t, ho, ld, 2.0) / IN2, "in²", F_EDITION),
        ("Fcrd flexión x", 32.98, d["stress_MPa"] / KSI, "ksi", F_EDITION),
        ("Sf = Sx", 4.11, r["section"]["properties"]["Sx"] / IN3, "in³", F_METHOD),
        ("Mcrd flexión x", 135.55, d["value"] * 1e6 / KIP_IN, "kip·in", F_EDITION),
    ]
    return ("Ejemplo 3.8, pp. 111-113", "C 10 × 3,5 × 0,72 × 0,075 in, R = 0,09375 in (de w = 3,1624 in, Ej. 4.5). "
            "Distorsional en flexión alrededor de x por las ecuaciones de S100-16 (Ecs. 3.106-3.116 del libro). "
            "La parte A del ejemplo (método simplificado del Commentary) no se contrasta: el repo no lo implementa.", rows)


def example_4_22() -> tuple[str, str, list[Row]]:
    """C of Example 4.5 (the one of Example 3.8); shear with Fy = 50 ksi, given to the formulas of the repo."""
    r = _member(10.0, 3.5, 0.72, 0.075, 0.09375)
    h, t, fy = r["section"]["elements"]["h"], 0.075 * IN, 50 * KSI
    web = r["buckling"]["shear"]["web"]
    v_y, v_flat, v_full = g2.vy(h, t, fy), web["flat_web_alone"]["value"] * 1e3, web["value"] * 1e3
    rows: list[Row] = [
        ("h", 9.6625, h / IN, "in", SAME),
        ("Vcr, alma sola, kv = 5,34 (Ecs. G2.3-1 a -3)", 6.217, v_flat / KIP, "kip", F_CONST),
        ("Vy (Ec. G2.1-3)", 36.23, v_y / KIP, "kip", SAME),
        ("Vn con el Vcr del alma sola (Ec. G2.1-1)", 6.217, g2.vn(v_y, g2.lambda_v(v_y, v_flat)) / KIP, "kip", F_EDITION),
        ("Vn con el Vcr de 2.3.4 (el que usa el repo, M5-4)", 6.217, g2.vn(v_y, g2.lambda_v(v_y, v_full)) / KIP, "kip", F_EDITION),
    ]
    return ("Ejemplo 4.22, pp. 190-191", "C del Ejemplo 4.5 (la del 3.8), cortante en el alma, Fy = 50 ksi. El libro usa las tres ramas "
            "de S100-16 (aquí Vn = Vcr) y kv = 5,34. **Errata aparente del libro en Vy:** escribe 0,6(9,6625)(0,075)(50) = 36,23 kip, pero "
            "ese producto da 21,74 kip (36,23 es sin el 0,6), y en λ usa 26,23. No cambia su Vn: con 21,74, λ = 1,87 > 1,227.", rows)


def example_4_24() -> tuple[str, str, list[Row]]:
    """C 10 x 3.5 x 0.90 x 0.105 in, R = 3/16 in; fastened, one-flange loading; the interior case is solved with N = 3.5 in."""
    t, r, fy = 0.105 * IN, 0.1875 * IN, 50 * KSI
    h = _member(10.0, 3.5, 0.90, 0.105, 0.1875)["section"]["elements"]["h"]
    end, interior = wc.TABLE_G5_2_C[(True, "EOF")], wc.TABLE_G5_2_C[(True, "IOF")]
    rows: list[Row] = [
        ("h/t", 89.67, h / t, "-", SAME),
        ("Pn, EOF, N = 3,5 in (Ec. G5-1)", 4.39, wc.pn(end, t, fy, r, 3.5 * IN, h) / KIP, "kip", SAME),
        ("Pn, IOF, N = 3,5 in (Ec. G5-1)", 8.13, wc.pn(interior, t, fy, r, 3.5 * IN, h) / KIP, "kip", SAME),
    ]
    return ("Ejemplo 4.24, pp. 206-207", "C 10 × 3,5 × 0,90 × 0,105 in, R = 3/16 in, Fy = 50 ksi, ala fijada al apoyo. Web crippling con "
            "una sola ala cargada. En el caso interior el enunciado pide N = 5 in, pero el libro lo resuelve con N/t = 33,33 (N = 3,5 in); "
            "se contrasta lo que resuelve. La interacción con flexión (parte 3) es de M6.", rows)


EXAMPLES = (example_3_8, example_4_22, example_4_24)


def _attribution(book: float, repo: float, formulation: str) -> tuple[str, str]:
    diff = (repo / book - 1) * 100 if book else math.nan
    text = f"{diff:+.1f} %"
    if abs(diff) <= 0.5:
        return text, "coincide (redondeo o constantes)"
    if not formulation.startswith("igual"):
        return text, "formulación distinta (primera instancia)"
    if formulation.startswith("igual salvo"):
        return text, "sin explicar por E, G; revisar"
    return text, "sin explicar; revisar"


def _fmt(v: float) -> str:
    return f"{v:.4g}" if abs(v) < 1e4 else f"{v:.0f}"


def existing_verdicts() -> dict[tuple[str, str], str]:
    """(example title, magnitude) -> the user's verdict already written in the report."""
    if not OUTPUT.exists():
        return {}
    verdicts, title = {}, ""
    for line in OUTPUT.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
        cells = line.split("|")
        if len(cells) == 10 and cells[1].strip() not in {"Magnitud", "---"} and cells[8].strip():
            verdicts[(title, cells[1].strip())] = cells[8].strip()
    return verdicts


def render(verdicts: dict[tuple[str, str], str] | None = None) -> str:
    verdicts = verdicts or {}
    lines = [
        "# Validación con ejemplos de Yu, LaBoube y Chen (2019)",
        "",
        "Contraste externo de los resultados del repositorio con los ejemplos resueltos de *Cold-Formed Steel Design*,",
        "5.ª ed. (Wiley, 2019), que está en `references/`. **El libro sigue AISI S100-16 y el Manual AISI 2017, no",
        "S100-24**, y no es un oráculo. Este archivo lo genera `tests/contrast/yu_2019.py`; no se edita a mano, salvo la",
        "columna *Dictamen*, que se copia al regenerar.",
        "",
        "**Reglas (usuario, 2026-11-06).**",
        "",
        "- Si la formulación difiere, la diferencia se atribuye en primera instancia a esa diferencia de formulación. El",
        "  usuario dirime cada caso en la columna *Dictamen*.",
        "- Un ejemplo que use CUFSM (franjas finitas) en cualquiera de sus valores no se usa para comparar: el repo no",
        "  tiene análisis numérico hasta M8 (DC-2). Se lista abajo con el motivo, sin valores.",
        "",
        "| Formulación | Significado |",
        "| --- | --- |",
        f"| {SAME} | Misma ecuación en S100-16 y S100-24 y mismo modelo |",
        f"| {F_CONST} | Misma ecuación; el libro usa E = 29 500 ksi (203 395 MPa) y G = 11 300 ksi (77 911 MPa) |",
        f"| {F_EDITION} | La ecuación cambió de 2016 a 2024 |",
        f"| {F_METHOD} | Propiedades de sección: línea media con arcos (libro) frente a esquinas exactas (D1) |",
        "",
        "Atribución preliminar: *coincide* si |dif| ≤ 0,5 %; *formulación distinta* si la formulación difiere; *sin",
        "explicar; revisar* si la formulación es igual y la diferencia supera 0,5 %. Valores en las unidades del libro.",
    ]
    counts: dict[str, int] = {}
    for build in EXAMPLES:
        title, description, rows = build()
        lines += ["", f"## {title}", "", description, "",
                  "| Magnitud | Libro | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for name, book, repo, unit, formulation in rows:
            diff, attribution = _attribution(book, repo, formulation)
            counts[attribution] = counts.get(attribution, 0) + 1
            verdict = verdicts.get((title, name), "")
            lines.append(f"| {name} | {_fmt(book)} | {_fmt(repo)} | {unit} | {diff} | {formulation} | {attribution} | {verdict} |")
    lines += ["", "## Ejemplos excluidos (usan CUFSM)", "", "| Ejemplo | Motivo |", "| --- | --- |"]
    lines += [f"| {title} | {reason} |" for title, reason in EXCLUDED]
    lines += ["", "## Resumen", "", "| Atribución preliminar | Filas |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in sorted(counts.items())]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(render(existing_verdicts()), encoding="utf-8")
    sys.stdout.write(f"written {OUTPUT}\n")
