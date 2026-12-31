"""Oráculo de propiedades de sección completa: miembros C y Z con labio simple, sin agujeros (hito M1).

Lo que fija AISI S100-24: B5 (p. 28), «Properties of cross-sections [...] shall be determined in accordance with
conventional methods of structural design» y «shall be based on the full cross-section»; ancho plano (p. 5), espesor
(p. 7), variables de la Tabla B4.1-1 (p. 26), Sfc (p. 48), Sf (p. 49), Zf (p. 50), Ecs. 2.3.1-6 (j, p. 2-3) y 2.3.1-7
(ro, p. 2-4) y nota 1 de la Tabla 2.3.3-1 (p. 2-12). Índice del PDF = página + 44; página 2-n = 204 + n.

La norma no da fórmulas de A, I, J, Cw ni Z: las siguientes son definiciones del problema, no texto de la norma.
- H, B y D son dimensiones exteriores, t el espesor, R el radio interior de todas las esquinas. B y D se miden hasta la
  intersección de las caras exteriores de ala y labio; en la Z, B sale de la cara del alma opuesta al ala. θ es el ángulo
  del labio con el plano del ala: 90° en la C; en la Z el labio se aleja del alma.
- x es perpendicular al alma, positivo del alma a las puntas (en la Z, hacia el ala superior); y es paralelo al alma y
  positivo hacia arriba. Los momentos van sobre ejes por el centroide.
- Sólido exacto (rectángulos y sectores de anillo): A, centroide, I, S, r, Zx y Zy, y la variante «solid» de xo, ro y j.
- J = A t²/3.
- Pared delgada: material concentrado en la línea media, con esquinas en arco de radio R + t/2. Da Cw, y con sus propios
  A, centroide e I las propiedades de «midline_model», incluidos xo y j. xo_mm y j_mm son estos valores.
- El centroide de la línea media y el del sólido son el mismo punto en estas secciones: sus momentos estáticos difieren en
  -(t³/12)(T_final - T_inicial), con T la tangente en cada punta, y en la C con labios a 90° ambas tangentes son iguales.
  Por eso xo_solid = xo y ro_solid = ro; j_solid sí difiere de j, por las integrales y por Iy.
- wn_max_mm2 es ωn,max de la Ec. G8.1-2 (p. 68): el mayor |ωn| en toda la línea media con esquinas en arco, la misma de
  Cw. ωn = ωo - (1/A) ∫ωo t ds (Commentary, Ec. C-G8.1-2, p. 104), con ωo = ∫Ro ds y polo en el centro de cortante
  (Commentary, Ec. C-2.3.1.1.4-6, p. 2-34); Cw = ∫ωn² t ds (Ec. C-G8.1-1). El script lo comprueba con ese Cw y, con
  esquinas agudas, con las fórmulas cerradas C-G8.1-5 (C) y C-G8.1-9 (Z), p. 104.
- «sharp_midline_model»: lo mismo con la línea media de esquinas agudas de la Tabla 2.3.3-1. Es otra convención usual.
- Zx y Zy: eje plástico paralelo a x o a y que divide el área en dos partes iguales.
- Ejes principales de la Z: I1 ≥ I2; angle_deg va del eje +x al eje de I1 (positivo de +x hacia +y).

Integración: cuadratura de Gauss-Legendre en Decimal, exacta en los tramos rectos y a través del espesor; en los arcos
el error es menor que 1e-40 (relativo). Los segmentos circulares de Zy y la coordenada sectorial son fórmulas cerradas.
"""

from decimal import Decimal as D
from decimal import getcontext, localcontext

from _common import GUARD_DIGITS, case, pi, sin_cos, write_reference

PI = pi()
ZERO = D("1e-38")  # mm, mm⁴...: residuo admitido en lo que se anula por simetría
ARC_NODES = 32
THICKNESS_NODES = 3  # exacta hasta grado 5; x³ por el factor (1 - κ η) es de grado 4


def angle(y, x):
    """Ángulo (rad) del vector (x, y), con y ≥ 0 o x > 0: mitades sucesivas y serie de arctan."""
    with localcontext() as context:
        context.prec += GUARD_DIGITS
        halvings = 12
        for _ in range(halvings):
            x, y = x + (x * x + y * y).sqrt(), y
        z = y / x
        term, total, k = z, z, 1
        while abs(term) > D(10) ** -context.prec:
            term, k = -term * z * z, k + 2
            total += term / k
        total *= 2**halvings
    return +total


