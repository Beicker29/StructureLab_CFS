"""Oráculo del Capítulo D de AISI S100-24: D2 (fluencia de la sección bruta) y D3 (rotura de la sección neta).

LRFD. No incluye la resistencia de la conexión (Capítulo J), que D1 (p. 42) también exige como límite.
Fy y Fu son los valores de diseño: si aplica la reducción de A3.1.2 (p. 16), llega ya hecha.
"""

from decimal import Decimal as D

from _common import case, write_reference

PHI_YIELDING = D("0.90")  # D2, p. 42: φt = 0.90 (LRFD)
PHI_RUPTURE = D("0.75")  # D3, p. 42: φt = 0.75 (LRFD)


def d2(ag, fy):
    """Sección D2, Ec. D2-1, p. 42: Tn = Ag Fy."""
    return ag * fy


def d3(anet, fu):
    """Sección D3, Ec. D3-1, p. 42: Tn = Anet Fu."""
    return anet * fu


def d1(ag, anet, fy, fu):
    """Sección D1, p. 42: la resistencia de diseño es la menor de φt Tn según D2 y D3."""
    tn_yielding, tn_rupture = d2(ag, fy), d3(anet, fu)
    design_yielding, design_rupture = PHI_YIELDING * tn_yielding, PHI_RUPTURE * tn_rupture
    if design_yielding == design_rupture:
        governing = "D2=D3"
    else:
        governing = "D2" if design_yielding < design_rupture else "D3"
    return {
        "Tn_D2_N": tn_yielding,
        "phi_t_D2": PHI_YIELDING,
        "phi_Tn_D2_N": design_yielding,
        "Tn_D3_N": tn_rupture,
        "phi_t_D3": PHI_RUPTURE,
        "phi_Tn_D3_N": design_rupture,
        "phi_Tn_N": min(design_yielding, design_rupture),
        "governing": governing,
    }


CASES = [
    ("D-01", "250", "250", "230", "310", "Anet = Ag, Fu/Fy > 1.2: gobierna fluencia"),
    ("D-02", "612.5", "580.25", "340", "450", "área neta algo reducida: gobierna fluencia"),
    ("D-03", "935", "935", "380", "480", "Anet = Ag, 3 mm: gobierna fluencia"),
    ("D-04", "500", "460.01", "345", "450", "justo del lado de fluencia del empate"),
    ("D-05", "500", "460", "345", "450", "empate exacto: 0.90 Ag Fy = 0.75 Anet Fu"),
    ("D-06", "500", "459.99", "345", "450", "justo del lado de rotura del empate"),
    ("D-07", "720", "720", "350", "420", "Anet = Ag y Fu/Fy = 1.2: empate exacto sin perforaciones"),
    ("D-08", "480", "480", "550", "570", "Anet = Ag y Fu/Fy < 1.2: gobierna rotura aun sin perforaciones"),
    ("D-09", "612.5", "430.75", "340", "450", "área neta muy reducida: gobierna rotura"),
    ("D-10", "318.4", "262.9", "275", "380", "reducción moderada: gobierna rotura por poco margen"),
]


def build():
    cases = []
    for case_id, ag, anet, fy, fu, note in CASES:
        inputs = {"Ag_mm2": D(ag), "Anet_mm2": D(anet), "Fy_MPa": D(fy), "Fu_MPa": D(fu)}
        cases.append(case(case_id, "D2, D3", ["D2-1", "D3-1"], [42], inputs, d1(*inputs.values()), note))
    return cases


if __name__ == "__main__":
    write_reference("chapter_d", "Secciones D1, D2 y D3 (p. 42)", build())
