"""Oráculo del Capítulo G de AISI S100-24: G2.1 y G2.3 (cortante), G5 (web crippling) y G8.1 (bimomento), LRFD.

C y Z con labio de un alma, sin agujeros y sin rigidizadores transversales. De las Tablas G5-2 y G5-3 se transcriben
las filas de alas «Stiffened or Partially Stiffened»; las de alas no rigidizadas no aplican a perfiles con labio.
De G8.1 solo la primera fluencia (Ecs. G8.1-1 y G8.1-2); la alternativa con reserva inelástica (G8.1-3 a -6) no se usa.
"""

from decimal import Decimal as D

from _common import case, pi, write_reference

E = D(203000)  # MPa, p. 2-3: "29,500 ksi (203,000 MPa, or 2,070,000 kg/cm²)"
MU = D("0.30")  # Símbolos, p. xxxii: "Poisson's ratio of steel = 0.30"
PI = pi()
PHI_B_TORSION = D("0.90")  # G8.1, p. 67: φb = 0.90 (LRFD), para el bimomento
PHI_V = D("0.90")  # G2, p. 56: φv = 0.90 (LRFD), para miembros dentro de B4
KV_UNREINFORCED = D("5.34")  # G2.3(a), p. 57: "For unreinforced webs, kv = 5.34"
WEB_LIMIT = D(200)  # B4.1(a), p. 25: "For unreinforced webs: h/t ≤ 200"; G5, pp. 61 a 63: h/t ≤ 200


def out(reason, **values):
    return {"out_of_scope": True, "reason": reason, **values}


# --- G2 Cortante -----------------------------------------------------------------------------------------------------


def g2_1(h, t, fy, vcr):
    """Sección G2.1, Ecs. G2.1-1 a G2.1-3, pp. 56-57; φv en G2, p. 56; límite h/t en B4.1(a), p. 25.

    Vy = 0.6 h t Fy (-3); λv = sqrt(Vy/Vcr) (-2); Vn = 1.2 Vy/(1 + 0.57 λv²) ≤ Vy (-1). h: parte plana del alma.
    """
    if h / t > WEB_LIMIT:
        return out("h/t > 200: alma sin refuerzo fuera de B4.1(a) (p. 25)", h_over_t=h / t, h_over_t_limit=WEB_LIMIT)
    vy = D("0.6") * h * t * fy
    lambda_v = (vy / vcr).sqrt()
    uncapped = D("1.2") * vy / (1 + D("0.57") * lambda_v**2)
    vn = min(uncapped, vy)
    return {
        "h_over_t": h / t,
        "Vy_N": vy,
        "lambda_v": lambda_v,
        "Vn_uncapped_N": uncapped,
        "Vn_N": vn,
        "phi_v": PHI_V,
        "phi_Vn_N": PHI_V * vn,
    }


def g2_3(h, t):
    """Sección G2.3, Ecs. G2.3-1 a G2.3-3, p. 57: Vcr = Aw Fcr; Aw = h t; Fcr = π² E kv/(12 (1 - μ²)(h/t)²); kv = 5.34."""
    fcr = PI**2 * E * KV_UNREINFORCED / (12 * (1 - MU**2) * (h / t) ** 2)
    return {"kv": KV_UNREINFORCED, "Aw_mm2": h * t, "Fcr_MPa": fcr, "Vcr_N": h * t * fcr}


# --- G5 Web crippling ------------------------------------------------------------------------------------------------

