"""Oráculo del Apéndice 1 de AISI S100-24: anchos efectivos para resistencia (1.1, 1.1.2, 1.2.1, 1.2.2 y 1.3) y
secciones completas C y Z con labio (Ae de E3.1; Sec y Set de F3.1 sobre el eje x, perpendicular al alma). LRFD.

Elementos sin agujeros; sin servicio ni rigidizadores intermedios (1.4). Compresión positiva, tracción negativa.
Las páginas del Apéndice 1 son «1-n» (índice del PDF = 186 + n).

Convenciones de sección completa (las que la norma no fija se marcan con *):
- H y B son dimensiones exteriores; B y D se miden hasta la intersección de las caras exteriores de ala y labio
  (Figuras 1.1.2-2 y 1.3-1). θ es el ángulo que gira la esquina ala-labio (Figura 1.3-1). R es el radio interior,
  igual en todas las esquinas, y t el espesor de diseño.
- Anchos planos: h = H - 2(R + t); w = B - (R + t)(1 + tan(θ/2)); d = D - (R + t) tan(θ/2).
- Las esquinas son totalmente efectivas* y su área es la de la corona circular, α t (R + t/2).
- Modelo «solid»*: rectángulos y coronas exactos, con los términos en t³. Modelo «midline»*: todo en la línea media,
  sin términos en t³. Ambos tienen la misma área; el resultado principal es «solid» y también se da «midline».
- Flexión: la fibra extrema comprimida es la cara exterior del ala y tiene la tensión Fn; el ala usa f = Fn* (no la
  tensión a medio espesor); f1 y f2 del alma y del labio se toman en los extremos de su parte plana, en la línea media.
- El ancho efectivo del labio se toma junto al ala; en el alma, b1 junto al ala comprimida y b2 junto al eje neutro.
- Si b1 + b2 alcanza la parte plana comprimida del alma, el alma es totalmente efectiva.
- Sec y Set usan la misma sección efectiva, la calculada con Fn en la fibra comprimida (último párrafo de F3.1, p. 51).
"""

from decimal import Decimal as D

from _common import case, pi, sin_cos, write_reference

E = D(203000)  # MPa, p. 2-3: "29,500 ksi (203,000 MPa, or 2,070,000 kg/cm²)"
MU = D("0.30")  # Símbolos, p. xxxii: "Poisson's ratio of steel = 0.30"
PI = pi()
PHI_C = D("0.85")  # E3, p. 44
PHI_B = D("0.90")  # F3, p. 51
LAMBDA_LIMIT = D("0.673")  # Ec. 1.1-2, p. 1-1; también en 1.2.2, pp. 1-10 y 1-11
K_STIFFENED = D(4)  # 1.1, p. 1-1: "4 for stiffened elements supported by a web on each longitudinal edge"
K_UNSTIFFENED = D("0.43")  # 1.2.1, p. 1-9
UNSTIFFENED_LIMIT = D(60)  # 1.2.2, p. 1-9: "w = Flat width of unstiffened element, where w/t ≤ 60"
TOLERANCE = D("1e-42")  # mm, convergencia del eje neutro y comparación de anchos


# --- 1.1 y 1.2.1 Elementos con compresión uniforme -------------------------------------------------------------------


def plate_stress(k, t, w):
    """Ec. 1.1-4, p. 1-1: Fcrl = k π² E/(12 (1 - μ²)) (t/w)²."""
    return k * PI**2 * E / (12 * (1 - MU**2)) * (t / w) ** 2


def winter(lam):
    """Ec. 1.1-2, p. 1-1: ρ = 1 si λ ≤ 0.673; ρ = (1 - 0.22/λ)/λ si λ > 0.673. Sin tope ρ ≤ 1, que 1.1(a) no escribe."""
    return D(1) if lam <= LAMBDA_LIMIT else (1 - D("0.22") / lam) / lam


def uniform(w, t, f, k):
    """Sección 1.1(a), Ecs. 1.1-1 a 1.1-4, p. 1-1: λ = sqrt(f/Fcrl) (-3); b = ρ w (-1). 1.2.1(a), p. 1-9: k = 0.43."""
    fcrl = plate_stress(k, t, w)
    lam = (f / fcrl).sqrt()
    rho = winter(lam)
    return {"k": k, "Fcrl_MPa": fcrl, "lambda": lam, "rho": rho, "b_mm": rho * w}


