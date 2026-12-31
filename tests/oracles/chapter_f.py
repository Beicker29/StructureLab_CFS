"""Oráculo del Capítulo F de AISI S100-24: My, Fn y Mne de F2.1 (ancho efectivo), Mne de F2.2 (fluencia y pandeo global,
DSM), Mnl de F3.1 (ancho efectivo), Mnl de F3.2 (pandeo local, DSM) y Mnd de F4 (pandeo distorsional).

Miembros sin agujeros, LRFD, sin incremento por conformado en frío (A3.3.2 no se usa).
Mcre, Mcrl y Mcrd son datos: el Apéndice 2 no se calcula aquí. alpha_s también es dato (0 o 1).
Sec y Set son datos en F3.1: los módulos efectivos de sección completa están en appendix_1.py. F2.1.1 no se incluye.
"""

from decimal import Decimal as D

from _common import case, write_reference

PHI_B = D("0.90")  # F2, p. 48; F3, p. 51 y F4, p. 54: φb = 0.90 (LRFD)
LAMBDA_MAX = D(5)  # F3.2, p. 52: "as follows for λl ≤ 5"; F4, p. 54: "for λd ≤ 5"
BETA_S_MIN = D("0.4")  # Ecs. F3.2-4 (p. 52) y F4-3 (p. 55)


def yield_moment(sf, fy):
    """Sección F2.1, Ec. F2.1-2, p. 48: My = Sf Fy. Sf: módulo elástico bruto de la primera fibra que fluye (p. 49)."""
    return sf * fy


def f2_1(sfc, sf, fy, fcre):
    """Sección F2.1, Ecs. F2.1-1 a F2.1-5, pp. 48-49; φb en F2, p. 48.

    Fcre ≥ 2.78 Fy: Fn = Fy (F2.1-3); 2.78 Fy > Fcre > 0.56 Fy: Fn = (10/9) Fy (1 - 10 Fy/(36 Fcre)) (F2.1-4);
    Fcre ≤ 0.56 Fy: Fn = Fcre (F2.1-5); Mne = Sfc Fn ≤ My (F2.1-1). Fn se da tal como sale de la ecuación, sin tope Fy.
    """
    if fcre >= D("2.78") * fy:
        branch, fn = "F2.1-3", fy
    elif fcre > D("0.56") * fy:
        branch, fn = "F2.1-4", D(10) / 9 * fy * (1 - 10 * fy / (36 * fcre))
    else:
        branch, fn = "F2.1-5", fcre
    my, uncapped = yield_moment(sf, fy), sfc * fn
    mne = min(uncapped, my)
    return branch, {
        "Fn_MPa": fn,
        "My_Nmm": my,
        "Mne_uncapped_Nmm": uncapped,
        "Mne_Nmm": mne,
        "phi_b": PHI_B,
        "phi_Mne_Nmm": PHI_B * mne,
    }


def f3_1(sec, set_, fn, fy):
    """Sección F3.1, Ec. F3.1-1, p. 51: Mnl = Sec Fn ≤ Set Fy; φb en F3, p. 51."""
    uncapped, cap = sec * fn, set_ * fy
    mnl = min(uncapped, cap)
    return {"Sec_Fn_Nmm": uncapped, "Set_Fy_Nmm": cap, "Mnl_Nmm": mnl, "phi_b": PHI_B, "phi_Mnl_Nmm": PHI_B * mnl}


