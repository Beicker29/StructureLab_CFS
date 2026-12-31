"""Oráculo del Capítulo H de AISI S100-24: H1.1 (tracción axial y flexión), H1.2 (compresión y flexión, con la
amplificación de C1.2.1.1 que H1.2 pide a través de C1), H2 (flexión y cortante), H3 (flexión y web crippling) y
H4 (flexión y torsión de alabeo), LRFD.

Ta, Pa, Max, May, Va, Pn, Mnlo, Ba… son datos (resistencias de los Capítulos D a G).
Los momentos requeridos se dan como magnitudes no negativas.
"""

from decimal import Decimal as D

from _common import case, pi, write_reference

PHI_B = D("0.90")  # H1.1, p. 69: φb = 0.90 (LRFD and LSD)
LIMIT = D("1.0")  # Ecs. H1.1-1 y H1.1-2, p. 69; H4-1, p. 73
E = D(203000)  # MPa, p. 2-3: "29,500 ksi (203,000 MPa, or 2,070,000 kg/cm²)"
PI = pi()
PHI_H3 = D("0.90")  # H3(a), p. 71: φ = 0.90 (LRFD)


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


def h1_2(pu, mux, muy, pa, max_, may):
    """Sección H1.2, Ec. H1.2-1, p. 70: P/Pa + Mx/Max + My/May ≤ 1.0, con P y M de segundo orden según C1.

    Los momentos se refieren a los ejes centroidales; no hay umbral de carga axial baja ni ecuación alternativa.
    """
    if pu < 0:
        return {
            "out_of_scope": True,
            "reason": "P no es de compresión: H1.2 cubre compresión axial con flexión (p. 70); la tracción va por H1.1 (p. 69)",
        }
    ratio = pu / pa + mux / max_ + muy / may
    return {"ratio_H1.2-1": ratio, "limit": LIMIT, "satisfied": ratio <= LIMIT}


def c1_2_1_1(pnt, plt, mnt, mlt, m_ratio, k1l, inertia, ag, fy, p_story, p_mf, height, shear, drift, p_for_b1, stiffness):
    """Sección C1.2.1.1, Ecs. C1.2.1.1-1 a -8, pp. 33-35; rigidez según C1.1.1.3, p. 32 (vía C1.2.1.3, p. 35).

    B2 = 1/(1 - α Pstory/Pe,story) ≥ 1.0 (-6); Pe,story = RM H F/ΔF (-7); RM = 1.0 - 0.15 Pmf/Pstory (-8); α = 1.0 (LRFD);
    P = Pnt + B2 Plt (-2); B1 = Cm/(1 - α P/Pe1) ≥ 1.0 (-3), con P iterada o, si se permite, Pnt + Plt;
    Cm = 0.6 - 0.4 M1/M2 (-4) sin carga transversal y 1.0 con ella; Pe1 = π² kf/(K1 L)² (-5); M = B1 Mnt + B2 Mlt (-1).
    kf = 0.90 τb E I, con τb = 1.0 si α P/Py ≤ 0.5 (C1.1.1.3-1) y 4 (α P/Py)(1 - α P/Py) si es mayor (-2), Py = Fy Ag (-3);
    con el método de la longitud efectiva (C1.3.1.1, p. 36) se usa la rigidez nominal kf = E I.
    """
    if p_story is None:
        b2, story = D(1), {}
    else:
        rm = 1 - D("0.15") * p_mf / p_story
        pe_story = rm * height * shear / drift
        b2 = max(1 / (1 - p_story / pe_story), D(1))
        story = {"RM": rm, "Pe_story_N": pe_story}
    p = pnt + b2 * plt
    ratio_y = p / (fy * ag)
    tau_b = D(1) if ratio_y <= D("0.5") else 4 * ratio_y * (1 - ratio_y)
    kf = {"direct_analysis": D("0.90") * tau_b, "effective_length": D(1)}[stiffness] * E * inertia
    pe1 = PI**2 * kf / k1l**2
    cm = D(1) if m_ratio is None else D("0.6") - D("0.4") * m_ratio
    p_b1 = {"second_order": p, "first_order_sum": pnt + plt}[p_for_b1]
    common = {**story, "B2": b2, "P_N": p, "P_over_Py": ratio_y, "tau_b": tau_b, "kf_Nmm2": kf, "Pe1_N": pe1, "Cm": cm}
    if p_b1 >= pe1:
        reason = "P ≥ Pe1: el denominador de la Ec. C1.2.1.1-3 no es positivo; el miembro es inestable y B1 no existe"
        return {"out_of_scope": True, "reason": reason, **common}
    uncapped = cm / (1 - p_b1 / pe1)
    b1 = max(uncapped, D(1))
    return {**common, "B1_equation": uncapped, "B1": b1, "M_Nmm": b1 * mnt + b2 * mlt}