def gauss_legendre(n):
    """Nodos y pesos en [0, 1]: raíces del polinomio de Legendre por Newton."""
    rule = []
    for i in range(1, n + 1):
        z = sin_cos(180 * (D(i) - D("0.25")) / (n + D("0.5")))[1]
        for _ in range(12):
            p0, p1 = D(1), z
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * z * p1 - (k - 1) * p0) / k
            slope = n * (z * p1 - p0) / (z * z - 1)
            z -= p1 / slope
        rule.append(((1 + z) / 2, 1 / ((1 - z * z) * slope**2)))
    return rule


ARC_RULE = gauss_legendre(ARC_NODES)
THICKNESS_RULE = gauss_legendre(THICKNESS_NODES)


# --- Geometría ---------------------------------------------------------------------------------------------------------


def dimensions(h_out, b_out, d_out, t, r, theta):
    """Anchos planos (p. 5 y nota a de la Tabla B4.1-1, p. 26) y línea media aguda (Tabla 2.3.3-1, nota 1, p. 2-12).

    Una esquina que gira θ consume (R + t) tan(θ/2) de cada cara exterior; la línea media aguda se retira (t/2) tan(θ/2).
    """
    sin, cos = sin_cos(theta)
    tangent = sin / (1 + cos)  # tan(θ/2)
    flat = {
        "h_flat_mm": h_out - 2 * (r + t),
        "b_flat_mm": b_out - (r + t) * (1 + tangent),
        "d_flat_mm": d_out - (r + t) * tangent,
    }
    sharp = {
        "h_sharp_mm": h_out - t,
        "b_sharp_mm": b_out - t / 2 * (1 + tangent),
        "d_sharp_mm": d_out - t / 2 * tangent,
    }
    if min(flat.values()) <= 0:
        raise ValueError("la esquina no cabe en el elemento")
    return flat, sharp


def centerline(shape, h, b, d, radius, theta, start):
    """Línea media como sucesión de tramos (punto inicial, rumbo en grados, longitud, giro en grados) desde el labio superior.

    El alma se parte en y = 0. En la C todos los giros son a la izquierda; en la Z los dos últimos, a la derecha.
    """
    side = 1 if shape == "C" else -1
    steps = [(d, 0), (0, theta), (b, 0), (0, D(90)), (h / 2, 0), (h / 2, 0), (0, side * D(90)), (b, 0), (0, side * theta), (d, 0)]
    (x, y), heading, parts = start, 180 - theta, []
    for length, turn in steps:
        if turn:
            length = radius * abs(turn) * PI / 180
        if length == 0:  # esquina aguda
            heading += turn
            continue
        parts.append((x, y, heading, length, turn))
        x, y = position(parts[-1], radius, D(1))[:2]
        heading += turn
    mirror = (start[0], -start[1]) if shape == "C" else (-start[0], -start[1])
    if max(abs(x - mirror[0]), abs(y - mirror[1])) > ZERO:
        raise ValueError("la línea media no cierra con su simétrica")
    return parts


def position(part, radius, u):
    """Punto de la línea media en la fracción u del tramo, normal izquierda e incremento de ω (polo en el origen).

    dω = x dy - y dx: en un tramo recto, p0 × (p - p0); en un arco de centro c, c × (p - p0) + radio² Δφ.
    """
    x0, y0, heading, length, turn = part
    if not turn:
        sin, cos = sin_cos(heading)
        x, y = x0 + length * u * cos, y0 + length * u * sin
        return x, y, -sin, cos, x0 * (y - y0) - y0 * (x - x0)
    side = 1 if turn > 0 else -1
    sin, cos = sin_cos(heading)
    xc, yc = x0 - side * radius * sin, y0 + side * radius * cos
    sin, cos = sin_cos(heading + turn * u)
    x, y = xc + side * radius * sin, yc - side * radius * cos
    return x, y, -sin, cos, xc * (y - y0) - yc * (x - x0) + radius**2 * turn * u * PI / 180