def f2_2(sf, zf, fy, mcre):
    """Sección F2.2, Ecs. F2.2-1 a F2.2-3, p. 50; φb en F2, p. 48.

    Mp = Zf Fy (F2.2-3); Mcre > 0.5 Mp: Mne = Mp (1 - 0.25 Mp/Mcre) (F2.2-1); Mcre ≤ 0.5 Mp: Mne = Mcre (F2.2-2).
    El tope Mne ≤ My solo se exige si Fy incluye conformado en frío (p. 51); aquí no se aplica.
    """
    mp = zf * fy
    if mcre > D("0.5") * mp:
        branch = "F2.2-1"
        mne = mp * (1 - D("0.25") * mp / mcre)
    else:
        branch = "F2.2-2"
        mne = mcre
    expected = {
        "My_Nmm": yield_moment(sf, fy),
        "Mp_Nmm": mp,
        "Mne_Nmm": mne,
        "phi_b": PHI_B,
        "phi_Mne_Nmm": PHI_B * mne,
    }
    return branch, expected


def section_terms(sf, zf, fy, yc, d):
    """My (F2.1-2, p. 48), Mp (F2.2-3, p. 50), ks (F3.2-3), βs (F3.2-4 = F4-3, pp. 52 y 55) y My3 (F3.2-5, p. 52).

    ks = Mp/My; βs = 2 yc/d ≥ 0.4; My3 = Mp - (Mp - My)/9.
    """
    my = yield_moment(sf, fy)
    mp = zf * fy
    return {
        "My_Nmm": my,
        "Mp_Nmm": mp,
        "ks": mp / my,
        "beta_s": max(2 * yc / d, BETA_S_MIN),
        "My3_Nmm": mp - (mp - my) / 9,
    }


def f3_2(sf, zf, fy, mne, mcrl, alpha_s, yc, d):
    """Sección F3.2, Ecs. F3.2-1 a F3.2-5, p. 52; φb en F3, p. 51.

    Mne_bar = menor de Mne y My; λl = sqrt(Mne_bar/Mcrl) (F3.2-2);
    Mnl = ks Mne_bar (1 + 0.10 αs λl²)/(1 + 0.55 βs λl²) ≤ My3 (F3.2-1), para λl ≤ 5.
    """
    terms = section_terms(sf, zf, fy, yc, d)
    mne_bar = min(mne, terms["My_Nmm"])
    lambda_l = (mne_bar / mcrl).sqrt()
    expected = {**terms, "Mne_bar_Nmm": mne_bar, "lambda_l": lambda_l}
    if lambda_l > LAMBDA_MAX:
        reason = "lambda_l > 5: la Ec. F3.2-1 solo se da para lambda_l <= 5 (F3.2, p. 52)"
        return {"out_of_scope": True, "reason": reason, **expected, "lambda_l_limit": LAMBDA_MAX}
    x = lambda_l**2
    uncapped = terms["ks"] * mne_bar * (1 + D("0.10") * alpha_s * x) / (1 + D("0.55") * terms["beta_s"] * x)
    mnl = min(uncapped, terms["My3_Nmm"])
    return {**expected, "Mnl_uncapped_Nmm": uncapped, "Mnl_Nmm": mnl, "phi_b": PHI_B, "phi_Mnl_Nmm": PHI_B * mnl}


def f4(sf, zf, fy, mcrd, alpha_s, yc, d):
    """Sección F4, Ecs. F4-1 a F4-3 y φb, pp. 54-55; My3 de la Ec. F3.2-5, p. 52.

    λd = sqrt(My/Mcrd) (F4-2); Mnd = Mp (1 + 0.07 αs λd²)/(1 + 0.60 βs λd²) ≤ My3 (F4-1), para λd ≤ 5.
    """
    terms = section_terms(sf, zf, fy, yc, d)
    lambda_d = (terms["My_Nmm"] / mcrd).sqrt()
    expected = {**terms, "lambda_d": lambda_d}
    if lambda_d > LAMBDA_MAX:
        reason = "lambda_d > 5: la Sección F4 solo se da para lambda_d <= 5 (p. 54)"
        return {"out_of_scope": True, "reason": reason, **expected, "lambda_d_limit": LAMBDA_MAX}
    x = lambda_d**2
    uncapped = terms["Mp_Nmm"] * (1 + D("0.07") * alpha_s * x) / (1 + D("0.60") * terms["beta_s"] * x)
    mnd = min(uncapped, terms["My3_Nmm"])
    return {**expected, "Mnd_uncapped_Nmm": uncapped, "Mnd_Nmm": mnd, "phi_b": PHI_B, "phi_Mnd_Nmm": PHI_B * mnd}