def h2(mu, vu, ma, va, malo):
    """Sección H2, p. 70, almas sin rigidizadores transversales: M ≤ Ma, V ≤ Va y Ec. H2-1:
    sqrt((M/Malo)² + (V/Va)²) ≤ 1.0. Malo (p. 71): φb Mnl de F3 con Fn = Fy o Mne = My; Ma: Capítulo F completo."""
    ratio = ((mu / malo) ** 2 + (vu / va) ** 2).sqrt()
    checks = {"M_over_Ma": mu / ma, "V_over_Va": vu / va, "ratio_H2-1": ratio}
    return {**checks, "limit": LIMIT, "satisfied": max(checks.values()) <= LIMIT}


def h3(pu, mu, pn, phi_w, mnlo):
    """Sección H3, pp. 71 y 73: M ≤ Malo, P ≤ Pa y, para perfiles de un alma sin refuerzo, Ec. H3-1b:
    0.91 (P/Pn) + (M/Mnlo) ≤ 1.33 φ, φ = 0.90. Pn y Mnlo son nominales; Pa = φw Pn (G5) y Malo = φb Mnlo (F3, p. 51)."""
    left, right = D("0.91") * pu / pn + mu / mnlo, D("1.33") * PHI_H3
    checks = {"P_over_Pa": pu / (phi_w * pn), "M_over_Malo": mu / (PHI_B * mnlo), "ratio_H3-1b": left / right}
    return {
        "phi_b": PHI_B,
        "phi": PHI_H3,
        "left_side": left,
        "right_side": right,
        **checks,
        "limit": LIMIT,
        "satisfied": max(checks.values()) <= LIMIT,
    }


def h4(mux, muy, bu, max_, may, ba):
    """Sección H4, Ec. H4-1, pp. 73-74: Mx/Max + My/May + B/Ba ≤ 1.0, y cada razón individual no mayor que la unidad.

    Mx, My y B, según C1, «taken as positive»; Max y May del Capítulo F y Ba = φb Bn de G8.1. El límite 1.25 que p. 74
    permite para ciertos signos del bimomento no se usa: con 1.0 y razones no negativas, la condición individual va
    implícita en la suma, pero se comprueba porque la norma la exige aparte.
    """
    ratios = (mux / max_, muy / may, bu / ba)
    interaction = sum(ratios)
    return {"interaction": interaction, "limit": LIMIT, "passes": interaction <= LIMIT and max(ratios) <= 1}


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

# (id, P, Mx, My, Pa, Max, May, nota)
H1_2_CASES = [
    ("01", "30000", "3000000", "300000", "120000", "8000000", "1500000", "compresión con flexión biaxial"),
    ("02", "60000", "3000000", "187500", "120000", "8000000", "1500000", "suma 1.0 exacta: cumple por el signo <="),
    ("03", "60001", "3000000", "187500", "120000", "8000000", "1500000", "apenas mayor que 1.0: no cumple"),
    ("04", "6000", "7200000", "0", "120000", "8000000", "1500000", "P/Pa = 0.05: la misma ecuación, sin umbral de axial baja"),
    ("05", "0", "4000000", "600000", "120000", "8000000", "1500000", "P = 0: flexión biaxial"),
    ("06", "41250", "2120000", "403000", "98750", "7385000", "1106000", "valores no exactos"),
    ("07", "-10000", "3000000", "300000", "120000", "8000000", "1500000", "axial de tracción: fuera de H1.2"),
]