# Tablas G5-2 (C, p. 62) y G5-3 (Z, p. 63), alas rigidizadas o parcialmente rigidizadas:
# (sujeción, caso): (C, CR, CN, Ch, φw LRFD, R/t máximo). EOF/IOF: one-flange end/interior; ETF/ITF: two-flange.
TABLES = {
    "C": {
        ("fastened", "EOF"): ("4", "0.14", "0.35", "0.02", "0.85", "9"),
        ("fastened", "IOF"): ("13", "0.23", "0.14", "0.01", "0.90", "5"),
        ("fastened", "ETF"): ("7.5", "0.08", "0.12", "0.048", "0.85", "12"),
        ("fastened", "ITF"): ("20", "0.10", "0.08", "0.031", "0.85", "12"),
        ("unfastened", "EOF"): ("4", "0.14", "0.35", "0.02", "0.80", "5"),
        ("unfastened", "IOF"): ("13", "0.23", "0.14", "0.01", "0.90", "5"),
        ("unfastened", "ETF"): ("13", "0.32", "0.05", "0.04", "0.90", "3"),
        ("unfastened", "ITF"): ("24", "0.52", "0.15", "0.001", "0.80", "3"),
    },
    "Z": {
        ("fastened", "EOF"): ("4", "0.14", "0.35", "0.02", "0.85", "9"),
        ("fastened", "IOF"): ("13", "0.23", "0.14", "0.01", "0.90", "5.5"),
        ("fastened", "ETF"): ("9", "0.05", "0.16", "0.052", "0.85", "12"),
        ("fastened", "ITF"): ("24", "0.07", "0.07", "0.04", "0.80", "12"),
        ("unfastened", "EOF"): ("5", "0.09", "0.02", "0.001", "0.85", "5"),
        ("unfastened", "IOF"): ("13", "0.23", "0.14", "0.01", "0.90", "5"),
        ("unfastened", "ETF"): ("13", "0.32", "0.05", "0.04", "0.90", "3"),
        ("unfastened", "ITF"): ("24", "0.52", "0.15", "0.001", "0.80", "3"),
    },
}
TABLE_NAME = {"C": "Table G5-2", "Z": "Table G5-3"}
TABLE_PAGE = {"C": 62, "Z": 63}
N_MIN = D(19)  # G5, p. 60: "Bearing length (3/4 in. (19 mm) minimum)"
N_T_LIMIT = D(210)  # pp. 62 y 63
N_H_LIMIT = D("2.0")  # pp. 62 y 63
D_MIN_C_ITF = D(110)  # Tabla G5-2, p. 62, fila «Fastened, two-flange, interior»: "d ≥ 4.5 in. (110 mm)"
ITF_EDGE = {"fastened": D("2.5"), "unfastened": D("1.5")}  # pp. 62 y 63: distancia mínima al extremo, en múltiplos de h


def classify(h, clear_opposite, edge_to_end):
    """Definiciones de G5, p. 61: one-flange si la distancia libre entre apoyos opuestos ≥ 1.5h, two-flange si < 1.5h;
    end si la distancia del borde del apoyo al extremo del miembro ≤ 1.5h, interior si > 1.5h."""
    flange = "one-flange" if clear_opposite >= D("1.5") * h else "two-flange"
    position = "end" if edge_to_end <= D("1.5") * h else "interior"
    label = {"one-flange": "OF", "two-flange": "TF"}[flange]
    return {"loading": flange, "position": position, "load_case": {"end": "E", "interior": "I"}[position] + label}


def nominal(row, h, t, fy, r, n):
    """Ec. G5-1, p. 60: Pn = C t² Fy sin θ (1 - CR √(R/t)) (1 + CN √(N/t)) (1 - Ch √(h/t)), con θ = 90° (sin θ = 1)."""
    c, cr, cn, ch = map(D, row[:4])
    return c * t**2 * fy * (1 - cr * (r / t).sqrt()) * (1 + cn * (n / t).sqrt()) * (1 - ch * (h / t).sqrt())