def rho_only(equation, f, fcrl, psi):
    """ρ aislada con λ = sqrt(f/Fcrl): Ecs. 1.1-2 (p. 1-1), 1.2.2-4 (p. 1-10) y 1.2.2-6 (p. 1-11)."""
    lam = (f / fcrl).sqrt()
    rho = {"1.1-2": lambda: winter(lam), "1.2.2-4": lambda: rho_4(lam, psi), "1.2.2-6": lambda: rho_6(lam, psi)}[equation]()
    return {"lambda": lam, "rho": rho}


# --- 1.1.2 Almas y otros elementos rigidizados con gradiente ---------------------------------------------------------


def web_gradient(w, t, f1, f2, ho, bo):
    """Sección 1.1.2(a), Ecs. 1.1.2-1 a -10, p. 1-4; ψ = |f2/f1|, be de 1.1(a) con f = f1.

    (1) f2 en tracción: k = 4 + 2(1 + ψ)³ + 2(1 + ψ) (-2). ho/bo ≤ 4: b1 = be/(3 + ψ) (-3); b2 = be/2 si ψ > 0.236 (-4) y
    be - b1 si ψ ≤ 0.236 (-5); b1 + b2 no supera la parte comprimida. ho/bo > 4: b1 = be/(3 + ψ) (-6), b2 = be/(1 + ψ) - b1 (-7).
    (2) f1 y f2 en compresión: k = 4 + 2(1 - ψ)³ + 2(1 - ψ) (-8); b1 = be/(3 - ψ) (-9); b2 = be - b1 (-10).
    La parte comprimida de la zona plana mide w/(1 + ψ); si b1 + b2 la alcanza no hay parte inefectiva.
    """
    psi = abs(f2 / f1)
    if f2 < 0:
        k = 4 + 2 * (1 + psi) ** 3 + 2 * (1 + psi)
        effective = uniform(w, t, f1, k)
        be = effective["b_mm"]
        b1 = be / (3 + psi)
        if ho / bo > 4:
            equations, b2 = ["1.1.2-2", "1.1.2-6", "1.1.2-7"], be / (1 + psi) - b1
        elif psi > D("0.236"):
            equations, b2 = ["1.1.2-2", "1.1.2-3", "1.1.2-4"], be / 2
        else:
            equations, b2 = ["1.1.2-2", "1.1.2-3", "1.1.2-5"], be - b1
        compressed = w / (1 + psi)
    else:
        k = 4 + 2 * (1 - psi) ** 3 + 2 * (1 - psi)
        effective = uniform(w, t, f1, k)
        be = effective["b_mm"]
        b1 = be / (3 - psi)
        equations, b2, compressed = ["1.1.2-8", "1.1.2-9", "1.1.2-10"], be - b1, w
    values = {name: effective[name] for name in ("k", "Fcrl_MPa", "lambda", "rho")}
    ineffective = compressed - b1 - b2
    if ineffective < TOLERANCE:  # la igualdad exacta (ho/bo > 4 con ρ = 1) no debe depender del último dígito
        ineffective = D(0)
    return ["1.1.2-1", *equations], {
        "psi": psi,
        **values,
        "be_mm": be,
        "b1_mm": b1,
        "b2_mm": b2,
        "compressed_flat_mm": compressed,
        "fully_effective": ineffective == 0,
        "ineffective_mm": ineffective,
    }


# --- 1.2.2 Elementos no rigidizados y labios con gradiente -----------------------------------------------------------


def rho_4(lam, psi):
    """Ec. 1.2.2-4, p. 1-10: ρ = 1 si λ ≤ 0.673(1 + ψ); si no, ρ = (1 + ψ)(1 - 0.22(1 + ψ)/λ)/λ."""
    return D(1) if lam <= LAMBDA_LIMIT * (1 + psi) else (1 + psi) * (1 - D("0.22") * (1 + psi) / lam) / lam


def rho_6(lam, psi):
    """Ec. 1.2.2-6, p. 1-11: ρ = 1 si λ ≤ 0.673; si no, ρ = (1 - ψ)(1 - 0.22/λ)/λ + ψ, para ψ < 1; ρ = 1 si ψ ≥ 1."""
    return D(1) if psi >= 1 or lam <= LAMBDA_LIMIT else (1 - psi) * (1 - D("0.22") / lam) / lam + psi