def midline_points(parts, radius, t):
    """Puntos de cuadratura (x, y, dA, ω) con el espesor concentrado en la línea media."""
    points, omega = [], D(0)
    for part in parts:
        for u, weight in ARC_RULE:
            x, y, _, _, increment = position(part, radius, u)
            points.append((x, y, weight * part[3] * t, omega + increment))
        omega += position(part, radius, D(1))[4]
    return points


def solid_points(parts, radius, t):
    """Puntos de cuadratura (x, y, dA) del sólido: p + η n, dA = (1 - κ η) ds dη, con η de -t/2 a t/2."""
    points = []
    for part in parts:
        curvature = 0 if not part[4] else (1 if part[4] > 0 else -1) / radius
        for u, weight in ARC_RULE:
            x, y, nx, ny, _ = position(part, radius, u)
            for v, across in THICKNESS_RULE:
                eta = (v - D("0.5")) * t
                points.append((x + eta * nx, y + eta * ny, weight * part[3] * across * t * (1 - curvature * eta)))
    return points


# --- Propiedades -------------------------------------------------------------------------------------------------------


def area_properties(points):
    """A, centroide (en los ejes del dibujo), Ix, Iy, Ixy y ∫x³dA + ∫xy²dA de la Ec. 2.3.1-6, respecto al centroide."""
    a = sum(p[2] for p in points)
    xc = sum(p[0] * p[2] for p in points) / a
    yc = sum(p[1] * p[2] for p in points) / a
    ix = sum((p[1] - yc) ** 2 * p[2] for p in points)
    iy = sum((p[0] - xc) ** 2 * p[2] for p in points)
    ixy = sum((p[0] - xc) * (p[1] - yc) * p[2] for p in points)
    third = sum((p[0] - xc) * ((p[0] - xc) ** 2 + (p[1] - yc) ** 2) * p[2] for p in points)
    return a, xc, yc, ix, iy, ixy, third


def shear_center(points):
    """Centro de cortante (respecto al centroide) y Cw, con ω de polo en el origen del dibujo.

    Con el polo en S = P + (ax, ay): ω_S = ω_P - ax y + ay x + cte. Las condiciones ∫ω_S x dA = ∫ω_S y dA = 0 dan
    ax = (Wy Iy - Wx Ixy)/(Ix Iy - Ixy²) y ay = (Wy Ixy - Wx Ix)/(Ix Iy - Ixy²), Wx = ∫ω x dA, Wy = ∫ω y dA.
    Cw = ∫ω_S² dA con ∫ω_S dA = 0.
    """
    a, xc, yc, ix, iy, ixy, _ = area_properties(points)
    wx = sum(w * (x - xc) * da for x, y, da, w in points)
    wy = sum(w * (y - yc) * da for x, y, da, w in points)
    det = ix * iy - ixy**2
    ax, ay = (wy * iy - wx * ixy) / det, (wy * ixy - wx * ix) / det
    sectorial = [(w - ax * y + ay * x, da) for x, y, da, w in points]
    mean = sum(w * da for w, da in sectorial) / a
    # El polo (ax, ay) se mide desde el origen del dibujo, que es el polo de ω.
    return ax - xc, ay - yc, sum((w - mean) ** 2 * da for w, da in sectorial)


def warping_extreme(parts, radius, t, thin):
    """ωn,max: mayor |ωn| en la línea media, con polo en el centro de cortante S (Commentary, Ecs. C-G8.1-1 y -2, p. 104).

    La línea media se traslada para que S sea el origen y ω se integra de nuevo, sin la transferencia de polo de
    shear_center. dω/ds = Ro, la distancia de S a la tangente: es constante en los tramos rectos (extremos en sus puntas)
    y en un arco se anula donde la tangente pasa por S. Con v = S - c y ρ = |v|, esos puntos de tangencia son
    c + (radio²/ρ²) v ± (radio √(ρ² - radio²)/ρ²) (-vy, vx).
    """
    a, xc, yc = area_properties(midline_points(parts, radius, t))[:3]
    xs, ys = xc + thin["xo_mm"], yc + thin["yo_mm"]
    parts = [(x - xs, y - ys, *rest) for x, y, *rest in parts]
    points = midline_points(parts, radius, t)
    mean = sum(w * da for _, _, da, w in points) / a
    residual = abs(sum((w - mean) ** 2 * da for _, _, da, w in points) / thin["Cw_mm6"] - 1)
    if residual > D("1e-30"):
        raise ValueError("∫ωn² t ds no da Cw")

    omega, candidates = D(0), [-mean]
    for part in parts:
        x0, y0, heading, _, turn = part
        if turn:
            side = 1 if turn > 0 else -1
            sin, cos = sin_cos(heading)
            ex, ey = side * sin, -side * cos  # del centro al inicio del arco
            vx, vy = radius * ex - x0, radius * ey - y0  # del centro a S, que es el origen
            rho2 = vx**2 + vy**2
            if rho2 > radius**2:
                root = (rho2 - radius**2).sqrt()
                for sign in (1, -1):
                    qx, qy = (radius * vx - sign * root * vy) / rho2, (radius * vy + sign * root * vx) / rho2
                    ahead, along = side * (ex * qy - ey * qx), ex * qx + ey * qy  # seno y coseno del giro desde el inicio
                    if ahead <= 0:
                        continue
                    u = angle(ahead, along) * 180 / PI / abs(turn)
                    if u < 1:
                        candidates.append(omega + position(part, radius, u)[4] - mean)
        omega += position(part, radius, D(1))[4]
        candidates.append(omega - mean)
    return max(map(abs, candidates))