def g5(shape, support, load_case, h, t, fy, r, n, theta, d, edge_to_end, overhang):
    """Sección G5, pp. 60-63: límites de la tabla, Ec. G5-1 y, con voladizo, Ecs. G5-2 y G5-3.

    Pnc = α Pn, no mayor que la Pn de la fila IOF de la misma tabla y sujeción; α = 1.34 (Lo/h)^0.26/(0.009 h/t + 0.3) ≥ 1.0
    si 0.5 ≤ Lo/h ≤ 1.5 y h/t ≤ 154, y α = 1 fuera de esos límites. Pn es por alma. φw de la fila EOF también para Pnc.
    """
    row = TABLES[shape][support, load_case]
    r_limit = D(row[5])
    limits = [
        ("theta != 90°", theta != 90, theta, D(90)),
        ("h/t > 200", h / t > WEB_LIMIT, h / t, WEB_LIMIT),
        ("N/t > 210", n / t > N_T_LIMIT, n / t, N_T_LIMIT),
        ("N/h > 2.0", n / h > N_H_LIMIT, n / h, N_H_LIMIT),
        ("N < 19 mm", n < N_MIN, n, N_MIN),
        ("R/t mayor que el de la fila", r / t > r_limit, r / t, r_limit),
    ]
    if load_case == "ITF":
        needed = ITF_EDGE[support] * h
        limits.append(("distancia al extremo menor que la exigida a ITF", edge_to_end < needed, edge_to_end, needed))
        if (shape, support) == ("C", "fastened"):
            limits.append(("d < 110 mm", d < D_MIN_C_ITF, d, D_MIN_C_ITF))
    for name, violated, value, limit in limits:
        if violated:
            return out(f"{name}: fuera de la {TABLE_NAME[shape]} (G5, pp. 60-63)", value=value, limit=limit)
    pn = nominal(row, h, t, fy, r, n)
    phi_w = D(row[4])
    result = {**dict(zip(("C", "CR", "CN", "Ch"), map(D, row[:4]), strict=True)), "Pn_N": pn, "phi_w": phi_w}
    if overhang is None:
        return {**result, "phi_Pn_N": phi_w * pn}
    if load_case != "EOF":
        raise ValueError("Ec. G5-2: solo end one-flange")
    ratio = overhang / h
    within = D("0.5") <= ratio <= D("1.5") and h / t <= 154
    alpha_uncapped = D("1.34") * ratio ** D("0.26") / (D("0.009") * h / t + D("0.3"))
    alpha = max(alpha_uncapped, D(1)) if within else D(1)
    interior = nominal(TABLES[shape][support, "IOF"], h, t, fy, r, n)
    pnc = min(alpha * pn, interior)
    return {
        **result,
        "Lo_over_h": ratio,
        "alpha_within_limits": within,
        "alpha_equation": alpha_uncapped,
        "alpha": alpha,
        "Pn_IOF_N": interior,
        "Pnc_N": pnc,
        "interior_cap_active": alpha * pn > interior,
        "phi_Pnc_N": phi_w * pnc,
    }


# --- G8 Torsión ------------------------------------------------------------------------------------------------------


def g8_1(fy, cw, wn_max):
    """Sección G8.1, Ecs. G8.1-1 y G8.1-2, pp. 67-68: Bn = By; By = Fy Cw/ωn,max; φb = 0.90 (LRFD), p. 67.

    ωn,max: «Maximum magnitude of normalized unit warping property of cross-section, taken as positive» (p. 68).
    MPa · mm⁶/mm² = N·mm². Con agujeros, Cw y ωn,max son los de la sección neta (p. 68).
    """
    by = fy * cw / wn_max
    bn = by
    return {"By_Nmm2": by, "Bn_Nmm2": bn, "phi_b": PHI_B_TORSION, "phi_Bn_Nmm2": PHI_B_TORSION * bn}


# --- Casos -----------------------------------------------------------------------------------------------------------