def lip_gradient(w, t, f, f1, f2, f1_at):
    """Sección 1.2.2(a), pp. 1-9 a 1-11; ψ = |f2/f1| (1.2.2-1), f: máxima compresión en el elemento efectivo; b = ρ w.

    f1_at = borde donde actúa f1, «supported» o «unsupported».
    Ambas en compresión, ρ de 1.1(a): k = 0.578/(ψ + 0.34) (-2) si f1 está en el borde apoyado; k = 0.57 - 0.21ψ + 0.07ψ² (-3)
    si está en el libre. f2 en tracción: borde libre comprimido, k = 0.57 + 0.21ψ + 0.07ψ² (-5) y ρ de -4;
    borde apoyado comprimido, k = 1.70 + 5ψ + 17.1ψ² (-7) y ρ de -6 si ψ < 1; ρ = 1 si ψ ≥ 1.
    """
    if w / t > UNSTIFFENED_LIMIT:
        reason = "w/t > 60: 1.2.2 define w con w/t ≤ 60 (p. 1-9)"
        return ["1.2.2-1"], {"out_of_scope": True, "reason": reason, "w_over_t": w / t, "w_over_t_limit": UNSTIFFENED_LIMIT}
    psi = abs(f2 / f1)
    if f2 >= 0:
        if f1_at == "supported":
            equations, k = ["1.2.2-2"], D("0.578") / (psi + D("0.34"))
        else:
            equations, k = ["1.2.2-3"], D("0.57") - D("0.21") * psi + D("0.07") * psi**2
        rule = lambda lam: winter(lam)  # noqa: E731
    elif f1_at == "unsupported":
        equations, k = ["1.2.2-4", "1.2.2-5"], D("0.57") + D("0.21") * psi + D("0.07") * psi**2
        rule = lambda lam: rho_4(lam, psi)  # noqa: E731
    elif psi < 1:
        equations, k = ["1.2.2-6", "1.2.2-7"], D("1.70") + 5 * psi + D("17.1") * psi**2
        rule = lambda lam: rho_6(lam, psi)  # noqa: E731
    else:
        return ["1.2.2-1"], {"psi": psi, "rho": D(1), "b_mm": w}
    fcrl = plate_stress(k, t, w)
    lam = (f / fcrl).sqrt()
    rho = rule(lam)
    return ["1.2.2-1", *equations], {"psi": psi, "k": k, "Fcrl_MPa": fcrl, "lambda": lam, "rho": rho, "b_mm": rho * w}


# --- 1.3 Ala con labio simple ----------------------------------------------------------------------------------------


def edge_stiffened(w, t, d, d_total, theta, f, ds_prime):
    """Sección 1.3(a), Ecs. 1.3-1 a 1.3-11 y Tabla 1.3-1, pp. 1-12 y 1-13; θ en grados.

    S = 1.28 sqrt(E/f) (-7). w/t ≤ 0.328 S: Ia = 0, b = w (-1), b1 = b2 = w/2 (-2), ds = d's (-3).
    Si no: Ia = 399 t⁴ ((w/t)/S - 0.328)³ ≤ t⁴ (115 (w/t)/S + 5) (-8); Is = d³ t sin²θ/12 (-10); RI = Is/Ia ≤ 1 (-9);
    n = 0.582 - (w/t)/(4S) ≥ 1/3 (-11); k = 3.57 RI^n + 0.43 ≤ 4 (D/w ≤ 0.25) o (4.82 - 5D/w) RI^n + 0.43 ≤ 4
    (0.25 < D/w ≤ 0.8), 40° ≤ θ ≤ 140°; b de 1.1(a); b1 = (b/2) RI (-4); b2 = b - b1 (-5); ds = d's RI (-6).
    """
    s = D("1.28") * (E / f).sqrt()
    u = w / t / s
    i_s = d**3 * t * sin_cos(theta)[0] ** 2 / 12
    common = {"S": s, "w_over_t": w / t, "0.328S": D("0.328") * s, "Is_mm4": i_s}
    if w / t <= D("0.328") * s:
        return ["1.3-1", "1.3-2", "1.3-3", "1.3-7"], {
            **common,
            "Ia_mm4": D(0),
            "b_mm": w,
            "b1_mm": w / 2,
            "b2_mm": w / 2,
            "ds_mm": ds_prime,
        }
    equations = [*(f"1.3-{n}" for n in range(4, 12)), "Table 1.3-1", "1.1-1", "1.1-2", "1.1-3", "1.1-4"]
    slope = d_total / w
    if slope > D("0.8") or not 40 <= theta <= 140:
        name, value = ("D/w > 0.8", slope) if slope > D("0.8") else ("theta fuera de 40°-140°", theta)
        return equations, {"out_of_scope": True, "reason": f"{name}: fuera de la Tabla 1.3-1 (p. 1-13)", "value": value, **common}
    cubic, linear = 399 * t**4 * (u - D("0.328")) ** 3, t**4 * (115 * u + 5)
    ia = min(cubic, linear)
    ri = min(i_s / ia, D(1))
    n = max(D("0.582") - u / 4, D(1) / 3)
    coefficient = D("3.57") if slope <= D("0.25") else D("4.82") - 5 * slope
    k = min(coefficient * ri**n + D("0.43"), D(4))
    plate = uniform(w, t, f, k)
    b1 = plate["b_mm"] / 2 * ri
    return equations, {
        **common,
        "Ia_cubic_mm4": cubic,
        "Ia_linear_mm4": linear,
        "Ia_mm4": ia,
        "RI": ri,
        "n": n,
        "D_over_w": slope,
        **plate,
        "b1_mm": b1,
        "b2_mm": plate["b_mm"] - b1,
        "ds_mm": ds_prime * ri,
    }


