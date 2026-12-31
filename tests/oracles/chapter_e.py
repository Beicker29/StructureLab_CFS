"""Oráculo del Capítulo E de AISI S100-24: E2 (fluencia y pandeo global), E3.1 (pandeo local, ancho efectivo),
E3.2 (pandeo local, DSM) y E4 (pandeo distorsional).

Miembros sin agujeros, LRFD. Fcre, Pcrl y Pcrd son datos: el Apéndice 2 no se calcula aquí. Ae también es dato en E3.1:
las áreas efectivas de sección completa están en appendix_1.py.
"""

from decimal import Decimal as D

from _common import case, write_reference

PHI_C = D("0.85")  # E2, p. 43; E3, p. 44 y E4, p. 46: φc = 0.85 (LRFD)
LAMBDA_L_MAX = D(5)  # E3.2, p. 45: "as follows for λl ≤ 5"
LAMBDA_D_MAX = D(5)  # E4, p. 46: "in accordance with this section for λd ≤ 5"


def e2(ag, fy, fcre):
    """Sección E2, Ecs. E2-1 a E2-4, p. 43.

    λc = sqrt(Fy/Fcre) (E2-4); λc ≤ 1.5: Fn = 0.658^(λc²) Fy (E2-2);
    λc > 1.5: Fn = (0.877/λc²) Fy (E2-3); Pne = Ag Fn (E2-1).
    """
    lambda_c = (fy / fcre).sqrt()
    if lambda_c <= D("1.5"):
        branch = "E2-2"
        fn = D("0.658") ** (lambda_c**2) * fy
    else:
        branch = "E2-3"
        fn = D("0.877") / lambda_c**2 * fy
    pne = ag * fn
    return branch, {"lambda_c": lambda_c, "Fn_MPa": fn, "Pne_N": pne, "phi_c": PHI_C, "phi_Pne_N": PHI_C * pne}


def e3_1(ag, ae, fn):
    """Sección E3.1, Ec. E3.1-1, p. 44: Pnl = Ae Fn ≤ Pne, con Fn de E2 y Pne = Ag Fn (E2-1, p. 43); φc en E3, p. 44."""
    pne, uncapped = ag * fn, ae * fn
    pnl = min(uncapped, pne)
    return {"Pne_N": pne, "Pnl_uncapped_N": uncapped, "Pnl_N": pnl, "phi_c": PHI_C, "phi_Pnl_N": PHI_C * pnl}


def e3_2(pne, pcrl):
    """Sección E3.2, Ecs. E3.2-1 y E3.2-2, p. 45; φc en E3, p. 44.

    λl = sqrt(Pne/Pcrl) (E3.2-2); Pnl = 1.2 Pne (1 + 0.10 λl²)/(1 + 0.55 λl²) ≤ Pne (E3.2-1), para λl ≤ 5.
    """
    lambda_l = (pne / pcrl).sqrt()
    if lambda_l > LAMBDA_L_MAX:
        return {
            "out_of_scope": True,
            "reason": "lambda_l > 5: la Ec. E3.2-1 solo se da para lambda_l <= 5 (E3.2, p. 45)",
            "lambda_l": lambda_l,
            "lambda_l_limit": LAMBDA_L_MAX,
        }
    uncapped = D("1.2") * pne * (1 + D("0.10") * lambda_l**2) / (1 + D("0.55") * lambda_l**2)
    pnl = min(uncapped, pne)
    return {
        "lambda_l": lambda_l,
        "Pnl_uncapped_N": uncapped,
        "Pnl_N": pnl,
        "phi_c": PHI_C,
        "phi_Pnl_N": PHI_C * pnl,
    }


def e4(ag, fy, pcrd):
    """Sección E4, Ecs. E4-1 a E4-3 y φc, p. 46.

    Py = Ag Fy (E4-3); λd = sqrt(Py/Pcrd) (E4-2);
    Pnd = 1.2 Py (1 + 0.05 λd²)/(1 + 0.67 λd²) ≤ Py (E4-1), para λd ≤ 5.
    """
    py = ag * fy
    lambda_d = (py / pcrd).sqrt()
    if lambda_d > LAMBDA_D_MAX:
        return {
            "out_of_scope": True,
            "reason": "lambda_d > 5: la Sección E4 solo se da para lambda_d <= 5 (p. 46)",
            "Py_N": py,
            "lambda_d": lambda_d,
            "lambda_d_limit": LAMBDA_D_MAX,
        }
    uncapped = D("1.2") * py * (1 + D("0.05") * lambda_d**2) / (1 + D("0.67") * lambda_d**2)
    pnd = min(uncapped, py)
    return {
        "Py_N": py,
        "lambda_d": lambda_d,
        "Pnd_uncapped_N": uncapped,
        "Pnd_N": pnd,
        "phi_c": PHI_C,
        "phi_Pnd_N": PHI_C * pnd,
    }


E2_CASES = [
    ("E2-01", "480", "345", "5520", "lambda_c = 0.25: columna corta, Fn cercano a Fy (E2-2)"),
    ("E2-02", "250", "230", "920", "lambda_c = 0.5 (E2-2)"),
    ("E2-03", "612.5", "340", "340", "lambda_c = 1: Fn = 0.658 Fy (E2-2)"),
    ("E2-04", "935", "550", "310", "lambda_c no exacto, acero de alta resistencia (E2-2)"),
    ("E2-05", "500", "450", "200.01", "justo por debajo de lambda_c = 1.5 (E2-2)"),
    ("E2-06", "500", "450", "200", "transición exacta lambda_c = 1.5: el signo <= asigna E2-2"),
    ("E2-07", "500", "450", "199.99", "justo por encima de lambda_c = 1.5 (E2-3); las ramas no son continuas"),
    ("E2-08", "720", "345", "86.25", "lambda_c = 2 (E2-3)"),
    ("E2-09", "318.4", "550", "97.3", "lambda_c no exacto, acero de alta resistencia (E2-3)"),
    ("E2-10", "250", "230", "14.375", "lambda_c = 4: columna muy esbelta; E2 no declara límite superior (E2-3)"),
]