def closed_form_warping(shape, sharp, thin, t, theta):
    """ωn,max con esquinas agudas: Commentary, Ecs. C-G8.1-5 (C) y C-G8.1-9 (Z), p. 104.

    h, b y d son dimensiones de la línea media y m la distancia de la línea media del alma al centro de cortante.
    """
    h, b, d = sharp.values()
    if shape == "C":
        m = -(thin["xo_mm"] + thin["x_centroid_from_web_mm"] - t / 2)
        return h / 2 * (b - m) + d * (b + m)
    sin, cos = sin_cos(theta)
    return (h * b * (h + b) + d * (h + 2 * b + d) * (2 * b * sin + h * cos)) / (2 * h + 4 * b + 4 * d)


def polar_radius(a, ix, iy, xo, yo):
    """Ec. 2.3.1-7, p. 2-4: ro = sqrt(Ix/A + Iy/A + xo² + yo²)."""
    return (ix / a + iy / a + xo**2 + yo**2).sqrt()


def asymmetry(third, iy, xo):
    """Ec. 2.3.1-6, p. 2-3: j = (∫x³dA + ∫xy²dA)/(2 Iy) - xo."""
    return third / (2 * iy) - xo


def clean(value):
    """Cero exacto para lo que se anula por simetría."""
    return D(0) if abs(value) < ZERO else value


def thin_walled(points, web_face):
    """Propiedades de pared delgada; web_face es la x de la cara exterior del alma."""
    a, xc, _, ix, iy, ixy, third = area_properties(points)
    xo, yo, cw = shear_center(points)
    xo, yo = clean(xo), clean(yo)
    return {
        "A_mm2": a,
        "x_centroid_from_web_mm": xc - web_face,
        "Ix_mm4": ix,
        "Iy_mm4": iy,
        "Ixy_mm4": clean(ixy),
        "xo_mm": xo,
        "yo_mm": yo,
        "ro_mm": polar_radius(a, ix, iy, xo, yo),
        "Cw_mm6": cw,
        "j_mm": clean(asymmetry(third, iy, xo)),
    }


def half_segment(radius, p):
    """Medio segmento circular {u > p, v > 0, u² + v² < radio²}, 0 ≤ p: área y ∫u dA. Vacío si p ≥ radio."""
    if p >= radius:
        return D(0), D(0)
    chord = (radius**2 - p**2).sqrt()
    return (radius**2 * angle(chord, p) - p * chord) / 2, chord**3 / 3


def plastic_y_channel(flat, t, r, a, xc):
    """Zy de la C: eje a xp de la cara exterior del alma con A/2 a cada lado; Zy = A xc - 2 Q, Q = ∫X dA del lado del alma."""
    outer, h, b = r + t, flat["h_flat_mm"], flat["b_flat_mm"]

    def web_side(x):
        inside = min(x, t)
        area, first = h * inside, h * inside**2 / 2
        p = max(outer - x, D(0))
        (big, big_u), (small, small_u) = half_segment(outer, p), half_segment(r, p)
        area += 2 * (big - small)
        first += 2 * (outer * (big - small) - (big_u - small_u))
        along = max(x - outer, D(0))
        return area + 2 * t * along, first + 2 * t * along * (outer + along / 2)

    low, high = D(0), outer + b
    if web_side(high)[0] < a / 2:
        raise ValueError("el eje plástico cae en la esquina ala-labio")
    for _ in range(4 * getcontext().prec):
        middle = (low + high) / 2
        low, high = (middle, high) if web_side(middle)[0] < a / 2 else (low, middle)
    return high, a * xc - 2 * web_side(high)[1]