# --- Sección completa ------------------------------------------------------------------------------------------------


def flats(h_total, b_total, d_total, t, r, theta):
    """Anchos planos y trigonometría de la esquina ala-labio; tan(θ/2) = sen θ/(1 + cos θ)."""
    sin, cos = sin_cos(theta)
    ro, tangent = r + t, sin / (1 + cos)
    return (
        {
            "h_mm": h_total - 2 * ro,
            "w_mm": b_total - ro * (1 + tangent),
            "d_mm": d_total - ro * tangent,
        },
        sin,
        cos,
    )


def rectangle(length, thickness, y, sin, cos, solid):
    """(A, ȳ, I propio respecto al eje x) de una franja inclinada: sen = componente vertical de su dirección."""
    own = thickness * length**3 * sin**2 / 12
    if solid:
        own += length * thickness**3 * cos**2 / 12
    return length * thickness, y, own


def corner(degrees, t, r, solid):
    """(A, ȳ, I propio) de una esquina tangente al ala superior que gira «degrees»; ȳ desde la cara exterior."""
    sin, cos = sin_cos(degrees)
    alpha, ro = degrees * PI / 180, r + t
    shape = alpha / 2 + sin * cos / 2  # integral de cos² entre 0 y alpha
    if solid:
        area = alpha * (ro**2 - r**2) / 2
        first, second = sin * (ro**3 - r**3) / 3, shape * (ro**4 - r**4) / 4
    else:
        rc = r + t / 2
        area, first, second = alpha * rc * t, sin * rc**2 * t, shape * rc**3 * t
    return area, ro - first / area, second - first**2 / area


def assemble(parts):
    """(A, ȳ, I centroidal) de una lista de (A, ȳ, I propio)."""
    area = sum(a for a, _, _ in parts)
    centroid = sum(a * y for a, y, _ in parts) / area
    return area, centroid, sum(own + a * (y - centroid) ** 2 for a, y, own in parts)


class Section:
    """Geometría de una C o Z con labios iguales; y se mide hacia abajo desde la cara exterior del ala comprimida."""

    def __init__(self, h_total, b_total, d_total, t, r, theta, solid=True):
        self.flat, self.sin, self.cos = flats(h_total, b_total, d_total, t, r, theta)
        self.H, self.B, self.D, self.t, self.r, self.theta, self.solid = h_total, b_total, d_total, t, r, theta, solid
        self.lip_start = r + t - (r + t / 2) * self.cos  # y del extremo plano del labio, en la línea media
        self.tension = [self.mirror(part) for part in self.flange_side(self.flat["w_mm"], self.flat["d_mm"])]

    def mirror(self, part):
        return part[0], self.H - part[1], part[2]

    def flange_side(self, flange_width, lip_width):
        """Ala (posición horizontal irrelevante para el eje x), labio y las dos esquinas de un lado."""
        lip_y = self.lip_start + lip_width * self.sin / 2
        return [
            rectangle(flange_width, self.t, self.t / 2, D(0), D(1), self.solid),
            rectangle(lip_width, self.t, lip_y, self.sin, self.cos, self.solid),
            corner(D(90), self.t, self.r, self.solid),
            corner(self.theta, self.t, self.r, self.solid),
        ]

    def web(self, top, bottom):
        return rectangle(bottom - top, self.t, (top + bottom) / 2, D(1), D(0), self.solid)

    def properties(self, flange_width, lip_width, web_parts):
        parts = self.flange_side(flange_width, lip_width) + [self.web(*part) for part in web_parts if part[1] > part[0]]
        return assemble(parts + self.tension)

    def gross(self):
        start = self.r + self.t
        return self.properties(self.flat["w_mm"], self.flat["d_mm"], [(start, self.H - start)])


