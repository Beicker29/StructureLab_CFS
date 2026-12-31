"""External contrast: worked examples of Yu, LaBoube & Chen, Cold-Formed Steel Design, 5th ed. (Wiley, 2019).

The book follows AISI S100-16 and the 2017 AISI Design Manual, not S100-24. It is not an oracle:
this script imports cfs_design, computes the repo values and writes docs/validation-yu-2019.md
next to the book values (transcribed with their page) for the user to adjudicate each difference.

Rules (user, 2026-11-06):
- When the formulation differs (S100-16 vs S100-24, linear vs D1 section method, E/G constants), a
  difference is attributed in the first place to that formulation difference.
- An example that uses CUFSM (finite strip) contributes only its analytical values (M6-6, 2026-12-30, which relaxes the
  previous rule); a finite strip value is shown as a reference, never as a coincidence to reach. Examples with nothing
  analytical to contrast are only listed with the reason.

Run: python -m tests.contrast.yu_2019   (tests/test_design_examples.py checks the file is current)
"""
import sys
from pathlib import Path

from cfs_design.codes.aisi_s100_24 import appendix_2 as a2
from cfs_design.codes.aisi_s100_24 import compression as e2
from cfs_design.codes.aisi_s100_24 import flexure as ff
from cfs_design.codes.aisi_s100_24 import interaction as hh
from cfs_design.codes.aisi_s100_24 import shear as g2
from cfs_design.codes.aisi_s100_24 import stability as c1
from cfs_design.codes.aisi_s100_24 import web_crippling as wc
from tests.contrast import aisi_2013_gross as gross
from tests.contrast import report
from tests.contrast.report import F_FSM, IN, IN2, IN3, IN4, IN6, KIP, KIP_IN, KSI, SAME, Example, Row

OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "validation-yu-2019.md"
F_EDITION = "distinta: S100-16 vs S100-24"
F_METHOD = "distinta: método lineal (libro) vs D1 (repo)"
F_CORNERS = "distinta: esquinas rectas (libro) vs redondeadas (D1)"
F_ITERATIONS = "distinta: segunda iteración (libro) vs convergencia (repo)"
F_CONST = "igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa)"

# examples that use CUFSM and are not contrasted yet; their analytical values may enter later (M6-6)
EXCLUDED = (
    ("Ejemplo 3.9, pp. 113-114", "9CS2.5×059: Pcrd y Mcrd por CUFSM (además de las tablas del Manual)"),
    ("Ejemplo 3.10, pp. 114-115", "C/U con labios 8 × 8 × 1,34: Mcrℓ, Mcrd, eje neutro e inercia por CUFSM"),
    ("Ejemplo 4.12, pp. 160-162", "Vigueta 800S200-97: Mcrℓ y Mcrd por CUFSM"),
    ("Ejemplo 5.3, pp. 245-247", "Canal sin labio 8 × 3 × 0,135: Pcrℓ por CUFSM (además, forma fuera de DC-9)"),
)


def example_3_7() -> Example:
    """Effective widths of the flange and the lip of the C of Example 3.8 at 33 ksi (pp. 88-91)."""
    s = report.section("C_LIPPED", 10.0, 3.5, 0.72, 0.075, 0.09375)
    rows = report.effective_rows(report.compression_effective(s, 33.0), {
        "S": 38.27, "Ia": 4.168e-3, "Is": 1.047e-3, "RI": 0.251, "k": 2.68, "lambda": 0.906, "b": 2.643, "b1": 0.332, "b2": 2.311,
        "ds": 0.138}, F_CONST)
    return ("Ejemplo 3.7, pp. 88-91", "C 10 × 3,5 × 0,72 × 0,075 in, f = 33 ksi. Ancho efectivo del ala con labio y del labio (1.3 y 1.2.2 "
            "del Apéndice 1). El labio es totalmente efectivo (ρ = 1), así que ds no depende del gradiente de esfuerzos.", rows)


def example_4_5() -> Example:
    """Effective section modulus and moment of the same C, Fy = 50 ksi (pp. 137-142)."""
    s = report.section("C_LIPPED", 10.0, 3.5, 0.72, 0.075, 0.09375)
    e = report.flexure_effective(s, 50.0)
    rows = report.effective_rows(e, {
        "S": 31.09, "Ia": 5.093e-3, "Is": 1.047e-3, "RI": 0.206, "k": 2.54, "b": 2.230, "b1": 0.230, "b2": 2.00, "ds": 0.113}, F_CONST)
    rows += report.effective_rows(e, {"psi": 0.819, "k_web": 19.68, "b1_web": 1.680, "b2_web": 3.2079, "ycg": 5.481, "Ixe": 17.598,
                                      "Sec": 3.211}, F_ITERATIONS)
    rows += [("Mnℓo = Se·Fy (Ec. F3.1-1)", 160.55, ff.mnl_ewm(e["Sec_mm3"], 50 * KSI, e["Set_mm3"], 50 * KSI) / KIP_IN, "kip·in",
              F_ITERATIONS)]
    return ("Ejemplo 4.5, pp. 137-142", "La C del Ejemplo 3.7 a flexión, Fy = 50 ksi, arriostrada. El libro se detiene en la segunda "
            "iteración del eje neutro; el repo itera hasta que converge.", rows)