F2_1_CASES = [
    ("F2.1-01", "6400", "230", "C pequeño, Fy bajo"),
    ("F2.1-02", "12750", "275", "C mediano"),
    ("F2.1-03", "20000", "345", "mismo Sf y Fy que varios casos de F2.2"),
    ("F2.1-04", "33480.5", "340", "Sf con decimales"),
    ("F2.1-05", "58125", "380", "Z de 3 mm"),
    ("F2.1-06", "41260.75", "450", "Sf con decimales"),
    ("F2.1-07", "27300", "550", "acero de alta resistencia"),
    ("F2.1-08", "2185.4", "345", "módulo pequeño, eje débil"),
]

# (id, Sfc, Sf, Fy, Fcre, nota). Con Fy = 345: 2.78 Fy = 959.1 y 0.56 Fy = 193.2.
F2_1_MNE_CASES = [
    ("F2.1-Mne-01", "42000", "42000", "345", "1500", "Fcre > 2.78 Fy: Fn = Fy y Mne = My"),
    ("F2.1-Mne-02", "42000", "42000", "345", "959.1", "Fcre = 2.78 Fy exacto: el signo >= asigna F2.1-3"),
    ("F2.1-Mne-03", "42000", "42000", "345", "959.09", "justo por debajo de 2.78 Fy: F2.1-4 da Fn = 1.00009 Fy y rige el tope My"),
    ("F2.1-Mne-04", "42000", "42000", "345", "600", "zona inelástica (F2.1-4)"),
    ("F2.1-Mne-05", "80800", "80800", "230", "310", "zona inelástica, Fy bajo (F2.1-4)"),
    ("F2.1-Mne-06", "42000", "42000", "345", "193.21", "justo por encima de 0.56 Fy (F2.1-4)"),
    ("F2.1-Mne-07", "42000", "42000", "345", "193.2", "Fcre = 0.56 Fy exacto: el signo <= asigna F2.1-5"),
    ("F2.1-Mne-08", "42000", "42000", "345", "120", "pandeo elástico: Fn = Fcre (F2.1-5)"),
    ("F2.1-Mne-09", "19400", "7650", "345", "600", "Sfc > Sf (primera fluencia en tracción): rige el tope My"),
]

# (id, Sec, Set, Fn, Fy, nota)
F3_1_CASES = [
    ("F3.1-01", "36500", "42100", "345", "345", "eje neutro desplazado hacia la tracción: tope inactivo"),
    ("F3.1-02", "38200", "42600", "268.3", "345", "Fn < Fy: tope inactivo"),
    ("F3.1-03", "42000", "42000", "345", "345", "totalmente efectiva con Fn = Fy: igualdad exacta"),
    ("F3.1-04", "42000", "36500", "345", "345", "Set < Sec con Fn = Fy: rige el tope Set Fy"),
    ("F3.1-05", "42000", "36500", "290", "345", "Set < Sec con Fn < Fy: tope inactivo"),
]

