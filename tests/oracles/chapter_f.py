"""Oráculo del Capítulo F de AISI S100-24: My de F2.1 y Mne de F2.2 (fluencia y pandeo global, DSM).

Miembros sin agujeros, LRFD, sin incremento por conformado en frío (A3.3.2 no se usa).
Mcre es dato: el Apéndice 2 no se calcula aquí.
"""

from decimal import Decimal as D

from _common import case, write_reference

PHI_B = D("0.90")  # F2, p. 48: φb = 0.90 (LRFD)


def yield_moment(sf, fy):
    """Sección F2.1, Ec. F2.1-2, p. 48: My = Sf Fy. Sf: módulo elástico bruto de la primera fibra que fluye (p. 49)."""
    return sf * fy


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


def build():
    cases = []
    for case_id, sf, fy, note in F2_1_CASES:
        inputs = {"Sf_mm3": D(sf), "Fy_MPa": D(fy)}
        cases.append(case(case_id, "F2.1", ["F2.1-2"], [48, 49], inputs, {"My_Nmm": yield_moment(*inputs.values())}, note))
    for case_id, sf, zf, fy, mcre, note in F2_2_CASES:
        inputs = {"Sf_mm3": D(sf), "Zf_mm3": D(zf), "Fy_MPa": D(fy), "Mcre_Nmm": D(mcre)}
        branch, expected = f2_2(*inputs.values())
        cases.append(case(case_id, "F2.2", ["F2.1-2", branch, "F2.2-3"], [48, 50, 51], inputs, expected, note))
    return cases


if __name__ == "__main__":
    write_reference("chapter_f", "Secciones F2 (p. 48), F2.1 solo My (pp. 48-49) y F2.2 (pp. 50-51)", build())