# Vy = 0.6·190·2·345 = 78660 N; el tope termina en λv² = 0.2/0.57 = 20/57, Vcr = 2.85 Vy = 224181 N.
G2_1_CASES = [
    ("01", "190", "2", "345", "786600", "Vcr = 10 Vy: tope Vy activo"),
    ("02", "190", "2", "345", "224182", "justo antes del fin del tope: activo"),
    ("03", "190", "2", "345", "224181", "fin exacto del tope: lambda_v² = 20/57, Vn = Vy"),
    ("04", "190", "2", "345", "224180", "justo después del fin del tope: inactivo"),
    ("05", "190", "2", "345", "212971.95", "Vcr 5 % por debajo del fin del tope: inactivo"),
    ("06", "190", "2", "345", "78660", "lambda_v = 1: Vn = 1.2 Vy/1.57"),
    ("07", "240", "1.5", "230", "12420", "lambda_v = 2: G2.1 no declara límite de lambda_v"),
    ("08", "200", "1", "380", "4900", "h/t = 200 exacto: válido"),
    ("09", "200.1", "1", "380", "4900", "h/t apenas mayor que 200: fuera de B4.1(a)"),
]
G2_3_CASES = [
    ("01", "190", "2", "C 200x60x20x2, R = 3: h = 200 - 2(3 + 2)"),
    ("02", "91", "3", "alma robusta"),
    ("03", "242", "1.5", "alma esbelta"),
]
G2_CASES = [
    ("01", "190", "2", "345", "Vcr del alma sola con kv = 5.34 y Vn"),
    ("02", "91", "3", "230", "alma robusta: tope Vy activo"),
    ("03", "242", "1.5", "380", "alma esbelta"),
]

CLASS_CASES = [
    ("01", "190", "285", "285", "1.5h exacto en ambas distancias: one-flange (≥) y end (≤)"),
    ("02", "190", "284.9", "285", "distancia libre apenas menor que 1.5h: two-flange, end"),
    ("03", "190", "285", "285.1", "distancia al extremo apenas mayor que 1.5h: one-flange, interior"),
    ("04", "190", "150", "600", "two-flange, interior"),
]

