"""Oráculo del Capítulo H de AISI S100-24: H1.1 (tracción axial y flexión), LRFD.

Ta, Max y May son datos (resistencias de diseño de los Capítulos D y F, con su φ incluido).
Los momentos requeridos se dan como magnitudes no negativas.
"""

from decimal import Decimal as D

from _common import case, write_reference

PHI_B = D("0.90")  # H1.1, p. 69: φb = 0.90 (LRFD and LSD)
LIMIT = D("1.0")  # Ecs. H1.1-1 y H1.1-2, p. 69


def tension_yield_strength(sft, fy):
    """Sección H1.1, Ec. H1.1-3b, p. 69: Maxt, Mayt = φb Sft Fy, con Sft bruto en la fibra extrema traccionada."""
    return PHI_B * sft * fy


def h1_1(tu, mux, muy, ta, max_, may, sftx, sfty, fy):
    """Sección H1.1, Ecs. H1.1-1 y H1.1-2, p. 69 (Ta se define en p. 70).

    H1.1-1: Mx/Maxt + My/Mayt + T/Ta ≤ 1.0; H1.1-2: Mx/Max + My/May - T/Ta ≤ 1.0.
    """
    if tu < 0:
        return {
            "out_of_scope": True,
            "reason": "T no es de tracción: H1.1 cubre tracción axial con flexión (p. 69); la compresión va por H1.2 (p. 70)",
        }
    maxt, mayt = tension_yield_strength(sftx, fy), tension_yield_strength(sfty, fy)
    first = mux / maxt + muy / mayt + tu / ta
    second = mux / max_ + muy / may - tu / ta
    if first == second:
        governing = "H1.1-1=H1.1-2"
    else:
        governing = "H1.1-1" if first > second else "H1.1-2"
    ratio = max(first, second)
    return {
        "phi_b": PHI_B,
        "Maxt_Nmm": maxt,
        "Mayt_Nmm": mayt,
        "ratio_H1.1-1": first,
        "ratio_H1.1-2": second,
        "governing_ratio": ratio,
        "governing": governing,
        "limit": LIMIT,
        "satisfied": ratio <= LIMIT,
    }


KEYS = ("Tu_N", "Mux_Nmm", "Muy_Nmm", "Ta_N", "Max_Nmm", "May_Nmm", "Sftx_mm3", "Sfty_mm3", "Fy_MPa")
# Sección base: Maxt = 0.90·20000·345 = 6 210 000 N·mm y Mayt = 0.90·5000·345 = 1 552 500 N·mm.
BASE = ("150000", "4968000", "1242000", "20000", "5000", "345")
CASES = [
    ("H1.1-01", ("60000", "1863000", "310500"), BASE, "tracción alta con flexión biaxial: gobierna H1.1-1"),
    ("H1.1-02", ("3000", "2484000", "372600"), BASE, "tracción baja y Max, May reducidos: gobierna H1.1-2"),
    ("H1.1-03", ("60000", "2484000", "0"), BASE, "My nulo: gobierna H1.1-1"),
    ("H1.1-04", ("3000", "3726000", "0"), BASE, "My nulo: gobierna H1.1-2"),
    ("H1.1-05", ("45000", "0", "621000"), BASE, "Mx nulo: gobierna H1.1-1"),
    ("H1.1-06", ("1500", "0", "931500"), BASE, "Mx nulo: gobierna H1.1-2"),
    ("H1.1-07", ("90000", "0", "0"), BASE, "sin flexión: H1.1-1 = T/Ta y H1.1-2 negativa"),
    ("H1.1-08", ("0", "2484000", "372600"), BASE, "T = 0: gobierna H1.1-2 porque Max < Maxt y May < Mayt"),
    ("H1.1-09", ("11250", "2484000", "310500"), BASE, "empate exacto entre las dos ecuaciones"),
    ("H1.1-10", ("60000", "2484000", "310500"), BASE, "H1.1-1 = 1.0 exacto: cumple por el signo <="),
    ("H1.1-11", ("60001", "2484000", "310500"), BASE, "H1.1-1 apenas mayor que 1.0: no cumple"),
    ("H1.1-12", ("15000", "4347000", "279450"), BASE, "H1.1-2 = 1.0 exacto y H1.1-1 = 0.98: cumple"),
    ("H1.1-13", ("14999", "4347000", "279450"), BASE, "menos tracción: H1.1-2 pasa de 1.0 y deja de cumplir"),
    (
        "H1.1-14",
        ("41250", "5120000", "803000"),
        ("212400", "13250000", "2875000", "33480.5", "8120.25", "550"),
        "valores no exactos, acero de alta resistencia: gobierna H1.1-1",
    ),
    (
        "H1.1-15",
        ("6300", "3010000", "415000"),
        ("98750", "4385000", "1106000", "31250", "7415.5", "230"),
        "valores no exactos, Fy bajo: gobierna H1.1-2",
    ),
    ("H1.1-16", ("-10000", "2484000", "310500"), BASE, "axial de compresión: fuera de H1.1"),
]


def build():
    cases = []
    for case_id, demands, section, note in CASES:
        inputs = dict(zip(KEYS, map(D, demands + section), strict=True))
        expected = h1_1(*inputs.values())
        cases.append(case(case_id, "H1.1", ["H1.1-1", "H1.1-2", "H1.1-3b"], [69, 70], inputs, expected, note))
    return cases


if __name__ == "__main__":
    write_reference("chapter_h", "Sección H1.1 (pp. 69-70)", build())