def example_3_8() -> Example:
    """C 10 x 3.5 x 0.72 x 0.075 in; R = 3/32 in from w = 3.50 - 2(R + t) = 3.1624 (Ex. 4.5, p. 138)."""
    r = report.member(10.0, 3.5, 0.72, 0.075, 0.09375, flexure={"Cb": 1.0})
    f, t, ho = report.flange(r), 0.075 * IN, 10.0 * IN
    d = r["buckling"]["flexure_x"]["distortional"]
    ld = d["Ld_mm"]
    rows = report.flange_rows(f, {"Af": 0.308, "Ixf": 0.00708, "Iyf": 0.376, "Ixyf": 0.0249, "xof": 1.428, "yof": -0.0567,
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


def example_4_22() -> Example:
    """C of Example 4.5 (the one of Example 3.8); shear with Fy = 50 ksi, given to the formulas of the repo."""
    r = report.member(10.0, 3.5, 0.72, 0.075, 0.09375)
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


def example_4_24() -> Example:
    """C 10 x 3.5 x 0.90 x 0.105 in, R = 3/16 in; fastened, one-flange loading; the interior case is solved with N = 3.5 in."""
    t, r, fy = 0.105 * IN, 0.1875 * IN, 50 * KSI
    h = report.member(10.0, 3.5, 0.90, 0.105, 0.1875)["section"]["elements"]["h"]
    end, interior = wc.TABLE_G5_2_C[(True, "EOF")], wc.TABLE_G5_2_C[(True, "IOF")]
    rows: list[Row] = [
        ("h/t", 89.67, h / t, "-", SAME),
        ("Pn, EOF, N = 3,5 in (Ec. G5-1)", 4.39, wc.pn(end, t, fy, r, 3.5 * IN, h) / KIP, "kip", SAME),
        ("Pn, IOF, N = 3,5 in (Ec. G5-1)", 8.13, wc.pn(interior, t, fy, r, 3.5 * IN, h) / KIP, "kip", SAME),
        ("0,91(P/Pn) + M/Mnℓo, parte 3 (Ec. H3-1)", 1.33, hh.h3_1(0.363, 1.0), "-", SAME),
    ]
    return ("Ejemplo 4.24, pp. 206-207", "C 10 × 3,5 × 0,90 × 0,105 in, R = 3/16 in, Fy = 50 ksi, ala fijada al apoyo. Web crippling con "
            "una sola ala cargada. En el caso interior el enunciado pide N = 5 in, pero el libro lo resuelve con N/t = 33,33 (N = 3,5 in); "
            "se contrasta lo que resuelve. La parte 3 (interacción con flexión) usa ASD: se contrasta el lado izquierdo de la "
            "ecuación, con ΩP/Pn = 0,363 y M en su máximo.", rows)


def example_6_3() -> Example:
    """C 8 x 3 x 0.81 x 0.105 in, R = 3/16 in, KL = 14 ft, Fy = 50 ksi: compression and bending about y."""
    r = report.member(8.0, 3.0, 0.81, 0.105, 0.1875, lengths={"Lx": 168 * IN, "Ly": 168 * IN, "Lz": 168 * IN}, flexure={"Cb": 1.0})
    p, b, f = r["section"]["properties"], r["buckling"], report.flange(r)
    t, ho, d = 0.105 * IN, 8.0 * IN, b["compression"]["distortional"]
    glob, area = b["compression"]["global"]["modes_kN"], p["A"]
    f_y, f_ft = (glob[k] * 1e3 / area / KSI for k in ("flexural_y", "flexural_torsional"))
    fn = e2.fn_global(50.0, e2.lambda_c(50.0, f_y))
    fcrd = d["stress_MPa"] / KSI
    lam_d = e2.lambda_distortional(77.65, 64.17)
    rows: list[Row] = [
        ("A", 1.553, area / IN2, "in²", F_METHOD), ("Ix", 15.125, p["Ix"] / IN4, "in⁴", F_METHOD),
        ("Iy", 1.794, p["Iy"] / IN4, "in⁴", F_METHOD), ("Sy (labios)", 0.844, p["Sy_tip"] / IN3, "in³", F_METHOD),
        ("J", 0.00571, p["J"] / IN4, "in⁴", F_METHOD), ("Cw", 24.1, p["Cw"] / IN6, "in⁶", F_CORNERS),
        ("j", 4.56, p["j_asym"] / IN, "in", SAME),
        ("Fcre, flexión y (Ec. 2.3.1-2)", 11.921, f_y, "ksi", F_CONST),
        ("Fcre, flexotorsión (Ec. 2.3.1.1.2-1; Lt = Lx)", 12.269, f_ft, "ksi", F_CORNERS),
        ("Fn (Ec. E2-3)", 10.455, fn, "ksi", F_CONST),
        ("Pne (Ec. E2-1)", 16.24, fn * area / IN2, "kip", F_CONST),
        ("k̄φfe (Ec. 2.3.3.1-3)", 1.069, a2.k_phi_fe(f, d["Ld_mm"]) / KIP, "kip", F_CONST),
        ("k̄φwe (Ec. 2.3.3.1-4)", 0.782, a2.k_phi_we_compression(t, ho) / KIP, "kip", F_CONST),
        ("k̃φfg (Ec. 2.3.3.1-5)", 0.0286, a2.k_phi_fg_compression(f, d["Ld_mm"]) / IN2, "in²", F_EDITION),
        ("k̃φwg (Ec. 2.3.3.1-6)", 0.0162, a2.k_phi_wg_compression(t, ho, d["Ld_mm"]) / IN2, "in²", F_EDITION),
        ("Fcrd, compresión (Ec. 2.3.3.1-2)", 41.32, fcrd, "ksi", F_EDITION),
        ("Pcrd por CUFSM (referencia)", 62.07, d["value"] * 1e3 / KIP, "kip", F_FSM),
        ("Pnd con Py y Pcrd del libro (Ec. E4-1)", 53.81, e2.pnd_dsm(77.65, lam_d), "kip", F_EDITION),
        ("Fcre, flexión y, labios comprimidos (Ec. 2.3.1.2.2-1)", 39.744,
         b["flexure_y_tips_compression"]["global"]["value"] * 1e6 / p["Sy_tip"] / KSI, "ksi", F_CONST),
        ("Pe1 con la rigidez EIy (Ec. C1.2.1.1-5)", 8.707, c1.pe1(a2.E * p["Iy"], 168 * IN) / KIP, "kip", F_CONST),
    ]
    sharp = report.member(8.0, 3.0, 0.81, 0.105, 0.0)["section"]["properties"]
    return ("Ejemplo 6.3, pp. 278-283", "C 8 × 3 × 0,81 × 0,105 in, R = 3/16 in, KL = 14 ft, Fy = 50 ksi, compresión excéntrica con "
            "flexión sobre y. El libro toma Pcrℓ y Mcrd de CUFSM; aquí van sus valores analíticos. Cw del libro es de esquinas rectas: "
            f"el repo da {report.comma(sharp['Cw'] / IN6, 1)} in⁶ con R = 0; de ahí la diferencia en la flexotorsión. El j del libro no "
            f"se explica así: con R = 0 el repo da {report.comma(sharp['j_asym'] / IN, 2)} in, igual que una integración directa aparte "
            "de la Ec. 2.3.1-6. La fórmula del Manual AISI 2013 (p. I-50; β con esquinas rectas, centroide e Iy de la redondeada) da "
            f"{report.comma(gross.j_manual((8.0, 3.0, 0.81, 0.105)), 2)} in: explica la mayor parte, no toda. "
            "**Errata aparente del libro en Pe1:** calcula π²(29500)(0,844)/168² con Sy = 0,844 en "
            "lugar de Iy = 1,794; con Iy da 18,5 kip. El libro no reduce la rigidez (método de la longitud efectiva); el repo usa "
            "además 0,90τb (M6-1), que aquí se omite para comparar.", rows)


EXAMPLES = (example_3_7, example_3_8, example_4_5, example_4_22, example_4_24, example_6_3)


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
        "- De un ejemplo que use CUFSM (franjas finitas) solo se contrastan sus valores analíticos (M6-6, 2026-12-30). Un valor",
        "  de franjas finitas se muestra como referencia: las franjas finitas del repo (M8a) se contrastan en chapter-appendix-2.md.",
        "",
        "| Formulación | Significado |",
        "| --- | --- |",
        f"| {SAME} | Misma ecuación en S100-16 y S100-24 y mismo modelo |",
        f"| {F_CONST} | Misma ecuación; el libro usa E = 29 500 ksi (203 395 MPa) y G = 11 300 ksi (77 911 MPa) |",
        f"| {F_EDITION} | La ecuación cambió de 2016 a 2024 |",
        f"| {F_ITERATIONS} | Misma ecuación; el libro detiene la iteración del eje neutro antes de converger |",
        f"| {F_METHOD} | Propiedades de sección: línea media con arcos (libro) frente a esquinas exactas (D1) |",
        "",
        "Atribución preliminar: *coincide* si |dif| ≤ 0,5 %; *formulación distinta* si la formulación difiere; *sin",
        "explicar; revisar* si la formulación es igual y la diferencia supera 0,5 %. Valores en las unidades del libro.",
    ]
    lines += report.example_tables(EXAMPLES, verdicts, "Libro")
    lines += ["", "## Ejemplos con CUFSM que no se contrastan", "", "| Ejemplo | Motivo |", "| --- | --- |"]
    lines += [f"| {title} | {reason} |" for title, reason in EXCLUDED]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(render(report.existing_verdicts(OUTPUT)), encoding="utf-8")
    sys.stdout.write(f"written {OUTPUT}\n")