C1_KEYS = (
    "Pnt_N",
    "Plt_N",
    "Mnt_Nmm",
    "Mlt_Nmm",
    "M1_over_M2",
    "K1L_mm",
    "I_mm4",
    "Ag_mm2",
    "Fy_MPa",
    "Pstory_N",
    "Pmf_N",
    "H_story_mm",
    "F_story_N",
    "drift_mm",
    "P_for_B1",
    "stiffness",
)
C200 = ("4200000", "699", "345")  # I del eje de flexión, Ag, Fy; Py = 241155 N
C90 = ("400000", "500", "300")  # Py = 150000 N
NO_STORY = (None,) * 5
DAM, ELM = ("second_order", "direct_analysis"), ("second_order", "effective_length")
C1_CASES = [
    ("01", ("40000", "0", "3000000", "0", "-1", "3000"), C200, NO_STORY, DAM, "curvatura simple uniforme: Cm = 1.0 y B1 > 1"),
    ("02", ("40000", "0", "3000000", "0", "0.5", "3000"), C200, NO_STORY, DAM, "curvatura doble: Cm = 0.4 y piso B1 = 1.0"),
    ("03", ("40000", "0", "3000000", "0", None, "3000"), C200, NO_STORY, DAM, "carga transversal entre apoyos: Cm = 1.0"),
    ("04", ("40000", "0", "3000000", "0", "-0.7", "6000"), C200, NO_STORY, DAM, "Cm = 0.88, tramo largo"),
    ("05", ("40000", "0", "3000000", "0", "-0.7", "6000"), C200, NO_STORY, ELM, "longitud efectiva: kf = E I nominal"),
    ("06", ("75000", "0", "800000", "0", "-1", "2000"), C90, NO_STORY, DAM, "P/Py = 0.5 exacto: tau_b = 1.0"),
    ("07", ("90000", "0", "800000", "0", "-1", "2000"), C90, NO_STORY, DAM, "P/Py = 0.6: tau_b = 0.96"),
    ("08", ("90000", "0", "800000", "0", "-1", "3000"), C90, NO_STORY, DAM, "P > Pe1: B1 no existe"),
    (
        "09",
        ("40000", "5000", "3000000", "1500000", "-1", "6000"),
        C200,
        ("400000", "100000", "3000", "20000", "12"),
        DAM,
        "con desplazamiento lateral: B2 con RM < 1 y P de segundo orden en B1",
    ),
    (
        "10",
        ("40000", "5000", "3000000", "1500000", "-1", "6000"),
        C200,
        ("400000", "100000", "3000", "20000", "12"),
        ("first_order_sum", "direct_analysis"),
        "igual que C1.2.1.1-09 con P = Pnt + Plt en B1 (permitido)",
    ),
]

# (id, M, V, Ma, Va, Malo, nota)
H2_CASES = [
    ("01", "4000000", "15000", "8000000", "40000", "10000000", "flexión y cortante moderados"),
    ("02", "6000000", "32000", "8000000", "40000", "10000000", "0.6 y 0.8: raíz = 1.0 exacta, cumple"),
    ("03", "6000001", "32000", "8000000", "40000", "10000000", "apenas mayor que 1.0: no cumple"),
    ("04", "8400000", "8000", "8000000", "40000", "10000000", "H2-1 cumple pero M > Ma (Ma < Malo): no cumple"),
    ("05", "0", "40000", "8000000", "40000", "10000000", "cortante puro en el límite"),
    ("06", "5120000", "21700", "7385000", "40708", "9126000", "valores no exactos"),
]
# (id, P, M, Pn, φw, Mnlo, nota)
H3_CASES = [
    ("01", "8000", "4000000", "20000", "0.90", "10000000", "flexión y web crippling moderados"),
    ("02", "10000", "7420000", "20000", "0.90", "10000000", "0.455 + 0.742 = 1.197: límite exacto, cumple"),
    ("03", "10000", "7420001", "20000", "0.90", "10000000", "apenas por encima del límite: no cumple"),
    ("04", "1000", "9100000", "20000", "0.90", "10000000", "H3-1b cumple pero M > Malo: no cumple"),
    ("05", "16500", "1000000", "20000", "0.80", "10000000", "H3-1b cumple pero P > Pa con φw = 0.80: no cumple"),
    ("06", "16500", "1000000", "20000", "0.90", "10000000", "igual que H3-05 con φw = 0.90: P < Pa, cumple"),
    ("07", "7350", "5120000", "12794", "0.80", "9126000", "valores no exactos"),
]