# h = 190, t = 2, N = 100, Fy = 345 (h/t = 95, N/t = 50, N/h = 0.526). Cada fila se evalúa con R/t en su límite exacto y
# apenas por encima. ITF lleva 600 mm al extremo (3.16h).
# (id, forma, sujeción, caso, h, t, Fy, R, N, θ, d, distancia al extremo, Lo, nota)
G5_EXTRA = [
    ("33", "C", "unfastened", "EOF", "190", "2", "345", "3", "100", "90", "200", "0", None, "C típica, R/t = 1.5"),
    ("34", "Z", "fastened", "EOF", "242", "1.5", "380", "2.5", "75", "90", "250", "0", None, "Z típica"),
    ("35", "C", "fastened", "IOF", "91", "3", "230", "1.5", "50", "90", "100", "900", None, "alma robusta"),
    ("36", "Z", "unfastened", "IOF", "192.8", "1.6", "300", "2", "60", "90", "200", "900", None, "h/t = 120.5"),
    ("37", "C", "unfastened", "IOF", "200", "1", "380", "2", "50", "90", "206", "900", None, "h/t = 200 exacto: válido"),
    ("38", "C", "unfastened", "IOF", "200.1", "1", "380", "2", "50", "90", "206.1", "900", None, "h/t > 200"),
    ("39", "C", "unfastened", "IOF", "190", "1.2", "345", "2", "252", "90", "196.4", "900", None, "N/t = 210 exacto: válido"),
    ("40", "C", "unfastened", "IOF", "190", "1.2", "345", "2", "252.1", "90", "196.4", "900", None, "N/t > 210"),
    ("41", "Z", "unfastened", "IOF", "90", "2", "345", "3", "180", "90", "100", "900", None, "N/h = 2.0 exacto: válido"),
    ("42", "Z", "unfastened", "IOF", "90", "2", "345", "3", "180.1", "90", "100", "900", None, "N/h > 2.0"),
    ("43", "C", "unfastened", "EOF", "190", "2", "345", "3", "19", "90", "200", "0", None, "N = 19 mm exacto: válido"),
    ("44", "C", "unfastened", "EOF", "190", "2", "345", "3", "18.9", "90", "200", "0", None, "N < 19 mm"),
    ("45", "Z", "unfastened", "EOF", "190", "2", "345", "3", "100", "80", "200", "0", None, "θ = 80°: la Tabla G5-3 exige θ = 90°"),
    ("46", "C", "fastened", "ITF", "190", "2", "345", "3", "100", "90", "200", "475", None, "distancia al extremo 2.5h exacta: válido"),
    ("47", "C", "fastened", "ITF", "190", "2", "345", "3", "100", "90", "200", "474.9", None, "interior (> 1.5h) pero < 2.5h"),
    ("48", "Z", "fastened", "ITF", "190", "2", "345", "3", "100", "90", "200", "400", None, "Z, interior (> 1.5h) pero < 2.5h"),
    ("49", "C", "unfastened", "ITF", "190", "2", "345", "3", "100", "90", "200", "286", None, "sin sujetar basta 1.5h: válido (1.505h)"),
    ("50", "C", "fastened", "ITF", "100", "2", "345", "3", "50", "90", "110", "600", None, "d = 110 mm exacto: válido"),
    ("51", "C", "fastened", "ITF", "99.9", "2", "345", "3", "50", "90", "109.9", "600", None, "d < 110 mm"),
    (
        "52",
        "C",
        "fastened",
        "ITF",
        "102",
        "2",
        "345",
        "3",
        "50",
        "90",
        "112",
        "600",
        None,
        "d = 112 mm: ≥ 110 mm pero < 4.5 in. (114.3 mm)",
    ),
    ("53", "Z", "fastened", "ITF", "90", "2", "345", "3", "50", "90", "100", "600", None, "la Tabla G5-3 no limita d: válido"),
    ("54", "C", "unfastened", "ITF", "90", "2", "345", "3", "50", "90", "100", "600", None, "sin sujetar no se limita d: válido"),
    ("55", "C", "unfastened", "EOF", "190", "2", "345", "3", "100", "90", "200", "200", "200", "voladizo: α > 1, tope inactivo"),
    ("56", "C", "unfastened", "EOF", "190", "2", "345", "3", "100", "90", "200", "95", "95", "Lo/h = 0.5 exacto: piso α = 1.0"),
    ("57", "C", "fastened", "EOF", "95", "2", "345", "3", "50", "90", "105", "47.5", "47.5", "Lo/h = 0.5 exacto con α > 1"),
    ("58", "C", "fastened", "EOF", "95", "2", "345", "3", "50", "90", "105", "47.4", "47.4", "Lo/h < 0.5: α = 1"),
    ("59", "C", "fastened", "EOF", "95", "2", "345", "3", "50", "90", "105", "142.5", "142.5", "Lo/h = 1.5 exacto"),
    (
        "60",
        "C",
        "fastened",
        "EOF",
        "95",
        "2",
        "345",
        "3",
        "50",
        "90",
        "105",
        "142.6",
        "142.6",
        "Lo/h > 1.5: α = 1 (por p. 61 ya sería interior)",
    ),
    ("61", "Z", "unfastened", "EOF", "190", "2", "345", "3", "100", "90", "200", "190", "190", "Z con voladizo Lo/h = 1"),
    ("62", "Z", "fastened", "EOF", "100", "2", "345", "3", "200", "90", "110", "150", "150", "N/t = 100: tope Pnc = Pn(IOF) activo"),
    ("63", "C", "fastened", "EOF", "231", "1.5", "345", "2.5", "75", "90", "239", "346.5", "346.5", "h/t = 154 exacto: piso α = 1.0"),
    ("64", "Z", "unfastened", "EOF", "231.3", "1.5", "345", "2.5", "75", "90", "239.3", "300", "300", "h/t > 154: α = 1"),
]

# (id, Fy, Cw, ωn,max, nota)
G8_1_CASES = [
    ("01", "345", "2400000000", "6000", "valores exactos: By = 1.38e8 N·mm² = 138 N·m²"),
    ("02", "230", "2400000000", "6000", "igual que G8.1-01 con Fy bajo: By es proporcional a Fy"),
    ("03", "345", "2400000000", "7500", "igual que G8.1-01 con ωn,max mayor: By baja en la misma proporción"),
    ("04", "550", "91234567.8", "1873.25", "valores no exactos, sección pequeña de acero de alta resistencia"),
    ("05", "380", "18765432100", "13579.8", "valores no exactos, sección peraltada"),
    ("06", "300", "1000000000", "7000", "cociente periódico: Cw/ωn,max = 10⁶/7"),
]