def section_compression(section, fn):
    """Sección E3.1 (pp. 44-45) y Apéndice 1: todos los elementos con f = Fn; alma 1.1 (k = 4), ala 1.3, labio 1.2.1."""
    flat, t = section.flat, section.t
    ag = section.gross()[0]
    web = uniform(flat["h_mm"], t, fn, K_STIFFENED)
    lip = uniform(flat["d_mm"], t, fn, K_UNSTIFFENED)
    _, flange = edge_stiffened(flat["w_mm"], t, flat["d_mm"], section.D, section.theta, fn, lip["b_mm"])
    lost = flat["h_mm"] - web["b_mm"] + 2 * (flat["w_mm"] - flange["b_mm"] + flat["d_mm"] - flange["ds_mm"])
    ae = ag - t * lost
    pnl = min(ae * fn, ag * fn)
    return {
        "flat_widths": flat,
        "Ag_mm2": ag,
        "web": web,
        "lip": lip,
        "flange": flange,
        "Ae_mm2": ae,
        "Pnl_N": pnl,
        "phi_c": PHI_C,
        "phi_Pnl_N": PHI_C * pnl,
    }


def section_flexure(section, fn, fy):
    """Secciones F3.1 (p. 51), 1.1.2, 1.2.2 y 1.3: iteración de punto fijo del eje neutro yc hasta |Δyc| < 1e-42 mm."""
    flat, t, start = section.flat, section.t, section.r + section.t
    ag, y_gross, ix = section.gross()
    lip_end = section.lip_start + flat["d_mm"] * section.sin
    yc = y_gross
    for _ in range(2000):
        stress = lambda y: fn * (yc - y) / yc  # noqa: B023, E731
        lip_f1, lip_f2 = stress(section.lip_start), stress(lip_end)
        web_f1, web_f2 = stress(start), stress(section.H - start)
        _, lip = lip_gradient(flat["d_mm"], t, lip_f1, lip_f1, lip_f2, "supported")
        _, flange = edge_stiffened(flat["w_mm"], t, flat["d_mm"], section.D, section.theta, fn, lip["b_mm"])
        _, web = web_gradient(flat["h_mm"], t, web_f1, web_f2, section.H, section.B)
        top = start + web["b1_mm"]
        web_parts = [(start, top), (top + web["ineffective_mm"], section.H - start)]
        area, centroid, inertia = section.properties(flange["b_mm"], flange["ds_mm"], web_parts)
        change, yc = abs(centroid - yc), centroid
        if change < TOLERANCE:
            break
    else:
        raise ArithmeticError("el eje neutro no converge")
    sec, set_ = inertia / yc, inertia / (section.H - yc)
    mnl = min(sec * fn, set_ * fy)
    return {
        "flat_widths": flat,
        "Ag_mm2": ag,
        "Ix_gross_mm4": ix,
        "Sf_gross_mm3": ix / (section.H / 2),
        "lip": {"f1_MPa": lip_f1, "f2_MPa": lip_f2, **lip},
        "flange": flange,
        "web": {"f1_MPa": web_f1, "f2_MPa": web_f2, **web},
        "Ae_flexure_mm2": area,
        "yc_mm": yc,
        "Ie_mm4": inertia,
        "Sec_mm3": sec,
        "Set_mm3": set_,
        "Mnl_Nmm": mnl,
        "phi_b": PHI_B,
        "phi_Mnl_Nmm": PHI_B * mnl,
    }


# --- Casos -----------------------------------------------------------------------------------------------------------

# λ exacto: Fcrl = 100 MPa y f = 100 λ². ψ = 0.25 en 1.2.2-4: límite 0.673·1.25 = 0.84125.
RHO_CASES = [
    ("01", "1.1-2", "45.28", None, "justo por debajo de lambda = 0.673"),
    ("02", "1.1-2", "45.2929", None, "lambda = 0.673 exacto: rho = 1 por el signo <="),
    ("03", "1.1-2", "45.3", None, "justo por encima de 0.673: la Ec. 1.1-2 da rho = 1.0001 > 1; 1.1(a) no escribe tope"),
    ("04", "1.1-2", "49", None, "lambda = 0.7: rho < 1"),
    ("05", "1.1-2", "400", None, "lambda = 2: rho = 0.445"),
    ("06", "1.2.2-4", "70.77015625", "0.25", "lambda = 0.673(1 + psi) exacto: rho = 1"),
    ("07", "1.2.2-4", "100", "0.25", "lambda = 1: apenas por encima de su límite, por debajo de 1.1-2"),
    ("08", "1.2.2-6", "45.2929", "0.25", "lambda = 0.673 exacto: rho = 1"),
    ("09", "1.2.2-6", "100", "0.25", "lambda = 1 con psi < 1"),
]