# (id, Mx, My, B, Max, May, Ba, nota)
H4_CASES = [
    ("01", "3000000", "300000", "20000000", "8000000", "1500000", "100000000", "flexión biaxial con bimomento"),
    ("02", "4000000", "375000", "25000000", "8000000", "1500000", "100000000", "0.5 + 0.25 + 0.25: límite exacto, cumple"),
    ("03", "4000000", "375000", "25000001", "8000000", "1500000", "100000000", "apenas mayor que 1.0: no cumple"),
    ("04", "4000000", "0", "35000000", "8000000", "1500000", "100000000", "solo Mx con bimomento"),
    ("05", "0", "600000", "35000000", "8000000", "1500000", "100000000", "solo My con bimomento"),
    ("06", "0", "0", "100000000", "8000000", "1500000", "100000000", "bimomento solo, en el límite: cumple"),
    ("07", "400000", "0", "110000000", "8000000", "1500000", "100000000", "B/Ba > 1: falla la suma y la razón individual"),
    ("08", "4800000", "300000", "40000000", "8000000", "1500000", "100000000", "suma 1.2: no cumple con 1.0 (el 1.25 no se usa)"),
    ("09", "2120000", "403000", "27654321", "7385000", "1106000", "91357000", "valores no exactos: cumple"),
    ("10", "3710000", "415000", "22222222", "7385000", "1106000", "91357000", "valores no exactos: no cumple"),
]


def optional(value):
    return value if value is None else D(value)


def build():
    cases = []
    for case_id, demands, section, note in CASES:
        inputs = dict(zip(KEYS, map(D, demands + section), strict=True))
        expected = h1_1(*inputs.values())
        cases.append(case(case_id, "H1.1", ["H1.1-1", "H1.1-2", "H1.1-3b"], [69, 70], inputs, expected, note))
    for number, *data, note in H1_2_CASES:
        inputs = dict(zip(("Pu_N", "Mux_Nmm", "Muy_Nmm", "Pa_N", "Max_Nmm", "May_Nmm"), map(D, data), strict=True))
        cases.append(case(f"H1.2-{number}", "H1.2", ["H1.2-1"], [70], inputs, h1_2(*inputs.values()), note))
    for number, demands, section, story, options, note in C1_CASES:
        inputs = dict(zip(C1_KEYS, [*map(optional, demands + section + story), *options], strict=True))
        equations = [*(f"C1.1.1.3-{n}" for n in (1, 2, 3)), *(f"C1.2.1.1-{n}" for n in range(1, 9))]
        pages = ["2-3", 32, 33, 34, 35, 36]
        expected = c1_2_1_1(*inputs.values())
        cases.append(case(f"C1.2.1.1-{number}", "C1.2.1.1", equations, pages, inputs, expected, note))
    for number, *data, note in H2_CASES:
        inputs = dict(zip(("Mu_Nmm", "Vu_N", "Ma_Nmm", "Va_N", "Malo_Nmm"), map(D, data), strict=True))
        cases.append(case(f"H2-{number}", "H2", ["H2-1"], [70, 71], inputs, h2(*inputs.values()), note))
    for number, *data, note in H3_CASES:
        inputs = dict(zip(("Pu_N", "Mu_Nmm", "Pn_N", "phi_w", "Mnlo_Nmm"), map(D, data), strict=True))
        cases.append(case(f"H3-{number}", "H3", ["H3-1b"], [51, 71, 73], inputs, h3(*inputs.values()), note))
    for number, *data, note in H4_CASES:
        keys = ("Mux_Nmm", "Muy_Nmm", "Bu_Nmm2", "Max_Nmm", "May_Nmm", "Ba_Nmm2")
        inputs = dict(zip(keys, map(D, data), strict=True))
        cases.append(case(f"H4-{number}", "H4", ["H4-1"], [73, 74], inputs, h4(*inputs.values()), note))
    return cases


if __name__ == "__main__":
    sections = "Secciones H1.1 y H1.2 (pp. 69-70), C1.2.1.1 (pp. 32-36), H2 (pp. 70-71), H3(a) (pp. 71 y 73) y H4 (pp. 73-74)"
    write_reference("chapter_h", sections, build())