F2_2_CASES = [
    ("F2.2-01", "20000", "24000", "345", "828000000", "Mcre = 100 Mp: Mne tiende a Mp y supera My (sin tope My)"),
    ("F2.2-02", "20000", "24000", "345", "12420001", "Mne justo por encima de My"),
    ("F2.2-03", "20000", "24000", "345", "12420000", "Mcre = 1.5 Mp con Zf/Sf = 1.2: Mne = My exacto"),
    ("F2.2-04", "20000", "24000", "345", "12419999", "Mne justo por debajo de My"),
    ("F2.2-05", "33000", "38500", "340", "13090000", "Mcre = Mp: Mne = 0.75 Mp"),
    ("F2.2-06", "27300", "31850.5", "550", "14300000", "relación Mcre/Mp no exacta, F2.2-1"),
    ("F2.2-07", "20000", "24000", "345", "4140001", "justo por encima de Mcre = 0.5 Mp (F2.2-1)"),
    ("F2.2-08", "20000", "24000", "345", "4140000", "transición exacta Mcre = 0.5 Mp: el signo <= asigna F2.2-2"),
    ("F2.2-09", "20000", "24000", "345", "4139999", "justo por debajo de Mcre = 0.5 Mp (F2.2-2)"),
    ("F2.2-10", "6400", "7480", "230", "395000", "pandeo elástico: Mne = Mcre (F2.2-2)"),
    ("F2.2-11", "20000", "24000", "345", "4222800", "Mcre/Mp = 0.51, 2 % por encima de la transición (F2.2-1)"),
    ("F2.2-12", "33000", "38500", "340", "7068600", "Mcre/Mp = 0.54, 8 % por encima de la transición (F2.2-1)"),
    ("F2.2-13", "20000", "24000", "345", "4719600", "Mcre/Mp = 0.57, 14 % por encima de la transición (F2.2-1)"),
    ("F2.2-14", "33000", "38500", "340", "6283200", "Mcre/Mp = 0.48, 4 % por debajo de la transición (F2.2-2)"),
]

# (id, Sf, Zf, Fy, Mne, Mcrl, alpha_s, yc, d, nota). Con Sf = 20000, Zf = 24000 y Fy = 345: My = 6.9e6, Mp = 8.28e6,
# ks = 1.2 y My3 = (53/54) Mp. Con Mne >= My, αs = 1 y βs = 1 el tope termina en λl² = 4/95, Mcrl = 23.75 My = 163875000;
# con αs = 0, en λl² = 1/29.15, Mcrl = 29.15 My = 201135000.
F3_2_CASES = [
    ("F3.2-01", "20000", "24000", "345", "7500000", "690000000", "1", "100", "200", "Mne > My: Mne_bar = My; tope My3 activo"),
    ("F3.2-02", "20000", "24000", "345", "7500000", "180262500", "1", "100", "200", "Mcrl 10 % por encima del fin del tope: activo"),
    ("F3.2-03", "20000", "24000", "345", "7500000", "163875001", "1", "100", "200", "justo antes del fin del tope: activo"),
    ("F3.2-04", "20000", "24000", "345", "7500000", "163875000", "1", "100", "200", "fin exacto del tope: Mnl = My3"),
    ("F3.2-05", "20000", "24000", "345", "7500000", "163874999", "1", "100", "200", "justo después del fin del tope: inactivo"),
    ("F3.2-06", "20000", "24000", "345", "7500000", "155681250", "1", "100", "200", "Mcrl 5 % por debajo del fin del tope: inactivo"),
    ("F3.2-07", "20000", "24000", "345", "7500000", "201135000", "0", "100", "200", "alpha_s = 0: fin exacto del tope en otro Mcrl"),
    ("F3.2-08", "20000", "24000", "345", "6900000", "6900000", "1", "100", "200", "Mne = My exacto, lambda_l = 1"),
    ("F3.2-09", "20000", "24000", "345", "7100000", "6900000", "1", "100", "200", "Mne 3 % mayor que My: mismo resultado que F3.2-08"),
    ("F3.2-10", "20000", "24000", "345", "6555000", "6900000", "1", "100", "200", "Mne 5 % menor que My: Mne_bar = Mne"),
    ("F3.2-11", "33000", "38500", "340", "7650000", "9180000", "1", "125", "250", "pandeo global activo, lambda_l < 1"),
    ("F3.2-12", "33000", "38500", "340", "7650000", "9180000", "0", "125", "250", "igual que F3.2-11 con alpha_s = 0"),
    ("F3.2-13", "2185.4", "3410", "345", "700000", "520000", "1", "38.6", "60", "eje débil, labios comprimidos: beta_s = 1.2867 > 1"),
    ("F3.2-14", "2185.4", "3410", "345", "700000", "520000", "1", "21.4", "60", "eje débil, alma comprimida: beta_s = 0.7133 < 1"),
    ("F3.2-15", "2185.4", "3410", "550", "1100000", "310000", "1", "10", "60", "2 yc/d = 1/3: piso beta_s = 0.4 activo"),
    ("F3.2-16", "2185.4", "3410", "550", "1100000", "310000", "1", "12", "60", "2 yc/d = 0.4 exacto: mismo resultado que F3.2-15"),
    ("F3.2-17", "2185.4", "3410", "550", "1100000", "310000", "1", "12.6", "60", "2 yc/d = 0.42: piso inactivo"),
    ("F3.2-18", "20000", "24000", "345", "6900000", "276001", "1", "100", "200", "justo por debajo de lambda_l = 5: válido"),
    ("F3.2-19", "20000", "24000", "345", "6900000", "276000", "1", "100", "200", "lambda_l = 5 exacto: válido por el signo <="),
    ("F3.2-20", "20000", "24000", "345", "6900000", "275999", "1", "100", "200", "justo por encima de lambda_l = 5: fuera de validez"),
    ("F3.2-21", "20000", "24000", "345", "6500000", "262200", "1", "100", "200", "sqrt(My/Mcrl) > 5 pero sqrt(Mne/Mcrl) < 5: válido"),
    ("F3.2-22", "20000", "24000", "345", "6500000", "240000", "0", "100", "200", "lambda_l = 5.2: fuera de validez"),
]