# (id, w, t, f, k, nota)
UNIFORM_CASES = [
    ("1.1-01", "190", "2", "345", "4", "alma de C 200x60x20x2: rho < 1"),
    ("1.1-02", "70", "2", "230", "4", "elemento compacto: rho = 1"),
    ("1.1-03", "242", "1.5", "380", "4", "alma muy esbelta"),
    ("1.2.1-01", "15", "2", "345", "0.43", "labio compacto: rho = 1"),
    ("1.2.1-02", "24", "1.2", "345", "0.43", "labio esbelto: rho < 1"),
]

# (id, w, t, f1, f2, ho, bo, nota)
WEB_CASES = [
    ("01", "190", "2", "310", "-310", "200", "60", "psi = 1, ho/bo < 4: b1 + b2 supera la parte comprimida, totalmente efectiva"),
    ("02", "194", "1", "310", "-300", "200", "60", "ho/bo < 4, psi > 0.236: con parte inefectiva"),
    ("03", "194", "1", "300", "-70.8", "200", "60", "psi = 0.236 exacto: b2 = be - b1"),
    ("04", "194", "1", "300", "-70.9", "200", "60", "psi apenas mayor que 0.236: b2 = be/2"),
    ("05", "194", "1", "300", "-70.7", "200", "60", "psi apenas menor que 0.236: b2 = be - b1"),
    ("06", "234", "1", "310", "-300", "240", "60", "ho/bo = 4 exacto: Ecs. 1.1.2-3 y -4"),
    ("07", "234.1", "1", "310", "-300", "240.1", "60", "ho/bo apenas mayor que 4: Ecs. 1.1.2-6 y -7"),
    ("08", "238", "3", "220", "-215", "250", "60", "ho/bo > 4 con rho = 1: b1 + b2 = parte comprimida exacta"),
    ("09", "190", "1.5", "300", "150", "196", "60", "f1 y f2 en compresión, psi = 0.5"),
    ("10", "190", "1.5", "300", "300", "196", "60", "compresión uniforme: k = 4 y b1 = b2 = be/2, igual que 1.1"),
    ("11", "190", "1.5", "300", "150", "300", "60", "f1 y f2 en compresión con ho/bo > 4: ho/bo no interviene, igual que 1.1.2-09"),
]

# (id, w, t, f, f1, f2, borde de f1, nota)
LIP_CASES = [
    ("01", "15", "2", "320", "320", "270", "supported", "labio de C en flexión sobre x: k = 0.578/(psi + 0.34), rho = 1"),
    ("02", "24", "1.2", "320", "320", "240", "supported", "labio esbelto en flexión sobre x: rho < 1"),
    ("03", "24", "1.2", "300", "320", "240", "unsupported", "la tensión crece hacia el borde libre (1.2.2-3); f < f1"),
    ("04", "80", "2", "150", "160", "-80", "unsupported", "borde libre comprimido y apoyado traccionado (1.2.2-4 y -5)"),
    ("05", "20", "2", "160", "160", "-80", "unsupported", "igual, compacto: lambda < 0.673(1 + psi), rho = 1"),
    ("06", "80", "2", "300", "300", "-60", "supported", "borde apoyado comprimido, psi = 0.2 (1.2.2-6 y -7)"),
    ("07", "50", "2", "300", "300", "-150", "supported", "borde apoyado comprimido, psi = 0.5, compacto: rho = 1"),
    ("08", "110", "2", "300", "300", "-299.9", "supported", "psi apenas menor que 1: k de 1.2.2-7, rho = 1 porque lambda < 0.673"),
    ("09", "110", "2", "300", "300", "-300", "supported", "psi = 1 exacto: rho = 1"),
    ("10", "120", "2", "300", "300", "-60", "supported", "w/t = 60 exacto: válido"),
    ("11", "120.1", "2", "300", "300", "-60", "supported", "w/t > 60: fuera de 1.2.2"),
]