def plastic_y_zed(points, flat, t, r):
    """Zy de la Z: por simetría puntual el eje plástico es x = 0 (mitad del alma); Zy = ∫|x|dA.

    Mitad superior: ∫|x| = ∫x + 2 ∫(-x) en x < 0, que es medio espesor del alma y un medio segmento de la esquina.
    """
    half = points[: len(points) // 2]
    p = r + t / 2
    area, first = half_segment(r + t, p)
    beyond = flat["h_flat_mm"] / 2 * (t / 2) ** 2 / 2 + first - p * area
    return 2 * (sum(x * da for x, _, da in half) + 2 * beyond)


def section(shape, h_out, b_out, d_out, t, r, theta):
    flat, sharp = dimensions(h_out, b_out, d_out, t, r, theta)
    sin, cos = sin_cos(theta)
    web_face = -t / 2
    # Extremo del labio superior: cara exterior en P + D (cosθ, -sinθ); la línea media, t/2 hacia dentro (C: θ = 90°).
    start = (web_face + b_out + d_out * cos - t / 2 * sin, h_out / 2 - d_out * sin - t / 2 * cos)
    radius = r + t / 2
    parts = centerline(shape, *flat.values(), radius, theta, start)
    solid = solid_points(parts, radius, t)
    a, xc, _, ix, iy, ixy, third = area_properties(solid)
    thin = thin_walled(midline_points(parts, radius, t), web_face)
    sharp_parts = centerline(shape, *sharp.values(), D(0), theta, start)
    sharp_thin = thin_walled(midline_points(sharp_parts, D(0), t), web_face)

    wn_max = warping_extreme(parts, radius, t, thin)
    closed = closed_form_warping(shape, sharp, sharp_thin, t, theta)
    if abs(warping_extreme(sharp_parts, D(0), t, sharp_thin) / closed - 1) > D("1e-30"):
        raise ValueError("ωn,max de esquinas agudas no coincide con la fórmula cerrada de la p. 104 del Commentary")

    upper = solid[: len(solid) // 2]
    if min(y for _, y, _ in upper) <= 0:
        raise ValueError("el labio cruza el eje plástico y = 0")
    result = {"A_mm2": a}
    if shape == "C":
        from_web = xc - web_face
        xp, zy = plastic_y_channel(flat, t, r, a, from_web)
        result |= {
            "x_centroid_from_web_mm": from_web,
            "Sy_web_mm3": iy / from_web,
            "Sy_tips_mm3": iy / (b_out - from_web),
            "x_plastic_from_web_mm": xp,
        }
    else:
        if min(x for x, _, _ in upper[: 3 * len(upper) // 5]) <= 0:  # labio, su esquina y ala
            raise ValueError("el labio cruza el eje plástico x = 0")
        extreme = web_face + b_out + d_out * cos
        zy = plastic_y_zed(solid, flat, t, r)
        center, half_range = (ix + iy) / 2, (((ix - iy) / 2) ** 2 + ixy**2).sqrt()
        # I(α) = Ix cos²α + Iy sin²α - Ixy sin 2α es máximo en α = -(1/2) ang(Ix - Iy, 2 Ixy).
        result |= {
            "x_extreme_from_centroid_mm": extreme,
            "Sy_mm3": iy / extreme,
            "I1_mm4": center + half_range,
            "I2_mm4": center - half_range,
            "angle_deg": -angle(2 * ixy, ix - iy) / 2 * 180 / PI,
        }
        for value in (thin["xo_mm"], thin["yo_mm"], thin["j_mm"], clean(xc), clean(third)):
            if value != 0:
                raise ValueError("la Z no resultó punto-simétrica")
    # El centro de cortante es el de pared delgada; respecto al centroide del sólido cambia lo que cambia el centroide.
    xo_solid = clean(thin["xo_mm"] + thin["x_centroid_from_web_mm"] - (xc - web_face))
    return result | {
        "y_extreme_from_centroid_mm": h_out / 2,
        "Ix_mm4": ix,
        "Iy_mm4": iy,
        "Ixy_mm4": clean(ixy),
        "Sx_mm3": ix / (h_out / 2),
        "rx_mm": (ix / a).sqrt(),
        "ry_mm": (iy / a).sqrt(),
        "Zx_mm3": 2 * sum(y * da for _, y, da in upper),
        "Zy_mm3": zy,
        "J_mm4": a * t**2 / 3,
        "Cw_mm6": thin["Cw_mm6"],
        "wn_max_mm2": wn_max,
        "xo_mm": thin["xo_mm"],
        "xo_solid_mm": xo_solid,
        "yo_mm": thin["yo_mm"],
        "ro_mm": polar_radius(a, ix, iy, thin["xo_mm"], D(0)),
        "ro_solid_mm": polar_radius(a, ix, iy, xo_solid, D(0)),
        "j_mm": thin["j_mm"],
        "j_solid_mm": clean(asymmetry(clean(third), iy, xo_solid)),
        **flat,
        "h_over_t": flat["h_flat_mm"] / t,
        "b_over_t": flat["b_flat_mm"] / t,
        "d_over_t": flat["d_flat_mm"] / t,
        "R_over_t": r / t,
        "do_over_bo": d_out / b_out,
        **sharp,
        "midline_model": thin,
        "sharp_midline_model": sharp_thin,
    }


# --- Casos -------------------------------------------------------------------------------------------------------------

# id, forma, H, B, D, t, R, θ, nota
CASES = [
    ("C-01", "C", "80", "40", "15", "2", "2", "90", "Robusta, R/t = 1; el eje plástico y cae en las alas"),
    ("C-02", "C", "300", "75", "20", "1.5", "3", "90", "Alma esbelta; el eje plástico y cae en el espesor del alma"),
    ("C-03", "C", "200", "60", "10", "1", "1.5", "90", "Labio corto (D/B = 1/6) y t = 1 mm"),
    ("C-04", "C", "150", "80", "40", "1.5", "15", "90", "Labio largo (D/B = 0.5) y R/t = 10"),
    ("C-05", "C", "210", "90", "25", "3", "4.5", "90", "t = 3 mm; eje plástico y en la esquina alma-ala; dimensiones de Z-05"),
    ("Z-01", "Z", "80", "40", "15", "2", "2", "45", "Robusta, labio a 45°, R/t = 1"),
    ("Z-02", "Z", "300", "80", "25", "1.5", "3", "50", "Alma esbelta, labio a 50°"),
    ("Z-03", "Z", "200", "70", "12", "1", "1.5", "60", "Labio corto a 60° y t = 1 mm"),
    ("Z-04", "Z", "150", "75", "35", "1.5", "15", "45", "Labio largo a 45° y R/t = 10"),
    ("Z-05", "Z", "210", "90", "25", "3", "4.5", "90", "Control a 90°: A, Ix, Sx, Zx y J deben coincidir con C-05"),
]
INPUT_NAMES = ("H_mm", "B_mm", "D_mm", "t_mm", "R_mm", "theta_deg")
EQUATIONS = ["2.3.1-6", "2.3.1-7", "Table B4.1-1", "Table 2.3.3-1"]
PAGES = [5, 7, 26, 28, 48, 49, 50, "2-3", "2-4", "2-12"]


def build():
    cases = []
    for case_id, shape, *values, note in CASES:
        numbers = [D(value) for value in values]
        inputs = {"shape": shape, **dict(zip(INPUT_NAMES, numbers, strict=True))}
        cases.append(case(case_id, "B5 (section)", EQUATIONS, PAGES, inputs, section(shape, *numbers), note))
    return cases


if __name__ == "__main__":
    scope = "B5 (p. 28) con las variables de la Tabla B4.1-1 (p. 26), Sfc (p. 48), Sf (p. 49), Zf (p. 50)"
    scope += ", Ecs. 2.3.1-6 y 2.3.1-7 (pp. 2-3 y 2-4) y Tabla 2.3.3-1, nota 1 (p. 2-12)"
    scope += "; ωn,max de G8.1 (p. 68) según Commentary C-G8.1-1 y C-G8.1-2 (Commentary, p. 104)"
    write_reference("sections", scope, build())