# (id, Sf, Zf, Fy, Mcrd, alpha_s, yc, d, nota). Mismos My, Mp y My3: con αs = 1 y βs = 1 el tope termina en
# λd² = 1/28.02, Mcrd = 28.02 My = 193338000; con αs = 0, en λd² = 1/31.8, Mcrd = 31.8 My = 219420000.
F4_CASES = [
    ("F4-01", "20000", "24000", "345", "690000000", "1", "100", "200", "lambda_d = 0.1: tope My3 activo"),
    ("F4-02", "20000", "24000", "345", "212671800", "1", "100", "200", "Mcrd 10 % por encima del fin del tope: activo"),
    ("F4-03", "20000", "24000", "345", "193338001", "1", "100", "200", "justo antes del fin del tope: activo"),
    ("F4-04", "20000", "24000", "345", "193338000", "1", "100", "200", "fin exacto del tope: Mnd = My3"),
    ("F4-05", "20000", "24000", "345", "193337999", "1", "100", "200", "justo después del fin del tope: inactivo"),
    ("F4-06", "20000", "24000", "345", "183671100", "1", "100", "200", "Mcrd 5 % por debajo del fin del tope: inactivo"),
    ("F4-07", "20000", "24000", "345", "219420000", "0", "100", "200", "alpha_s = 0: fin exacto del tope en otro Mcrd"),
    ("F4-08", "20000", "24000", "345", "6900000", "1", "100", "200", "lambda_d = 1"),
    ("F4-09", "33000", "38500", "340", "8415000", "1", "125", "250", "lambda_d no exacto, alpha_s = 1"),
    ("F4-10", "33000", "38500", "340", "8415000", "0", "125", "250", "igual que F4-09 con alpha_s = 0"),
    ("F4-11", "2185.4", "3410", "345", "610000", "0", "38.6", "60", "eje débil, labios comprimidos: beta_s = 1.2867 > 1"),
    ("F4-12", "27300", "31850.5", "550", "5900000", "1", "72", "200", "beta_s = 0.72 < 1, acero de alta resistencia"),
    ("F4-13", "2185.4", "3410", "550", "310000", "0", "10", "60", "2 yc/d = 1/3: piso beta_s = 0.4 activo"),
    ("F4-14", "2185.4", "3410", "550", "310000", "0", "12", "60", "2 yc/d = 0.4 exacto: mismo resultado que F4-13"),
    ("F4-15", "2185.4", "3410", "550", "310000", "0", "12.6", "60", "2 yc/d = 0.42: piso inactivo"),
    ("F4-16", "20000", "24000", "345", "276001", "1", "100", "200", "justo por debajo de lambda_d = 5: válido"),
    ("F4-17", "20000", "24000", "345", "276000", "1", "100", "200", "lambda_d = 5 exacto: válido por el signo <="),
    ("F4-18", "20000", "24000", "345", "275999", "1", "100", "200", "justo por encima de lambda_d = 5: fuera de validez"),
    ("F4-19", "20000", "24000", "345", "200000", "0", "100", "200", "lambda_d = 5.87: fuera de validez"),
]