# f = 324.8 MPa da S = 1.28·25 = 32 exacto y 0.328 S = 10.496.
# (id, w, t, d, D, θ, f, d's, nota)
FLANGE_CASES = [
    ("01", "20", "2", "8", "13", "90", "324.8", "8", "w/t < 0.328 S: no se necesita rigidizador"),
    ("02", "20.992", "2", "8", "13", "90", "324.8", "8", "w/t = 0.328 S exacto: Ia = 0 por el signo <="),
    ("03", "21", "2", "8", "13", "90", "324.8", "8", "w/t apenas mayor que 0.328 S: Ia casi nula, RI = 1"),
    ("04", "20", "2", "13", "18", "90", "324.8", "13", "D/w > 0.8 con w/t < 0.328 S: la Tabla 1.3-1 no interviene, válido"),
    ("05", "50", "2", "15", "20", "90", "345", "15", "ala de C 200x60x20x2: RI = 0.81 y D/w > 0.25"),
    ("06", "63.36", "2", "10", "15", "90", "324.8", "9.5", "(w/t)/S = 0.99: rige la Ec. cúbica de Ia; RI < 1, D/w < 0.25"),
    ("07", "64", "2", "10", "15", "90", "324.8", "9.5", "(w/t)/S = 1: rige el tope lineal de Ia; n = 1/3"),
    ("08", "57.6", "2", "10", "15", "90", "324.8", "9.5", "(w/t)/S = 0.9: n = 0.357 > 1/3"),
    ("09", "72.2672", "1", "14.7", "17.2", "90", "324.8", "14.1", "Is = Ia exacto: RI = 1 y k = 4"),
    ("10", "72.2672", "1", "14.69", "17.19", "90", "324.8", "14.1", "Is apenas menor que Ia: RI < 1 (w/t > 60: excede B4.1-1)"),
    ("11", "60", "2", "10", "15", "90", "324.8", "10", "D/w = 0.25 exacto: 3.57 RI^n + 0.43"),
    ("12", "60", "2", "10.1", "15.1", "90", "324.8", "10.1", "D/w apenas mayor que 0.25: (4.82 - 5D/w) RI^n + 0.43"),
    ("13", "40", "2", "27", "32", "90", "324.8", "20", "D/w = 0.8 exacto: válido"),
    ("14", "40", "2", "27.1", "32.1", "90", "324.8", "20", "D/w > 0.8: fuera de la Tabla 1.3-1"),
    ("15", "54", "1.8", "16", "18.7", "50", "345", "15", "Z con labio a 50°"),
    ("16", "54", "1.8", "16", "18.7", "40", "345", "15", "theta = 40° exacto: válido"),
    ("17", "54", "1.8", "16", "18.7", "39.9", "345", "15", "theta < 40°: fuera de la Tabla 1.3-1"),
    ("18", "54", "1.8", "10", "26", "140", "345", "10", "theta = 140° exacto: válido"),
    ("19", "54", "1.8", "10", "26", "140.1", "345", "10", "theta > 140°: fuera de la Tabla 1.3-1"),
]

# (H, B, D, t, R, θ)
SECTIONS = {
    "C200": ("200", "60", "20", "2", "3", "90"),
    "C250": ("250", "60", "15", "1.5", "2.5", "90"),
    "C100": ("100", "50", "15", "3", "4.5", "90"),
    "Z200": ("200", "65", "20", "1.8", "4", "50"),
    "Z300": ("300", "70", "22", "1.6", "3.5", "60"),
}
SHAPES = {name: name[0] for name in SECTIONS}
# (id, sección, Fn, nota)
COMPRESSION_CASES = [
    ("01", "C200", "241.7", "Fn < Fy; solo el alma es parcialmente efectiva"),
    ("02", "C250", "345", "alma muy esbelta y labio corto: RI < 1 y D/w > 0.25"),
    ("03", "C100", "230", "totalmente efectiva: Ae = Ag"),
    ("04", "Z200", "300", "Z a 50°"),
    ("05", "Z300", "250", "Z a 60°, alma muy esbelta"),
]
# (id, sección, Fn, Fy, nota)
FLEXURE_CASES = [
    ("06", "C200", "345", "345", "Fn = Fy, ho/bo = 3.33; RI < 1 reduce el labio; ala y alma totalmente efectivas"),
    ("07", "C200", "250", "345", "Fn < Fy por pandeo lateral-torsional"),
    ("08", "C250", "345", "345", "ho/bo = 4.17 > 4: alma con parte inefectiva"),
    ("09", "C100", "230", "230", "totalmente efectiva: Sec = Set = módulo bruto e igualdad en el tope"),
    ("10", "Z200", "380", "380", "Z a 50°, ho/bo = 3.08"),
    ("11", "Z300", "345", "345", "Z a 60°, ho/bo = 4.29 > 4"),
    ("12", "Z300", "210", "345", "igual que la anterior con Fn < Fy"),
]
GEOMETRY_PAGES = ["1-2", "1-5", "1-12", "1-13"]


def optional(value):
    return None if value is None else D(value)