def build():
    cases = []
    for number, h, t, fy, vcr, note in G2_1_CASES:
        inputs = {"h_mm": D(h), "t_mm": D(t), "Fy_MPa": D(fy), "Vcr_N": D(vcr)}
        equations = ["G2.1-1", "G2.1-2", "G2.1-3"]
        cases.append(case(f"G2.1-{number}", "G2.1", equations, [25, 56, 57], inputs, g2_1(*inputs.values()), note))
    for number, h, t, note in G2_3_CASES:
        inputs = {"h_mm": D(h), "t_mm": D(t)}
        equations = ["G2.3-1", "G2.3-2", "G2.3-3"]
        cases.append(case(f"G2.3-{number}", "G2.3", equations, ["xxxii", "2-3", 57], inputs, g2_3(*inputs.values()), note))
    for number, h, t, fy, note in G2_CASES:
        inputs = {"h_mm": D(h), "t_mm": D(t), "Fy_MPa": D(fy)}
        buckling = g2_3(D(h), D(t))
        expected = {**buckling, **g2_1(D(h), D(t), D(fy), buckling["Vcr_N"])}
        equations = [*(f"G2.1-{n}" for n in (1, 2, 3)), *(f"G2.3-{n}" for n in (1, 2, 3))]
        cases.append(case(f"G2-{number}", "G2", equations, ["xxxii", "2-3", 25, 56, 57], inputs, expected, note))
    for number, h, clear, edge, note in CLASS_CASES:
        inputs = {"h_mm": D(h), "clear_opposite_mm": D(clear), "edge_to_end_mm": D(edge)}
        cases.append(case(f"G5-class-{number}", "G5 (load case)", [], [61], inputs, classify(*inputs.values()), note))

    def add_g5(number, shape, support, load_case, h, t, fy, r, n, theta, d, edge, overhang, note):
        inputs = {
            "shape": shape,
            "support": support,
            "load_case": load_case,
            "h_mm": D(h),
            "t_mm": D(t),
            "Fy_MPa": D(fy),
            "R_mm": D(r),
            "N_mm": D(n),
            "theta_deg": D(theta),
            "d_mm": D(d),
            "edge_to_end_mm": D(edge),
            "overhang_Lo_mm": None if overhang is None else D(overhang),
        }
        equations = ["G5-1", TABLE_NAME[shape]] + ([] if overhang is None else ["G5-2", "G5-3"])
        pages = [60, 61, TABLE_PAGE[shape]]
        cases.append(case(f"G5-{number}", "G5", equations, pages, inputs, g5(*inputs.values()), note))

    number = 0
    for shape, table in TABLES.items():
        for (support, load_case), row in table.items():
            edge = "0" if load_case[0] == "E" else "600"
            for excess, text in (("0", "exacto: válido"), ("0.02", "superado")):
                number += 1
                r = D(row[5]) * 2 + D(excess)
                note = f"{shape}, {support}, {load_case}: R/t = {row[5]} {text}"
                depth = 190 + 2 * (r + 2)
                add_g5(f"{number:02}", shape, support, load_case, "190", "2", "345", r, "100", "90", depth, edge, None, note)
    for row in G5_EXTRA:
        add_g5(*row)
    for number, fy, cw, wn_max, note in G8_1_CASES:
        inputs = {"Fy_MPa": D(fy), "Cw_mm6": D(cw), "wn_max_mm2": D(wn_max)}
        cases.append(case(f"G8.1-{number}", "G8.1", ["G8.1-1", "G8.1-2"], [67, 68], inputs, g8_1(*inputs.values()), note))
    return cases


if __name__ == "__main__":
    sections = "Secciones G2.1 y G2.3 (pp. 56-57), límite h/t de B4.1 (p. 25), G5 con Tablas G5-2 y G5-3 (pp. 60-63)"
    sections += " y G8.1, primera fluencia (pp. 67-68)"
    write_reference("chapter_g", sections, build())