E3_1_CASES = [
    ("E3.1-01", "699", "512.4", "241.7", "sección con pandeo local: Ae < Ag"),
    ("E3.1-02", "545", "545", "230", "sección totalmente efectiva: Ae = Ag, Pnl = Pne exacto"),
    ("E3.1-03", "545", "548", "230", "Ae > Ag, dato artificial: solo comprueba el tope Pne"),
]

E3_2_CASES = [
    ("E3.2-01", "150000", "2400000", "lambda_l = 0.25: tope Pne activo"),
    ("E3.2-02", "200000", "430001", "justo antes del fin del tope: tope Pne activo"),
    ("E3.2-03", "200000", "430000", "fin exacto del tope: lambda_l² = 20/43, 1.2(1+0.10x) = 1+0.55x, Pnl = Pne"),
    ("E3.2-04", "200000", "429999", "justo después del fin del tope: tope inactivo"),
    ("E3.2-05", "160000", "160000", "lambda_l = 1: Pnl = 1.2 Pne (1.10/1.55)"),
    ("E3.2-06", "237500", "88350", "lambda_l no exacto, tope inactivo"),
    ("E3.2-07", "90000", "10000", "lambda_l = 3"),
    ("E3.2-08", "200000", "8001", "justo por debajo de lambda_l = 5: válido"),
    ("E3.2-09", "200000", "8000", "lambda_l = 5 exacto: válido por el signo <="),
    ("E3.2-10", "200000", "7999", "justo por encima de lambda_l = 5: fuera de validez"),
    ("E3.2-11", "180000", "5000", "lambda_l = 6: fuera de validez"),
]

# Fin exacto del tope Pnd = Py: 1.2(1 + 0.05x) = 1 + 0.67x, x = λd² = 20/61, Pcrd = 3.05 Py.
E4_CASES = [
    ("E4-01", "500", "400", "3200000", "lambda_d = 0.25: tope Py activo"),
    ("E4-02", "500", "400", "671000", "Pcrd 10 % por encima del fin del tope: tope Py activo"),
    ("E4-03", "500", "400", "610001", "justo antes del fin del tope: tope Py activo"),
    ("E4-04", "500", "400", "610000", "fin exacto del tope: lambda_d² = 20/61, Pnd = Py"),
    ("E4-05", "500", "400", "609999", "justo después del fin del tope: tope inactivo"),
    ("E4-06", "500", "400", "579500", "Pcrd 5 % por debajo del fin del tope: tope inactivo"),
    ("E4-07", "699", "345", "241155", "lambda_d = 1: Pnd = 1.2 Py (1.05/1.67)"),
    ("E4-08", "272.4", "550", "88350", "lambda_d no exacto, acero de alta resistencia"),
    ("E4-09", "1085", "230", "62387.5", "lambda_d = 2"),
    ("E4-10", "500", "400", "8800", "Pcrd 10 % por encima de lambda_d = 5: válido"),
    ("E4-11", "500", "400", "8001", "justo por debajo de lambda_d = 5: válido"),
    ("E4-12", "500", "400", "8000", "lambda_d = 5 exacto: válido por el signo <="),
    ("E4-13", "500", "400", "7999", "justo por encima de lambda_d = 5: fuera de validez"),
    ("E4-14", "272.4", "550", "4161.666666", "lambda_d cercano a 6: fuera de validez"),
]


def build():
    cases = []
    for case_id, ag, fy, fcre, note in E2_CASES:
        inputs = {"Ag_mm2": D(ag), "Fy_MPa": D(fy), "Fcre_MPa": D(fcre)}
        branch, expected = e2(*inputs.values())
        cases.append(case(case_id, "E2", ["E2-1", branch, "E2-4"], [43], inputs, expected, note))
    for case_id, ag, ae, fn, note in E3_1_CASES:
        inputs = {"Ag_mm2": D(ag), "Ae_mm2": D(ae), "Fn_MPa": D(fn)}
        cases.append(case(case_id, "E3.1", ["E2-1", "E3.1-1"], [43, 44], inputs, e3_1(*inputs.values()), note))
    for case_id, pne, pcrl, note in E3_2_CASES:
        inputs = {"Pne_N": D(pne), "Pcrl_N": D(pcrl)}
        cases.append(case(case_id, "E3.2", ["E3.2-1", "E3.2-2"], [44, 45], inputs, e3_2(*inputs.values()), note))
    for case_id, ag, fy, pcrd, note in E4_CASES:
        inputs = {"Ag_mm2": D(ag), "Fy_MPa": D(fy), "Pcrd_N": D(pcrd)}
        cases.append(case(case_id, "E4", ["E4-1", "E4-2", "E4-3"], [46], inputs, e4(*inputs.values()), note))
    return cases


if __name__ == "__main__":
    write_reference("chapter_e", "Secciones E2 (p. 43), E3 y E3.1 (p. 44), E3.2 (p. 45) y E4 (p. 46)", build())