def build():
    cases = []
    for case_id, sf, fy, note in F2_1_CASES:
        inputs = {"Sf_mm3": D(sf), "Fy_MPa": D(fy)}
        cases.append(case(case_id, "F2.1", ["F2.1-2"], [48, 49], inputs, {"My_Nmm": yield_moment(*inputs.values())}, note))
    for case_id, sfc, sf, fy, fcre, note in F2_1_MNE_CASES:
        inputs = {"Sfc_mm3": D(sfc), "Sf_mm3": D(sf), "Fy_MPa": D(fy), "Fcre_MPa": D(fcre)}
        branch, expected = f2_1(*inputs.values())
        cases.append(case(case_id, "F2.1 (Mne)", ["F2.1-1", "F2.1-2", branch], [48, 49], inputs, expected, note))
    for case_id, sec, set_, fn, fy, note in F3_1_CASES:
        inputs = {"Sec_mm3": D(sec), "Set_mm3": D(set_), "Fn_MPa": D(fn), "Fy_MPa": D(fy)}
        cases.append(case(case_id, "F3.1", ["F3.1-1"], [51], inputs, f3_1(*inputs.values()), note))
    for case_id, sf, zf, fy, mcre, note in F2_2_CASES:
        inputs = {"Sf_mm3": D(sf), "Zf_mm3": D(zf), "Fy_MPa": D(fy), "Mcre_Nmm": D(mcre)}
        branch, expected = f2_2(*inputs.values())
        cases.append(case(case_id, "F2.2", ["F2.1-2", branch, "F2.2-3"], [48, 50, 51], inputs, expected, note))
    for case_id, *data, note in F3_2_CASES:
        keys = ("Sf_mm3", "Zf_mm3", "Fy_MPa", "Mne_Nmm", "Mcrl_Nmm", "alpha_s", "yc_mm", "d_mm")
        inputs = dict(zip(keys, map(D, data), strict=True))
        equations = ["F2.1-2", "F2.2-3", "F3.2-1", "F3.2-2", "F3.2-3", "F3.2-4", "F3.2-5"]
        cases.append(case(case_id, "F3.2", equations, [48, 50, 51, 52], inputs, f3_2(*inputs.values()), note))
    for case_id, *data, note in F4_CASES:
        keys = ("Sf_mm3", "Zf_mm3", "Fy_MPa", "Mcrd_Nmm", "alpha_s", "yc_mm", "d_mm")
        inputs = dict(zip(keys, map(D, data), strict=True))
        equations = ["F2.1-2", "F2.2-3", "F3.2-3", "F3.2-5", "F4-1", "F4-2", "F4-3"]
        cases.append(case(case_id, "F4", equations, [48, 50, 52, 54, 55], inputs, f4(*inputs.values()), note))
    return cases


if __name__ == "__main__":
    sections = "Secciones F2 (p. 48), F2.1 (pp. 48-49), F2.2 (pp. 50-51), F3.1 (p. 51), F3.2 (p. 52) y F4 (pp. 54-55)"
    write_reference("chapter_f", sections, build())