def build():
    cases = []
    for number, equation, f, psi, note in RHO_CASES:
        inputs = {"equation": equation, "f_MPa": D(f), "Fcrl_MPa": D(100), "psi": optional(psi)}
        page = {"1.1-2": "1-1", "1.2.2-4": "1-10", "1.2.2-6": "1-11"}[equation]
        expected = rho_only(*inputs.values())
        cases.append(case(f"rho-{number}", "Appendix 1 (rho)", ["1.1-3", equation], ["1-1", page], inputs, expected, note))
    for case_id, w, t, f, k, note in UNIFORM_CASES:
        inputs = {"w_mm": D(w), "t_mm": D(t), "f_MPa": D(f), "k": D(k)}
        provision, pages = case_id.rsplit("-", 1)[0], ["xxxii", "2-3", "1-1"]
        pages = pages if provision == "1.1" else [*pages, "1-9"]
        equations = [f"1.1-{n}" for n in range(1, 5)]
        cases.append(case(case_id, provision, equations, pages, inputs, uniform(*inputs.values()), note))
    for number, *data, note in WEB_CASES:
        inputs = dict(zip(("w_mm", "t_mm", "f1_MPa", "f2_MPa", "ho_mm", "bo_mm"), map(D, data), strict=True))
        equations, expected = web_gradient(*inputs.values())
        equations = [*(f"1.1-{n}" for n in range(1, 5)), *equations]
        cases.append(case(f"1.1.2-{number}", "1.1.2", equations, ["xxxii", "2-3", "1-1", "1-4"], inputs, expected, note))
    for number, *data, edge, note in LIP_CASES:
        inputs = dict(zip(("w_mm", "t_mm", "f_MPa", "f1_MPa", "f2_MPa"), map(D, data), strict=True)) | {"f1_at": edge}
        equations, expected = lip_gradient(*inputs.values())
        pages = ["xxxii", "2-3", "1-1", "1-9", "1-10", "1-11"]
        cases.append(case(f"1.2.2-{number}", "1.2.2", equations, pages, inputs, expected, note))
    for number, *data, note in FLANGE_CASES:
        keys = ("w_mm", "t_mm", "d_mm", "D_mm", "theta_deg", "f_MPa", "ds_prime_mm")
        inputs = dict(zip(keys, map(D, data), strict=True))
        equations, expected = edge_stiffened(*inputs.values())
        cases.append(case(f"1.3-{number}", "1.3", equations, ["xxxii", "2-3", "1-1", "1-12", "1-13"], inputs, expected, note))

    def geometry(name):
        dimensions = tuple(map(D, SECTIONS[name]))
        keys = ("H_mm", "B_mm", "D_mm", "t_mm", "R_mm", "theta_deg")
        return dimensions, {"shape": SHAPES[name], **dict(zip(keys, dimensions, strict=True))}

    for number, name, fn, note in COMPRESSION_CASES:
        dimensions, inputs = geometry(name)
        expected = section_compression(Section(*dimensions), D(fn))
        equations = ["E3.1-1", *(f"1.1-{n}" for n in range(1, 5)), *(f"1.3-{n}" for n in range(1, 12)), "Table 1.3-1"]
        pages = ["xxxii", "2-3", 44, 45, "1-1", "1-9", *GEOMETRY_PAGES]
        inputs["Fn_MPa"] = D(fn)
        cases.append(case(f"section-{number}", "E3.1 (section)", equations, pages, inputs, expected, note))
    for number, name, fn, fy, note in FLEXURE_CASES:
        dimensions, inputs = geometry(name)
        expected = section_flexure(Section(*dimensions), D(fn), D(fy))
        midline = section_flexure(Section(*dimensions, solid=False), D(fn), D(fy))
        names = ("Ix_gross_mm4", "Sf_gross_mm3", "yc_mm", "Ie_mm4", "Sec_mm3", "Set_mm3", "Mnl_Nmm")
        expected["midline_model"] = {key: midline[key] for key in names}
        equations = ["F3.1-1", *(f"1.1-{n}" for n in range(1, 5)), *(f"1.1.2-{n}" for n in range(1, 8)), "1.2.2-1", "1.2.2-2"]
        equations += [*(f"1.3-{n}" for n in range(1, 12)), "Table 1.3-1"]
        pages = ["xxxii", "2-3", 51, "1-1", "1-4", "1-9", "1-10", *GEOMETRY_PAGES]
        inputs |= {"Fn_MPa": D(fn), "Fy_MPa": D(fy)}
        cases.append(case(f"section-{number}", "F3.1 (section)", equations, pages, inputs, expected, note))
    return cases


if __name__ == "__main__":
    sections = "Apéndice 1: 1.1 (p. 1-1), 1.1.2 (pp. 1-4 y 1-5), 1.2.1 y 1.2.2 (pp. 1-9 a 1-11) y 1.3 (pp. 1-12 y 1-13)"
    sections += ", con E3.1 (pp. 44-45) y F3.1 (p. 51)"
    write_reference("appendix_1", sections, build())
