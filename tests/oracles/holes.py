"""Oráculo de miembros con agujeros en el alma de AISI S100-24 (hito M9): sección neta y promedio, pandeo elástico
global, local y distorsional con agujeros, resistencias E3.1, E3.2, E4, F3.1, F3.2, F4, G3, G6 y G8.1. Solo LRFD.

Alcance (decisiones del usuario): C y Z con labio, una línea de agujeros centrados en el alma y sin borde rigidizado;
G3, G6 y 1.1.3 solo para C; en el ancho efectivo el pandeo global también usa las propiedades promedio (no se usa la
excepción de la p. 2-5); no se usa el permiso de ignorar agujeros con relación ≤ 0.015 (p. 45); 1.1.3 con la regla de
0.38 y, desde ahí, 1.2.2(a) y no la alternativa 1.2.1(a); β = 1.0 en el pandeo distorsional a flexión.

Índice del PDF: p. n = n + 44; p. 1-n = 186 + n; p. 2-n = 204 + n; Commentary p. n = n + 267; Commentary p. 2-n = 457 + n.

Lecturas del texto que la norma no cierra:
- Sección neta: se quita el rectángulo dh × t centrado en el alma. Cw,net, xo,net, yo,net, j,net y ωn,max: línea media con
  t = 0 en el agujero (p. 2-5; Commentary, pp. 2-25 y 104); la coordenada sectorial es continua a través del agujero.
- J,net = Anet t²/3, como en sections.py.
- Eje principal menor de la Z: se calcula con Ix,avg, Iy,avg e Ixy,avg, no promediando I2.
- Local (2.3.2.1 y 2.3.2.2, pp. 2-10 y 2-11): Anet/Ag y Sfcnet/Sfc multiplican solo a las franjas junto al agujero.
  La sección neta incluye además el ala y el labio, sin reducir. El factor convierte la tensión a la sección bruta y
  después se extrapola a la fibra extrema con el eje neutro bruto (Commentary, p. 2-43).
- k del ala en el pandeo local: el de 1.3 a la tensión f, que es dato (Fy en estos casos).
- G3 (p. 59): dh-eq y Lh-eq reemplazan a dh y Lh en G3-2 a G3-8. Los límites (a) a (h) y la frontera dh/h = 0.10 usan los
  valores reales. Si 0.10 < dh/h y dh-eq/h < 0.10, G3-2 daría Vyh > Vy: no hay casos en ese intervalo.
- 1.1.3(a) con dh/h < 0.38: ni b1 y b2 ni Sec y Set descuentan el agujero (Commentary, p. 1-9: la resistencia a flexión
  «is unaffected»). «hole_deducted» da la otra lectura: b1 y b2 sin agujero, pero módulos con el agujero descontado.
- Los límites se comparan con el valor en mm; un caso entre ese valor y las pulgadas exactas se rechaza al generar.
"""

from decimal import Decimal as D
from functools import cache

import appendix_1 as a1
import appendix_2 as a2
import chapter_e
import chapter_f
import chapter_g
import sections
from _common import case, pi, write_reference

PI = pi()
PHI_C, PHI_B, PHI_V = D("0.85"), D("0.90"), D("0.90")  # E3 (p. 44) y E4 (p. 46); F3 (p. 51) y F4 (p. 54); G2 (p. 56)
LAMBDA_MAX = D(5)  # E3.2 (p. 45), E4 (p. 46), F3.2 (p. 52) y F4 (p. 54)
INCH = D("25.4")
RESIDUE = D("1e-28")  # relativo


def out(reason, value, limit):
    return {"out_of_scope": True, "reason": reason, "value": value, "limit": limit}


def first_violation(limits):
    """limits: (motivo, valor, signo, límite en mm o adimensional, límite en pulgadas o None). Devuelve la primera."""
    tests = {
        "<=": lambda v, m: v <= m,
        ">=": lambda v, m: v >= m,
        ">": lambda v, m: v > m,
    }
    found = None
    for reason, value, sign, limit, inches in limits:
        ok = tests[sign](value, limit)
        if inches is not None and tests[sign](value, D(inches) * INCH) != ok:
            raise ValueError(f"{reason}: el valor {value} cae entre el límite en mm y el de pulgadas")
        if not ok and found is None:
            found = out(f"no se cumple {reason}", value, limit)
    return found


# --- 2.3.1 Sección bruta, neta y promedio ----------------------------------------------------------------------------


def thin_net(shape, h_out, b_out, d_out, t, r, theta, dh):
    """xo, yo, j, Cw y ωn,max de la línea media con espesor cero en el agujero (p. 2-5; Commentary, pp. 2-25 y 104)."""
    flat, _ = sections.dimensions(h_out, b_out, d_out, t, r, theta)
    sin, cos = a2.sin_cos(theta)
    face, radius = -t / 2, r + t / 2
    start = (face + b_out + d_out * cos - t / 2 * sin, h_out / 2 - d_out * sin - t / 2 * cos)
    parts = [(part, t) for part in sections.centerline(shape, *flat.values(), radius, theta, start)]
    (upper, _), (lower, _) = parts[4:6]  # las dos mitades del alma
    solid = flat["h_flat_mm"] / 2 - dh / 2
    if solid <= 0 or upper[4] or lower[4]:
        raise ValueError("el agujero no cabe en la parte plana del alma")
    x, heading = upper[0], upper[2]
    web = [((*upper[:3], solid, 0), t)]
    if dh:
        web += [((x, dh / 2, heading, dh / 2, 0), D(0)), ((x, D(0), heading, dh / 2, 0), D(0))]
    web += [((x, -dh / 2, heading, solid, 0), t)]
    parts[4:6] = web

    def integrate(shift_x, shift_y):
        """Puntos (x, y, dA, ω) y extremos de ω del material, con el polo en el origen trasladado."""
        points, extremes, omega = [], [], D(0)
        for (x0, y0, *rest), thickness in parts:
            part = (x0 - shift_x, y0 - shift_y, *rest)
            for u, weight in sections.ARC_RULE:
                px, py, _, _, step = sections.position(part, radius, u)
                points.append((px, py, weight * part[3] * thickness, omega + step))
            end = omega + sections.position(part, radius, D(1))[4]
            if thickness:
                extremes += [omega, end, *(omega + step for step in arc_extremes(part, radius))]
            omega = end
        return points, extremes

    points, _ = integrate(D(0), D(0))
    a, xc, yc, ix, iy, ixy, third = sections.area_properties(points)
    xo, yo, cw = sections.shear_center(points)
    points, extremes = integrate(xc + xo, yc + yo)
    mean = sum(p[3] * p[2] for p in points) / a
    if abs(sum((p[3] - mean) ** 2 * p[2] for p in points) / cw - 1) > RESIDUE:
        raise ValueError("∫ωn² t ds no da Cw")
    clean = sections.clean
    return {
        "xo_mm": clean(xo),
        "yo_mm": clean(yo),
        "j_mm": clean(sections.asymmetry(third, iy, clean(xo))),
        "Cw_mm6": cw,
        "wn_max_mm2": max(abs(value - mean) for value in extremes),
        "x_centroid": xc - face,
    }


def arc_extremes(part, radius):
    """Incrementos de ω donde la tangente del arco pasa por el polo (origen): dω/ds = 0."""
    x0, y0, heading, _, turn = part
    if not turn:
        return []
    side = 1 if turn > 0 else -1
    sin, cos = a2.sin_cos(heading)
    ex, ey = side * sin, -side * cos  # del centro al inicio del arco
    vx, vy = radius * ex - x0, radius * ey - y0  # del centro al polo
    rho2 = vx**2 + vy**2
    if rho2 <= radius**2:
        return []
    root, found = (rho2 - radius**2).sqrt(), []
    for sign in (1, -1):
        qx, qy = (radius * vx - sign * root * vy) / rho2, (radius * vy + sign * root * vx) / rho2
        ahead, along = side * (ex * qy - ey * qx), ex * qx + ey * qy
        if ahead > 0:
            u = sections.angle(ahead, along) * 180 / PI / abs(turn)
            if u < 1:
                found.append(sections.position(part, radius, u)[4])
    return found


def plastic_y_channel(flat, t, r, a, xc, dh):
    """Zy de la C con el agujero: eje que divide A en dos mitades; Zy = A xc - 2 Q, con Q = ∫X dA del lado del alma."""
    outer, h = r + t, flat["h_flat_mm"] - dh

    def web_side(x):
        inside, p = min(x, t), max(outer - x, D(0))
        (big, big_u), (small, small_u) = sections.half_segment(outer, p), sections.half_segment(r, p)
        along = max(x - outer, D(0))
        area = h * inside + 2 * (big - small) + 2 * t * along
        first = h * inside**2 / 2 + 2 * (outer * (big - small) - (big_u - small_u)) + 2 * t * along * (outer + along / 2)
        return area, first

    low, high = D(0), outer + flat["b_flat_mm"]
    if web_side(high)[0] < a / 2:
        raise ValueError("el eje plástico cae en la esquina ala-labio")
    for _ in range(200):
        middle = (low + high) / 2
        low, high = (middle, high) if web_side(middle)[0] < a / 2 else (low, middle)
    return high, a * xc - 2 * web_side(high)[1]


def principal_minor(ix, iy, ixy):
    return (ix + iy) / 2 - (((ix - iy) / 2) ** 2 + ixy**2).sqrt()


def modulus_keys(shape):
    return ("Sy_web_mm3", "Sy_tips_mm3") if shape == "C" else ("Sy_mm3",)


@cache
def gross_section(shape, *dims):
    """Sección bruta de sections.py (B5, p. 28); se comprueba que thin_net sin agujero reproduce sus propiedades."""
    full = sections.section(shape, *dims)
    check = thin_net(shape, *dims, D(0))
    for key in ("Cw_mm6", "wn_max_mm2") + (("xo_mm", "j_mm") if shape == "C" else ()):
        if abs(check[key] / full[key] - 1) > RESIDUE:
            raise ValueError(f"{key}: thin_net sin agujero no coincide con sections.py")
    names = ["A_mm2", "Ix_mm4", "Iy_mm4", "Ixy_mm4", "J_mm4", "Cw_mm6", "xo_mm", "yo_mm", "ro_mm", "j_mm", "wn_max_mm2"]
    names += ["Sx_mm3", "Zx_mm3", *modulus_keys(shape), "Zy_mm3"]
    result = {name: full[name] for name in names}
    if shape == "C":
        flat, _ = sections.dimensions(*dims)
        zy = plastic_y_channel(flat, dims[3], dims[4], full["A_mm2"], full["x_centroid_from_web_mm"], D(0))[1]
        if abs(zy / full["Zy_mm3"] - 1) > RESIDUE:
            raise ValueError("Zy sin agujero no coincide con sections.py")
        result["x_centroid_from_web_mm"] = full["x_centroid_from_web_mm"]
    else:
        result["I2_mm4"] = full["I2_mm4"]
    return result


@cache
def net_section(shape, h_out, b_out, d_out, t, r, theta, dh):
    """Sección neta: la bruta menos el rectángulo dh × t en el centro del alma; módulos de F3.2-7 y F3.2-9 (p. 53)."""
    dims = (h_out, b_out, d_out, t, r, theta)
    gross, thin = gross_section(shape, *dims), thin_net(shape, *dims, dh)
    hole = dh * t
    a = gross["A_mm2"] - hole
    ix = gross["Ix_mm4"] - t * dh**3 / 12
    own = dh * t**3 / 12
    if shape == "C":
        xg = gross["x_centroid_from_web_mm"]
        xc = (gross["A_mm2"] * xg - hole * t / 2) / a
        iy = gross["Iy_mm4"] + gross["A_mm2"] * xg**2 - own - hole * t**2 / 4 - a * xc**2
        if abs(xc / thin["x_centroid"] - 1) > RESIDUE:
            raise ValueError("el centroide del sólido y el de la línea media no coinciden")
        flat, _ = sections.dimensions(*dims)
        modulus_y = {"Sy_web_mm3": iy / xc, "Sy_tips_mm3": iy / (b_out - xc)}
        zy = plastic_y_channel(flat, t, r, a, xc, dh)[1]
        extra = {"x_centroid_from_web_mm": xc}
    else:
        iy = gross["Iy_mm4"] - own
        modulus_y = {"Sy_mm3": iy * gross["Sy_mm3"] / gross["Iy_mm4"]}
        zy = gross["Zy_mm3"] - dh * t**2 / 4
        extra = {"I2_mm4": principal_minor(ix, iy, gross["Ixy_mm4"])}
    return {
        "A_mm2": a,
        "Ix_mm4": ix,
        "Iy_mm4": iy,
        "Ixy_mm4": gross["Ixy_mm4"],
        "J_mm4": a * t**2 / 3,
        "Cw_mm6": thin["Cw_mm6"],
        "xo_mm": thin["xo_mm"],
        "yo_mm": thin["yo_mm"],
        "ro_mm": sections.polar_radius(a, ix, iy, thin["xo_mm"], thin["yo_mm"]),
        "j_mm": thin["j_mm"],
        "wn_max_mm2": thin["wn_max_mm2"],
        "Sx_mm3": ix / (h_out / 2),
        "Zx_mm3": gross["Zx_mm3"] - t * dh**2 / 4,
        **modulus_y,
        "Zy_mm3": zy,
        **extra,
    }


def average_section(shape, gross, net, lh, s):
    """Ecs. 2.3.1-9 a 2.3.1-16 (p. 2-4), X,avg = [Xg (s - Lh) + Xnet Lh]/s; ro,avg de 2.3.1-7 con ellas; Cw = Cw,net (p. 2-5)."""
    if lh > s:
        raise ValueError("Lh > s")
    names = ("A_mm2", "Ix_mm4", "Iy_mm4", "Ixy_mm4", "J_mm4", "j_mm", "xo_mm", "yo_mm")
    average = {name: (gross[name] * (s - lh) + net[name] * lh) / s for name in names}
    average["ro_mm"] = sections.polar_radius(*(average[name] for name in ("A_mm2", "Ix_mm4", "Iy_mm4", "xo_mm", "yo_mm")))
    average["Cw_mm6"] = net["Cw_mm6"]
    if shape == "Z":
        average["I2_mm4"] = principal_minor(average["Ix_mm4"], average["Iy_mm4"], average["Ixy_mm4"])
    return average


def all_sections(shape, dims, hole):
    gross, net = gross_section(shape, *dims), net_section(shape, *dims, hole["dh_mm"])
    return gross, net, average_section(shape, gross, net, hole["Lh_mm"], hole["s_mm"])


# --- 2.3.1.1 y 2.3.1.2 Pandeo global ---------------------------------------------------------------------------------


def global_compression(shape, gross, average, kxlx, kyly, ktlt):
    """2.3.1.1.2 (C) y 2.3.1.1.3 (Z), p. 2-6, con propiedades promedio y Cw,net; Fcre = Pcre/Ag (2.3.1.1-1, p. 2-5).

    En la Z se revisa además el eje principal menor con la mayor de Kx Lx y Ky Ly (2.3.1.1.1, p. 2-6).
    """
    ix, iy, xo, ro, j, cw = (average[k] for k in ("Ix_mm4", "Iy_mm4", "xo_mm", "ro_mm", "J_mm4", "Cw_mm6"))
    if shape == "C":
        return a2.compression_singly(gross["A_mm2"], ix, iy, xo, ro, j, cw, kxlx, kyly, ktlt)
    minor = average["I2_mm4"]
    return a2.compression_point(gross["A_mm2"], ix, iy, minor, ro, j, cw, kxlx, kyly, max(kxlx, kyly), ktlt)


def global_flexure(shape, bending, gross, average, cb, depth, kl, ktlt):
    """2.3.1.2.1 (C, x), 2.3.1.2.2 (C, y) y 2.3.1.2.3 (Z, x), pp. 2-7 y 2-8; Fcre = Mcre/Sfc con Sfc bruto (2.3.1.2-1)."""
    ro, j, cw = average["ro_mm"], average["J_mm4"], average["Cw_mm6"]
    if bending == "x":
        if shape == "C":
            return a2.moment_c_x(cb, average["Iy_mm4"], ro, j, cw, gross["Sx_mm3"], kl, ktlt)
        return a2.moment_z_x(cb, average["Iy_mm4"], ro, j, cw, depth, gross["Sx_mm3"], kl, ktlt)
    side = {"y_web_compressed": "web", "y_lips_compressed": "lips"}[bending]
    sfc = gross[{"web": "Sy_web_mm3", "lips": "Sy_tips_mm3"}[side]]
    return a2.moment_c_y(cb, average["Ix_mm4"], ro, j, cw, average["j_mm"], side, sfc, kl, ktlt)


# --- 2.3.2 Pandeo local ----------------------------------------------------------------------------------------------


def local_buckling(shape, action, dims, dh, f):
    """2.3.2.1 (p. 2-10) y 2.3.2.2 (pp. 2-10 y 2-11), por elemento; Fcr = k π² E/(12 (1 - μ²)) (t/w)² (2.3.2.1-2).

    k del Apéndice 1: alma 4 (1.1, p. 1-1) o 1.1.2-2 (p. 1-4); ala, 1.3 a la tensión f (p. 1-13); labio 0.43 (1.2.1, p. 1-9)
    o 1.2.2-2 (p. 1-10); franjas junto al agujero, de ancho (h - dh)/2, 0.43 o 1.2.2-2, por Anet/Ag o Sfcnet/Sfc.
    y: distancia del eje neutro bruto al punto de referencia (borde plano de alma y labio, medio espesor del ala).
    Con el alma comprimida y flexión sobre y solo se dan los elementos del alma: el ala con gradiente queda fuera.
    """
    gross, net = gross_section(shape, *dims), net_section(shape, *dims, dh)
    h_out, _, d_out, t, _, theta = dims
    section = a1.Section(*dims)
    h, w, d = section.flat.values()
    strip = (h - dh) / 2
    k_flange = None
    if action != "flexure_y_web_compressed":
        k_flange = a1.edge_stiffened(w, t, d, d_out, theta, f, d)[1]["k"]
    if action == "compression":
        size, size_net = gross["A_mm2"], net["A_mm2"]
        yc = None
        table = {"web": (D(4), h, None), "web_strip": (D("0.43"), strip, None)}
        table |= {"flange": (k_flange, w, None), "lip": (D("0.43"), d, None)}
    elif action == "flexure_x":
        size, size_net, yc = gross["Sx_mm3"], net["Sx_mm3"], h_out / 2
        y_lip = yc - section.lip_start
        psi_lip = (y_lip - d * section.sin) / y_lip
        if psi_lip < 0:
            raise ValueError("el labio cruza el eje neutro")
        table = {
            "web": (a1.web_gradient(h, t, D(1), D(-1), h_out, dims[1])[1]["k"], h, h / 2),
            "web_strip": (D("0.578") / (dh / h + D("0.34")), strip, h / 2),
            "flange": (k_flange, w, yc - t / 2),
            "lip": (D("0.578") / (psi_lip + D("0.34")), d, y_lip),
        }
    else:
        size, size_net, yc = gross["Sy_web_mm3"], net["Sy_web_mm3"], gross["x_centroid_from_web_mm"]
        table = {"web": (D(4), h, yc - t / 2), "web_strip": (D("0.43"), strip, yc - t / 2)}
    elements = {}
    for name, (k, width, y) in table.items():
        plate = a1.plate_stress(k, t, width)
        reduced = plate * size_net / size if name == "web_strip" else plate
        elements[name] = {"k": k, "w_mm": width, "Fcr_plate_MPa": plate, "Fcr_gross_basis_MPa": reduced}
        if yc is not None:
            elements[name] |= {"y_mm": y, "Fcr_extreme_fiber_MPa": reduced * yc / y}
    column = "Fcr_gross_basis_MPa" if yc is None else "Fcr_extreme_fiber_MPa"
    values = {name: item[column] for name, item in elements.items()}
    at_gross = a2.smallest({name: v for name, v in values.items() if name != "web_strip"})
    at_net = a2.smallest({name: v for name, v in values.items() if name != "web"})
    force = "Pcrl_{}_N" if yc is None else "Mcrl_{}_Nmm"
    return {
        "net_over_gross": size_net / size,
        "elements": elements,
        "governing_gross": at_gross[0],
        "Fcrl_gross_MPa": at_gross[1],
        force.format("gross"): size * at_gross[1],
        "governing_net": at_net[0],
        "Fcrl_net_MPa": at_net[1],
        force.format("net"): size * at_net[1],
    }


# --- 2.3.3.3 Pandeo distorsional -------------------------------------------------------------------------------------


def distortional_inputs(shape, action, dims):
    """Dimensiones de la línea media aguda (Tabla 2.3.3-1, nota 1), área o módulo bruto y tensiones brutas relativas a f1 = 1.

    Flexión sobre x: f1 y f2 en las caras exteriores del alma, f2 = -f1 (p. 2-15). Flexión sobre y con labios comprimidos:
    f1 en la cara exterior del labio, f2 en la línea media del alma y fcg en el centroide de ala y labio (p. 2-16).
    """
    gross, (_, sharp) = gross_section(shape, *dims), sections.dimensions(*dims)
    values = {"b_mid_mm": sharp["b_sharp_mm"], "d_mid_mm": sharp["d_sharp_mm"], "ho_mm": dims[0]}
    if action == "compression":
        return values | {"Ag_mm2": gross["A_mm2"]}
    if action == "flexure_x":
        return values | {"Sfc_mm3": gross["Sx_mm3"], "f1_MPa": D(1), "f2_MPa": D(-1)}
    xc, t = gross["x_centroid_from_web_mm"], dims[3]
    xhf = a2.flange(shape, values["b_mid_mm"], values["d_mid_mm"], t, dims[5])["xhf_mm"]
    edge = dims[1] - xc
    stresses = {"f1_MPa": D(1), "f2_MPa": (t / 2 - xc) / edge, "fcg_MPa": (t / 2 - xhf - xc) / edge}
    return values | {"Sfc_mm3": gross["Sy_tips_mm3"], **stresses}


def distortional(shape, action, t, theta, data, lh, s, lm):
    """2.3.3.3 (p. 2-17), una línea de agujeros: tr reemplaza a t en 2.3.3.1-4, -6, 2.3.3.2-5, -7 y -9; Lcrd no cambia.

    Lh ≤ Ldh: tr = t (1 - Lh/Ldh)^(1/3) (2.3.3.3-1); Lh > Ldh: tr = 0; Ldh = menor de Lcrd, Lm y s; Lm = None es Lm = Lcrd.
    kφwe es proporcional a t³ y kφwg a t, así que se escalan las del miembro sin agujeros. kφ = 0, β = 1.0.
    """
    p = a2.flange(shape, data["b_mid_mm"], data["d_mid_mm"], t, theta)
    zero = D(0)
    if action == "compression":
        solid = a2.distortional_compression(p, t, data["ho_mm"], lm, zero, data["Ag_mm2"])
    elif action == "flexure_x":
        f1, f2 = data["f1_MPa"], data["f2_MPa"]
        solid = a2.distortional_flexure_perpendicular(p, t, data["ho_mm"], f1, f2, lm, None, zero, data["Sfc_mm3"])
    else:
        stresses = (data["f1_MPa"], data["f2_MPa"], data["fcg_MPa"])
        solid = a2.distortional_flexure_parallel(p, t, *stresses, lm, None, zero, data["Sfc_mm3"])
    ldh = min(solid["Lcrd_mm"], s, *([] if lm is None else [lm]))
    cube = max(1 - lh / ldh, zero)
    tr = t * cube ** (D(1) / 3) if cube else zero
    kfe, kfg = solid["k_phi_fe_N"], solid["k_phi_fg_mm2"]
    kwe, kwg = solid["k_phi_we_N"] * cube, solid["k_phi_wg_mm2"] * tr / t
    fcrd = (kfe + kwe) / (kfg + kwg)
    size, name = (data["Ag_mm2"], "Pcrd_N") if action == "compression" else (data["Sfc_mm3"], "Mcrd_Nmm")
    return {
        "Lcrd_mm": solid["Lcrd_mm"],
        "Ld_mm": solid["Ld_mm"],
        "Ldh_mm": ldh,
        "tr_mm": tr,
        "k_phi_fe_N": kfe,
        "k_phi_we_N": kwe,
        "k_phi_fg_mm2": kfg,
        "k_phi_wg_mm2": kwg,
        "Fcrd_MPa": fcrd,
        name: size * fcrd,
        "Fcrd_without_holes_MPa": solid["Fcrd_MPa"],
    }


# --- E3.2, E4, F3.2 y F4 con agujeros --------------------------------------------------------------------------------


def slenderness_out(name, value, provision):
    return {**out(f"{name} > 5: {provision}", value, LAMBDA_MAX), name: value}


def e3_2(anet, fy, pne, pcrl_gross, pcrl_net):
    """E3.2, p. 45: Pnl = menor de E3.2-1 (con el menor Pcrl, bruto o neto) y E3.2-3 (con el Pcrl neto).

    E3.2-3: Pnl = 1.2 Pynet (1 + 0.10 λl²)/(1 + 0.55 λl² Pynet/Pne) ≤ Pynet; Pynet = Anet Fy (-4); λl = sqrt(Pne/Pcrl) (-2).
    """
    first = chapter_e.e3_2(pne, min(pcrl_gross, pcrl_net))
    if "out_of_scope" in first:
        return slenderness_out("lambda_l", first["lambda_l"], "E3.2, p. 45")
    pynet, x = anet * fy, pne / pcrl_net
    uncapped = D("1.2") * pynet * (1 + D("0.10") * x) / (1 + D("0.55") * x * pynet / pne)
    second = min(uncapped, pynet)
    pnl = min(first["Pnl_N"], second)
    return {
        "Pynet_N": pynet,
        "lambda_l_E3_2_1": first["lambda_l"],
        "Pnl_E3_2_1_N": first["Pnl_N"],
        "lambda_l_net": x.sqrt(),
        "Pnl_E3_2_3_uncapped_N": uncapped,
        "Pnl_E3_2_3_N": second,
        "governing": "E3.2-1" if first["Pnl_N"] <= second else "E3.2-3",
        "Pnl_N": pnl,
        "phi_c": PHI_C,
        "phi_Pnl_N": PHI_C * pnl,
    }


def e4(ag, anet, fy, pcrd):
    """E4-4, p. 47: Pnd = 1.2 Pynet (1 + 0.05 λd²)/(1 + 0.67 λd² Pynet/Py) ≤ Pynet; λd = sqrt(Py/Pcrd) (E4-2, p. 46)."""
    py, pynet = ag * fy, anet * fy
    x = py / pcrd
    if x > LAMBDA_MAX**2:
        return slenderness_out("lambda_d", x.sqrt(), "E4, p. 46")
    uncapped = D("1.2") * pynet * (1 + D("0.05") * x) / (1 + D("0.67") * x * pynet / py)
    pnd = min(uncapped, pynet)
    values = {"Py_N": py, "Pynet_N": pynet, "lambda_d": x.sqrt(), "Pnd_uncapped_N": uncapped, "Pnd_N": pnd}
    return {**values, "phi_c": PHI_C, "phi_Pnd_N": PHI_C * pnd}


def net_moments(sf_net, zf_net, fy):
    """Ecs. F3.2-7 a F3.2-9, p. 53: Mpnet = Zfnet Fy; Mynet = Sfnet Fy; My3net = Mpnet - (Mpnet - Mynet)/9."""
    mp, my = zf_net * fy, sf_net * fy
    return {"Mpnet_Nmm": mp, "Mynet_Nmm": my, "My3net_Nmm": mp - (mp - my) / 9}


def f3_2(sf, zf, sf_net, zf_net, fy, mne, mcrl_gross, mcrl_net, alpha_s, yc, depth):
    """F3.2, pp. 52 y 53: Mnl = menor de F3.2-1 (con el menor Mcrl) y F3.2-6 (con el Mcrl neto).

    F3.2-6: Mnl = Mpnet (1 + 0.10 αs λl²)/(1 + 0.55 βs λl² Mpnet/(ks M̄ne)) ≤ My3net; ks y βs, de la sección bruta (-3 y -4).
    """
    first = chapter_f.f3_2(sf, zf, fy, mne, min(mcrl_gross, mcrl_net), alpha_s, yc, depth)
    if "out_of_scope" in first:
        return slenderness_out("lambda_l", first["lambda_l"], "F3.2, p. 52")
    net, bar = net_moments(sf_net, zf_net, fy), first["Mne_bar_Nmm"]
    mp, x = net["Mpnet_Nmm"], bar / mcrl_net
    denominator = 1 + D("0.55") * first["beta_s"] * x * mp / (first["ks"] * bar)
    uncapped = mp * (1 + D("0.10") * alpha_s * x) / denominator
    second = min(uncapped, net["My3net_Nmm"])
    mnl = min(first["Mnl_Nmm"], second)
    return {
        **{key: first[key] for key in ("My_Nmm", "Mp_Nmm", "ks", "beta_s", "My3_Nmm", "Mne_bar_Nmm")},
        **net,
        "lambda_l_F3_2_1": first["lambda_l"],
        "Mnl_F3_2_1_Nmm": first["Mnl_Nmm"],
        "lambda_l_net": x.sqrt(),
        "Mnl_F3_2_6_uncapped_Nmm": uncapped,
        "Mnl_F3_2_6_Nmm": second,
        "governing": "F3.2-1" if first["Mnl_Nmm"] <= second else "F3.2-6",
        "Mnl_Nmm": mnl,
        "phi_b": PHI_B,
        "phi_Mnl_Nmm": PHI_B * mnl,
    }


def f4(sf, zf, sf_net, zf_net, fy, mcrd, alpha_s, yc, depth):
    """F4-4, p. 55: Mnd = Mpnet (1 + 0.07 αs λd²)/(1 + 0.60 βs λd² Mpnet/Mp) ≤ My3net; λd = sqrt(My/Mcrd) (F4-2, p. 54)."""
    gross, net = chapter_f.section_terms(sf, zf, fy, yc, depth), net_moments(sf_net, zf_net, fy)
    x = gross["My_Nmm"] / mcrd
    if x > LAMBDA_MAX**2:
        return slenderness_out("lambda_d", x.sqrt(), "F4, p. 54")
    mp = net["Mpnet_Nmm"]
    uncapped = mp * (1 + D("0.07") * alpha_s * x) / (1 + D("0.60") * gross["beta_s"] * x * mp / gross["Mp_Nmm"])
    mnd = min(uncapped, net["My3net_Nmm"])
    values = {**gross, **net, "lambda_d": x.sqrt(), "Mnd_uncapped_Nmm": uncapped, "Mnd_Nmm": mnd}
    return {**values, "phi_b": PHI_B, "phi_Mnd_Nmm": PHI_B * mnd}


# --- G3 Cortante -----------------------------------------------------------------------------------------------------


def g3(h, t, bf, fy, hole_shape, dh, lh, radius, s, a):
    """G3, Ecs. G3-1 a G3-10, pp. 58 y 59, con G2.1 (pp. 56 y 57) y G2.3 (p. 57); almas sin rigidizadores transversales.

    El límite (b), 1.0 ≤ a/h ≤ 2.0, es solo de almas rigidizadas. a = dos veces la distancia del extremo del miembro al
    centro del agujero (p. 58), dato. s = None: un solo agujero, sin límite (f).
    """
    round_hole = hole_shape in ("circular", "slotted")
    limits = [
        ("h/t ≤ 200 (B4.1(a), p. 25)", h / t, "<=", D(200), None),
        ("G3(a): dh/h ≤ 0.8", dh / h, "<=", D("0.8"), None),
        ("G3(c): Lh/a ≤ 0.9", lh / a, "<=", D("0.9"), None),
        ("G3(d): Lh/dh ≥ 1.0", lh / dh, ">=", D(1), None),
        ("G3(d): Lh/dh ≤ 3.0", lh / dh, "<=", D(3), None),
    ]
    if s is not None:
        limits.append(("G3(f): distancia libre entre agujeros ≥ 457 mm", s - lh, ">=", D(457), "18"))
    if hole_shape != "circular":
        limits.append(("G3(h): radio de esquina ≥ 2t", radius, ">=", 2 * t, None))
    violation = first_violation(limits)
    if violation:
        return violation
    result, d_eq, l_eq = {"dh_over_h": dh / h}, dh, lh
    if round_hole:
        area = PI * dh**2 / 4 + (lh - dh) * dh  # círculo, o ranura de extremos semicirculares (Commentary, Fig. C-G3-1)
        d_eq = (D("0.003") * lh / dh + D("0.822")) * dh
        l_eq = D("0.865") * area / d_eq
        result |= {"Ah_mm2": area, "dh_eq_mm": d_eq, "Lh_eq_mm": l_eq}
    vy = D("0.6") * h * t * fy
    if dh / h <= D("0.10"):
        branch, vyh = "G3-1", vy
    else:
        if d_eq / h < D("0.10"):
            raise ValueError("dh/h > 0.10 con dh-eq/h < 0.10: G3-2 daría Vyh > Vy")
        r, x = l_eq / d_eq, d_eq / h - D("0.1")
        a0 = D("-0.173") - D("0.925") * r + D("0.0524") * r**2
        a_1 = D("-3.41") + D("1.99") * r - D("0.0995") * r**2
        a_2 = D("2.68") - D("1.08") * r + D("0.0466") * r**2
        branch, vyh = "G3-2", vy * (1 + a0 * x + a_1 * x**2 + a_2 * x**3)
        result |= {"a0": a0, "a1": a_1, "a2": a_2}
    kv = D("4.86") + D("6.15") * h / a - D("3.63") * d_eq / h - D("19.6") * d_eq / a
    kv += D("13.9") * d_eq**2 / (a * h) + D("0.57") * bf / h
    alpha = (1 - D("0.4") * (l_eq - d_eq) / h) ** 2
    vcr = h * t * a1.plate_stress(kv, t, h)
    vcrh = alpha * vcr
    lam = (vyh / vcrh).sqrt()
    vn = min(D("1.2") * vyh / (1 + D("0.57") * lam**2), vyh)
    return {
        **result,
        "Vyh_equation": branch,
        "Vy_N": vy,
        "Vyh_N": vyh,
        "kv": kv,
        "Vcr_N": vcr,
        "alpha_vh": alpha,
        "Vcrh_N": vcrh,
        "lambda_v": lam,
        "Vn_N": vn,
        "phi_v": PHI_V,
        "phi_Vn_N": PHI_V * vn,
    }


# --- G6 Web crippling ------------------------------------------------------------------------------------------------


def g6(support, load_case, h, t, fy, r, n, d, hole_shape, dh, lh, radius, s, end_to_hole, x):
    """G6, Ecs. G6-1 y G6-2, p. 65, sobre Pn de G5-1 con la Tabla G5-2 (pp. 60 a 62). Rc multiplica también a φw Pn.

    x: distancia más cercana entre el agujero y el borde del apoyo; x < 0 indica agujero dentro del apoyo.
    """
    if load_case not in ("EOF", "IOF"):
        reason = "G6 solo da Rc para one-flange loading (Ecs. G6-1 y G6-2, p. 65)"
        return {"out_of_scope": True, "reason": reason}
    limits = [
        ("agujero fuera de la longitud de apoyo; si no, exige rigidizador de apoyo (p. 65)", x, ">=", D(0), None),
        ("G6(a): dh/h ≤ 0.7", dh / h, "<=", D("0.7"), None),
        ("G6(b): h/t ≤ 200", h / t, "<=", D(200), None),
        ("G6(e): distancia del extremo al borde del agujero ≥ d", end_to_hole, ">=", d, None),
        ("G6(i): dh > 14.3 mm", dh, ">", D("14.3"), "0.5625"),
    ]
    if s is not None:
        limits.append(("G6(d): distancia libre entre agujeros ≥ 457 mm", s - lh, ">=", D(457), "18"))
    if hole_shape == "circular":
        limits.append(("G6(h): diámetro ≤ 152 mm", dh, "<=", D(152), "6"))
    else:
        limits += [
            ("G6(f): radio de esquina ≥ 2t", radius, ">=", 2 * t, None),
            ("G6(g): dh ≤ 63.5 mm", dh, "<=", D("63.5"), "2.5"),
            ("G6(g): Lh ≤ 114 mm", lh, "<=", D(114), "4.5"),
        ]
    if load_case == "EOF":
        limits.append(("G6: N ≥ 25.4 mm, end one-flange", n, ">=", D("25.4"), "1"))
        equation, rc = "G6-1", D("1.01") - D("0.325") * dh / h + D("0.083") * x / h
    else:
        limits.append(("G6: N ≥ 76.2 mm, interior one-flange", n, ">=", D("76.2"), "3"))
        equation, rc = "G6-2", D("0.90") - D("0.047") * dh / h + D("0.053") * x / h
    violation = first_violation(limits)
    if violation:
        return violation
    edge = D(0) if load_case == "EOF" else D(3) * h
    solid = chapter_g.g5("C", support, load_case, h, t, fy, r, n, D(90), d, edge, None)
    if "out_of_scope" in solid:
        raise ValueError("fuera de G5")
    reduction = min(rc, D(1))
    return {
        "equation": equation,
        "Pn_without_hole_N": solid["Pn_N"],
        "Rc_uncapped": rc,
        "Rc": reduction,
        "Pn_N": reduction * solid["Pn_N"],
        "phi_w": solid["phi_w"],
        "phi_Pn_N": reduction * solid["phi_Pn_N"],
    }


# --- E3.1 Ancho efectivo en compresión -------------------------------------------------------------------------------


def web_with_hole(h, t, h_out, f, hole, s_end):
    """1.1.1(a), pp. 1-2 y 1-3: ancho efectivo total del alma con agujeros en compresión uniforme.

    Circular: λ con k = 4; b = w - dh si λ ≤ 0.673 (1.1.1-1); b = w (1 - 0.22/λ - 0.8 dh/w + 0.085 dh/(w λ))/λ si no (1.1.1-2);
    b ≤ w - dh. No circular: dos franjas no rigidizadas de ancho c = (w - dh)/2 y k = 0.43.
    """
    dh, lh, s = hole["dh_mm"], hole["Lh_mm"], hole["s_mm"]
    if hole["hole_shape"] == "circular":
        violation = first_violation(
            [
                ("1.1.1(a): dh/w ≤ 0.50", dh / h, "<=", D("0.50"), None),
                ("1.1.1(a): w/t ≤ 70", h / t, "<=", D(70), None),
                ("1.1.1(a): s ≥ 0.50w", s, ">=", h / 2, None),
                ("1.1.1(a): s ≥ 3dh", s, ">=", 3 * dh, None),
            ]
        )
        if violation:
            return violation
        fcrl = a1.plate_stress(D(4), t, h)
        lam = (f / fcrl).sqrt()
        if lam <= D("0.673"):
            equation, uncapped = "1.1.1-1", h - dh
        else:
            equation = "1.1.1-2"
            uncapped = h * (1 - D("0.22") / lam - D("0.8") * dh / h + D("0.085") * dh / (h * lam)) / lam
        width = min(uncapped, h - dh)
        return {"equation": equation, "k": D(4), "Fcrl_MPa": fcrl, "lambda": lam, "b_uncapped_mm": uncapped, "b_total_mm": width}
    violation = first_violation(
        [
            ("1.1.1(a)(1): s ≥ 610 mm", s, ">=", D(610), "24"),
            ("1.1.1(a)(2): s_end ≥ 254 mm", s_end, ">=", D(254), "10"),
            ("1.1.1(a)(3): dh ≤ 63.5 mm", dh, "<=", D("63.5"), "2.5"),
            ("1.1.1(a)(4): Lh ≤ 114 mm", lh, "<=", D(114), "4.5"),
            ("1.1.1(a)(5): dh/wo ≤ 0.5", dh / h_out, "<=", D("0.5"), None),
        ]
    )
    if violation:
        return violation
    c = (h - dh) / 2
    strip = a1.uniform(c, t, f, D("0.43"))
    return {"equation": "1.1-1, k = 0.43", "c_mm": c, **strip, "b_total_mm": 2 * strip["b_mm"]}


def ewm_compression(shape, dims, hole, s_end, fy, lengths):
    """E3.1, pp. 44 y 45: Pnl = Ae Fn ≤ Pne; Fn de E2 con Fcre Ag/Anet; Fcre de 2.3.1.1 con propiedades promedio."""
    gross, net, average = all_sections(shape, dims, hole)
    section, t = a1.Section(*dims), dims[3]
    h, w, d = section.flat.values()
    limits = web_with_hole(h, t, dims[0], fy, hole, s_end)
    if "out_of_scope" in limits:
        return limits
    buckling = global_compression(shape, gross, average, *lengths)
    fcre = buckling["Fcre_MPa"] * gross["A_mm2"] / net["A_mm2"]
    branch, column = chapter_e.e2(gross["A_mm2"], fy, fcre)
    fn = column["Fn_MPa"]
    web = web_with_hole(h, t, dims[0], fn, hole, s_end)
    lip = a1.uniform(d, t, fn, D("0.43"))
    flange = a1.edge_stiffened(w, t, d, dims[2], dims[5], fn, lip["b_mm"])[1]
    if "out_of_scope" in flange:
        raise ValueError("fuera de 1.3")
    ae = gross["A_mm2"] - t * (h - web["b_total_mm"] + 2 * (w - flange["b_mm"] + d - flange["ds_mm"]))
    pnl = min(ae * fn, column["Pne_N"])
    return {
        "Ag_mm2": gross["A_mm2"],
        "Anet_mm2": net["A_mm2"],
        "Pcre_N": buckling["Pcre_N"],
        "Fcre_MPa": buckling["Fcre_MPa"],
        "Fcre_Ag_over_Anet_MPa": fcre,
        "lambda_c": column["lambda_c"],
        "Fn_equation": branch,
        "Fn_MPa": fn,
        "web": web,
        "flange": flange,
        "lip": lip,
        "Ae_mm2": ae,
        "Pnl_N": pnl,
        "phi_c": PHI_C,
        "phi_Pnl_N": PHI_C * pnl,
    }


# --- F3.1 Ancho efectivo en flexión ----------------------------------------------------------------------------------


def without_hole(parts, top, bottom):
    """Tramos del alma (y1, y2) menos el intervalo del agujero."""
    pieces = []
    for y1, y2 in parts:
        pieces += [(y1, min(y2, top)), (max(y1, bottom), y2)]
    return [part for part in pieces if part[1] > part[0]]


def effective_flexure(dims, dh, fn, fy, deduct):
    """1.1.3(a), p. 1-6, con 1.3 y 1.2.2(a): punto fijo del eje neutro, como appendix_1.section_flexure.

    dh/h < 0.38: b1 y b2 de 1.1.2(a) «assuming no hole exists»; deduct descuenta el agujero de los módulos.
    dh/h ≥ 0.38: la parte comprimida es un elemento no rigidizado junto al agujero, f1 en el borde plano del alma y f2 en el
    borde del agujero (Fig. 1.2.2-1(a), k de 1.2.2-2); la franja traccionada es totalmente efectiva.
    """
    section = a1.Section(*dims)
    h, w, d = section.flat.values()
    h_out, t = section.H, section.t
    start, top, bottom = section.r + t, (h_out - dh) / 2, (h_out + dh) / 2
    lip_end = section.lip_start + d * section.sin
    unstiffened = dh / h >= D("0.38")
    yc = h_out / 2
    for _ in range(2000):

        def stress(y, axis=yc):
            return fn * (axis - y) / axis

        lip_f1, lip_f2 = stress(section.lip_start), stress(lip_end)
        lip = a1.lip_gradient(d, t, lip_f1, lip_f1, lip_f2, "supported")[1]
        flange = a1.edge_stiffened(w, t, d, section.D, section.theta, fn, lip["b_mm"])[1]
        f1 = stress(start)
        if unstiffened:
            f2 = stress(top)
            if f2 <= 0:
                raise ValueError("el eje neutro sube hasta el agujero")
            web = a1.lip_gradient((h - dh) / 2, t, f1, f1, f2, "supported")[1]
            if "out_of_scope" in web:
                raise ValueError("franja con w/t > 60")
            parts = [(start, start + web["b_mm"]), (bottom, h_out - start)]
        else:
            f2 = stress(h_out - start)
            web = a1.web_gradient(h, t, f1, f2, h_out, section.B)[1]
            edge = start + web["b1_mm"]
            parts = [(start, edge), (edge + web["ineffective_mm"], h_out - start)]
            if deduct:
                parts = without_hole(parts, top, bottom)
        area, centroid, inertia = section.properties(flange["b_mm"], flange["ds_mm"], parts)
        change, yc = abs(centroid - yc), centroid
        if change < a1.TOLERANCE:
            break
    else:
        raise ArithmeticError("el eje neutro no converge")
    sec, set_ = inertia / yc, inertia / (h_out - yc)
    mnl = min(sec * fn, set_ * fy)
    elements = {"web": {"f1_MPa": f1, "f2_MPa": f2, **web}, "flange": flange, "lip": {"f1_MPa": lip_f1, "f2_MPa": lip_f2, **lip}}
    values = {"yc_mm": yc, "Ie_mm4": inertia, "Sec_mm3": sec, "Set_mm3": set_, "Mnl_Nmm": mnl}
    return elements, {"Ae_flexure_mm2": area, **values}


def ewm_flexure(shape, dims, hole, fy, cb, kyly, ktlt):
    """F3.1, pp. 51 y 52, C en flexión sobre x: Fn de F2.1 con Fcre Sfc/Sfcnet; Mnl = Sec Fn ≤ Set Fy (F3.1-1)."""
    if shape != "C":
        return {"out_of_scope": True, "reason": "1.1.3 solo cubre almas de secciones C (p. 1-6)"}
    dh, lh, t = hole["dh_mm"], hole["Lh_mm"], dims[3]
    h = dims[0] - 2 * (t + dims[4])
    limits = [
        ("1.1.3(1): dh/h ≤ 0.7", dh / h, "<=", D("0.7"), None),
        ("1.1.3(2): h/t ≤ 200", h / t, "<=", D(200), None),
        ("1.1.3(4): distancia libre entre agujeros ≥ 457 mm", hole["s_mm"] - lh, ">=", D(457), "18"),
        ("1.1.3(8): dh > 14.3 mm", dh, ">", D("14.3"), "0.5625"),
    ]
    if hole["hole_shape"] == "circular":
        limits.append(("1.1.3(7): diámetro ≤ 152 mm", dh, "<=", D(152), "6"))
    else:
        limits += [
            ("1.1.3(5): radio de esquina ≥ 2t", hole["corner_radius_mm"], ">=", 2 * t, None),
            ("1.1.3(6): dh ≤ 63.5 mm", dh, "<=", D("63.5"), "2.5"),
            ("1.1.3(6): Lh ≤ 114 mm", lh, "<=", D(114), "4.5"),
        ]
    violation = first_violation(limits)
    if violation:
        return violation
    gross, net, average = all_sections(shape, dims, hole)
    buckling = global_flexure("C", "x", gross, average, cb, dims[0], kyly, ktlt)
    sfc, sfc_net = gross["Sx_mm3"], net["Sx_mm3"]
    fcre = buckling["Fcre_MPa"] * sfc / sfc_net
    branch, beam = chapter_f.f2_1(sfc, sfc, fy, fcre)
    fn = beam["Fn_MPa"]
    elements, result = effective_flexure(dims, dh, fn, fy, False)
    expected = {
        "dh_over_h": dh / h,
        "web_rule": "1.2.2(a)" if dh / h >= D("0.38") else "1.1.2(a)",
        "Sfc_mm3": sfc,
        "Sfcnet_mm3": sfc_net,
        "Mcre_Nmm": buckling["Mcre_Nmm"],
        "Fcre_MPa": buckling["Fcre_MPa"],
        "Fcre_Sfc_over_Sfcnet_MPa": fcre,
        "Fn_equation": branch,
        "Fn_MPa": fn,
        **elements,
        **result,
        "phi_b": PHI_B,
        "phi_Mnl_Nmm": PHI_B * result["Mnl_Nmm"],
    }
    if dh / h < D("0.38"):
        expected["hole_deducted"] = effective_flexure(dims, dh, fn, fy, True)[1]
    return expected


# --- Casos -----------------------------------------------------------------------------------------------------------

# (forma, H, B, D, t, R, θ)
SECTIONS = {
    "C100": ("C", "100", "50", "15", "1.5", "2.5", "90"),
    "C100x3": ("C", "100", "50", "15", "3", "4.5", "90"),
    "C150": ("C", "150", "50", "15", "1.5", "2.5", "90"),
    "C150x2": ("C", "150", "50", "15", "2", "3", "90"),
    "C200": ("C", "200", "65", "20", "2", "3", "90"),
    "C250": ("C", "250", "75", "25", "2.5", "3.75", "90"),
    "C300": ("C", "300", "65", "20", "2", "3", "90"),
    "Z200": ("Z", "200", "70", "20", "2", "3", "50"),
}
# (forma, dh, Lh, radio de esquina, s)
HOLES = {
    "slot38": ("slotted", "38", "102", "19", "610"),
    "slot63": ("slotted", "63.5", "114", "31.75", "610"),
    "circle18": ("circular", "18", "18", None, "610"),
    "circle30": ("circular", "30", "30", None, "610"),
    "circle38": ("circular", "38", "38", None, "610"),
    "circle50": ("circular", "50", "50", None, "610"),
    "circle72": ("circular", "72.2", "72.2", None, "610"),
    "circle75": ("circular", "75", "75", None, "610"),
    "circle100": ("circular", "100", "100", None, "610"),
    "square60": ("square", "60", "60", "8", "610"),
    "rect60": ("rectangular", "60", "110", "8", "900"),
}
DIMENSION_KEYS = ("H_mm", "B_mm", "D_mm", "t_mm", "R_mm", "theta_deg")


def optional(value):
    return None if value is None else D(value)


def geometry(name):
    shape, *values = SECTIONS[name]
    dims = tuple(map(D, values))
    return shape, dims, {"shape": shape, **dict(zip(DIMENSION_KEYS, dims, strict=True))}


def hole_inputs(name, **changes):
    hole_shape, *values = HOLES[name]
    keys = ("dh_mm", "Lh_mm", "corner_radius_mm", "s_mm")
    hole = {"hole_shape": hole_shape, **dict(zip(keys, map(optional, values), strict=True))}
    return hole | {key: D(value) for key, value in changes.items()}


SECTION_CASES = [
    ("C150", "slot38", "C con ranura estándar"),
    ("C150x2", "square60", "C con agujero cuadrado, dh/h = 0.43"),
    ("C200", "circle75", "C con agujero circular"),
    ("C200", "slot63", "C con ranura grande"),
    ("C250", "circle100", "C de 2.5 mm con agujero circular grande"),
    ("C250", "rect60", "C con agujero rectangular y s = 900 mm"),
    ("Z200", "slot38", "Z a 50° con ranura estándar"),
    ("Z200", "circle100", "Z a 50° con agujero circular grande"),
]

# (sección, agujero, Kx Lx, Ky Ly, Kt Lt, nota)
COMPRESSION_GLOBAL = [
    ("C150", "slot38", "2400", "1200", "1200", "montante con arriostramiento a media altura"),
    ("C200", "circle75", "3000", "3000", "3000", "longitudes iguales"),
    ("C250", "circle100", "6000", "2000", "3000", "tres longitudes distintas"),
    ("Z200", "slot38", "3000", "3000", "3000", "Z: el eje principal menor con Ix, Iy e Ixy promedio"),
    ("Z200", "circle100", "2000", "2000", "4500", "Z con torsión poco arriostrada"),
]
# (sección, agujero, flexión, Cb, KL del pandeo por flexión, Kt Lt, nota). KL es Ky Ly en flexión x y Kx Lx en flexión y.
FLEXURE_GLOBAL = [
    ("C200", "slot63", "x", "1", "2000", "2000", "C, eje x"),
    ("C250", "circle100", "x", "1.14", "2500", "3500", "C, eje x, longitudes distintas y Cb > 1"),
    ("Z200", "slot38", "x", "1", "2000", "2000", "Z, eje x (2.3.1.2.3-1 y la alternativa -2)"),
    ("Z200", "circle100", "x", "1.3", "2500", "2500", "Z, eje x, agujero grande"),
    ("C200", "slot63", "y_web_compressed", "1", "3000", "3000", "C, eje y, alma comprimida: Cs = +1, usa j,avg"),
    ("C200", "slot63", "y_lips_compressed", "1", "3000", "3000", "C, eje y, labios comprimidos: Cs = -1, usa j,avg"),
]

# (sección, agujero, acción, f, nota)
LOCAL_CASES = [
    ("C150", "slot38", "compression", "345", "gobierna la franja: el agujero pequeño deja una franja ancha"),
    ("C250", "circle100", "compression", "345", "agujero grande, franja más angosta"),
    ("C200", "square60", "compression", "230", "k del ala con f = 230 MPa"),
    ("Z200", "slot38", "compression", "345", "Z a 50°"),
    ("C200", "slot63", "flexure_x", "345", "franja con gradiente: psi = dh/h"),
    ("C250", "circle100", "flexure_x", "345", "agujero circular grande"),
    ("Z200", "slot38", "flexure_x", "345", "Z a 50°"),
    ("C200", "slot63", "flexure_y_web_compressed", "345", "alma y franjas en compresión uniforme; sin ala ni labio"),
]

# (sección, acción, Lh, s, Lm, nota)
DISTORTIONAL_CASES = [
    ("C200", "compression", "102", "900", None, "Lm = Lcrd: Ldh = Lcrd"),
    ("C200", "compression", "102", "610", "300", "Ldh = Lm < Lcrd; Fcrd sube con el agujero: baja más kφwg que kφwe"),
    ("C150", "compression", "300", "610", "250", "Lh > Ldh = Lm: tr = 0"),
    ("Z200", "compression", "102", "610", None, "Z a 50°"),
    ("C200", "flexure_x", "114", "610", None, "flexión sobre x"),
    ("C250", "flexure_x", "100", "400", None, "Ldh = s < Lcrd"),
    ("C150", "flexure_x", "500", "900", None, "Lh > Lcrd: tr = 0"),
    ("Z200", "flexure_x", "102", "610", "250", "Z a 50°, Ldh = Lm"),
    ("C200", "flexure_y_lips_compressed", "114", "610", None, "flexión sobre y, labios comprimidos: kφwg = 0"),
    ("C250", "flexure_y_lips_compressed", "500", "610", "450", "flexión sobre y con Lh > Ldh = Lm: tr = 0"),
]

# (Anet, Fy, Pne, Pcrl bruto, Pcrl neto, nota)
E3_2_CASES = [
    ("350.8", "345", "105000", "44800", "31500", "C150 con ranura de 38: Pcrl neto < bruto"),
    ("547", "345", "150000", "57600", "71200", "agujero grande: Pcrl neto > bruto; E3.2-1 usa el bruto"),
    ("420", "230", "118000", "150000", "147500", "rige E3.2-3 sin llegar al tope"),
    ("420", "230", "118000", "2500000", "2400000", "tope Pynet activo"),
    ("350.8", "345", "105000", "5000", "4200", "lambda_l = 5 exacto: válido"),
    ("350.8", "345", "105000", "5000", "4199", "lambda_l > 5"),
]
# (Ag, Anet, Fy, Pcrd, nota)
E4_CASES = [
    ("697", "570", "345", "180000", "C200 con ranura de 63.5"),
    ("697", "547", "345", "120000", "C200 con círculo de 75"),
    ("697", "570", "230", "2000000", "tope Pynet activo"),
    ("697", "570", "345", "9500", "lambda_d > 5"),
]
# (Sf, Zf, Sfnet, Zfnet, Fy, Mne, Mcrl bruto, Mcrl neto, αs, yc, d, nota)
F3_2_CASES = [
    ("42389", "49986", "41962", "47970", "345", "13800000", "33000000", "18500000", "1", "100", "200", "C200, ranura de 63.5"),
    ("42389", "49986", "41686", "47173", "230", "10500000", "33000000", "60000000", "1", "100", "200", "círculo de 75: Mcrl neto > bruto"),
    ("42389", "49986", "41686", "47173", "345", "16500000", "9000000000", "8000000000", "1", "100", "200", "tope My3net activo"),
    ("8455", "12355", "8117", "12069", "345", "2600000", "4500000", "3900000", "1", "46.69", "65", "eje y, labios comprimidos: βs > 1"),
    ("42389", "49986", "41962", "47970", "345", "13800000", "33000000", "550000", "1", "100", "200", "lambda_l > 5"),
]
# (Sf, Zf, Sfnet, Zfnet, Fy, Mcrd, αs, yc, d, nota)
F4_CASES = [
    ("42389", "49986", "41962", "47970", "345", "12500000", "1", "100", "200", "C200, ranura de 63.5"),
    ("42389", "49986", "41686", "47173", "345", "9000000000", "1", "100", "200", "tope My3net activo"),
    ("8455", "12355", "8117", "12069", "230", "2100000", "0", "46.69", "65", "eje y, labios comprimidos: αs = 0"),
    ("42389", "49986", "41962", "47970", "345", "580000", "1", "100", "200", "lambda_d > 5"),
]

# (sección, agujero, cambios, Fy, a, nota)
G3_CASES = [
    ("C200", "circle75", {}, "345", "600", "circular: dh-eq y Lh-eq"),
    ("C250", "circle100", {}, "230", "1000", "circular, a grande"),
    ("C150", "circle50", {}, "345", "400", "circular en alma de 1.5 mm"),
    ("C200", "slot38", {}, "345", "600", "ranura con Lh/dh = 2.68"),
    ("C200", "slot63", {}, "345", "600", "ranura grande"),
    ("C200", "square60", {}, "345", "500", "cuadrado: sin dimensiones equivalentes, alpha_vh = 1"),
    ("C250", "rect60", {}, "345", "700", "rectangular"),
    ("C200", "circle18", {}, "345", "500", "dh/h < 0.10: Vyh = Vy (G3-1)"),
    ("C200", "square60", {"dh_mm": "19", "Lh_mm": "19"}, "345", "500", "dh/h = 0.10 exacto: G3-1"),
    ("C200", "circle100", {"dh_mm": "152", "Lh_mm": "152", "s_mm": "900"}, "345", "900", "dh/h = 0.80 exacto: válido"),
    ("C100x3", "circle30", {}, "230", "400", "alma robusta: tope Vyh activo"),
    ("C200", "circle100", {"dh_mm": "153", "Lh_mm": "153", "s_mm": "900"}, "345", "900", "dh/h > 0.80"),
    ("C200", "slot63", {}, "345", "120", "Lh/a > 0.9"),
    ("C200", "slot38", {"Lh_mm": "115"}, "345", "600", "Lh/dh > 3.0"),
    ("C200", "circle75", {"s_mm": "500"}, "345", "600", "distancia libre de 425 mm < 457 mm"),
    ("C200", "square60", {"corner_radius_mm": "3.9"}, "345", "500", "radio de esquina < 2t"),
]

# (sección, agujero, cambios, sujeción, caso, Fy, N, extremo-agujero, x, nota)
G6_CASES = [
    ("C200", "slot38", {}, "unfastened", "EOF", "345", "50", "300", "250", "ranura estándar; tope Rc = 1.0 activo"),
    ("C200", "slot63", {}, "fastened", "EOF", "345", "75", "200", "50", "distancia al extremo = d exacta: válido"),
    ("C200", "circle100", {}, "unfastened", "EOF", "230", "50", "250", "20", "circular grande"),
    ("C200", "slot63", {}, "fastened", "IOF", "345", "100", "1200", "0", "agujero junto al apoyo: x = 0"),
    ("C250", "circle100", {}, "unfastened", "IOF", "345", "90", "1500", "100", "interior con agujero circular"),
    ("C250", "rect60", {}, "fastened", "IOF", "230", "80", "1500", "600", "x grande: tope Rc = 1.0 activo"),
    ("C100x3", "circle75", {}, "fastened", "EOF", "345", "50", "300", "50", "dh/h > 0.7"),
    ("C200", "slot38", {"s_mm": "500"}, "fastened", "EOF", "345", "50", "300", "50", "distancia libre < 457 mm"),
    ("C200", "slot38", {}, "fastened", "EOF", "345", "50", "199", "50", "distancia al extremo < d"),
    ("C200", "square60", {"dh_mm": "70", "Lh_mm": "70"}, "fastened", "EOF", "345", "50", "300", "50", "dh > 63.5 mm no circular"),
    ("C250", "circle100", {"dh_mm": "160", "Lh_mm": "160", "s_mm": "900"}, "fastened", "EOF", "345", "50", "300", "50", "Ø > 152 mm"),
    ("C200", "slot38", {}, "fastened", "IOF", "345", "70", "1200", "50", "interior con N < 76.2 mm"),
    ("C200", "slot38", {}, "fastened", "ETF", "345", "80", "300", "50", "two-flange: G6 no da Rc"),
    ("C200", "slot38", {}, "fastened", "EOF", "345", "80", "300", "-10", "agujero dentro del apoyo: exige rigidizador"),
]

G8_1_CASES = [("C200", "slot63", "345"), ("C250", "circle100", "230"), ("Z200", "slot38", "345"), ("Z200", "circle100", "230")]

# (sección, agujero, cambios, s_end, Fy, Kx Lx, Ky Ly, Kt Lt, nota)
EWM_COMPRESSION = [
    ("C150", "slot38", {}, "300", "345", "2400", "1200", "1200", "ranura: dos franjas con k = 0.43"),
    ("C150x2", "slot63", {}, "300", "230", "2400", "1200", "1200", "ranura grande"),
    ("C200", "slot38", {}, "254", "345", "3000", "1500", "1500", "s_end = 254 mm exacto: válido"),
    ("C250", "rect60", {}, "400", "345", "3000", "1500", "1500", "rectangular"),
    ("Z200", "slot38", {}, "300", "345", "2500", "1250", "1250", "Z a 50°: 1.1.1 no se limita a C"),
    ("C150x2", "circle50", {}, "300", "345", "2400", "1200", "1200", "circular con w/t = 70 exacto: Ec. 1.1.1-2"),
    ("C100", "circle38", {}, "300", "345", "2000", "1000", "1000", "circular, w/t = 61.3"),
    ("C100x3", "circle30", {}, "300", "230", "2000", "2000", "2000", "alma compacta: Ec. 1.1.1-1"),
    ("C200", "circle75", {}, "300", "345", "3000", "1500", "1500", "circular con w/t = 95 > 70"),
    ("C150x2", "circle75", {}, "300", "345", "2400", "1200", "1200", "circular con dh/w > 0.50"),
    ("C100", "circle38", {"s_mm": "100"}, "300", "345", "2000", "1000", "1000", "circular con s < 3dh"),
    ("C200", "slot38", {"s_mm": "600"}, "300", "345", "3000", "1500", "1500", "s < 610 mm"),
    ("C200", "slot38", {}, "200", "345", "3000", "1500", "1500", "s_end < 254 mm"),
    ("C200", "square60", {"dh_mm": "65", "Lh_mm": "65"}, "300", "345", "3000", "1500", "1500", "dh > 63.5 mm"),
    ("C100", "square60", {"dh_mm": "52", "Lh_mm": "60"}, "300", "345", "2000", "1000", "1000", "dh/wo > 0.5"),
]
# (sección, agujero, cambios, Fy, Cb, Ky Ly, Kt Lt, nota)
EWM_FLEXURE = [
    ("C200", "slot38", {}, "345", "1", "1500", "1500", "dh/h = 0.20: sin agujero"),
    ("C300", "slot63", {}, "345", "1", "1000", "1000", "dh/h = 0.22, ho/bo > 4: alma con parte inefectiva"),
    ("C200", "circle72", {}, "345", "1", "1500", "1500", "dh/h = 0.38 exacto: franja con 1.2.2(a)"),
    ("C200", "circle75", {}, "345", "1", "1000", "1000", "dh/h = 0.39"),
    ("C250", "circle100", {}, "230", "1", "1000", "1000", "dh/h = 0.42, Fn = Fy"),
    ("C150", "slot63", {}, "345", "1", "1200", "1200", "dh/h = 0.45, ranura"),
    ("C150x2", "square60", {}, "230", "1.3", "2500", "2500", "dh/h = 0.43, cuadrado"),
    ("C150", "circle75", {"dh_mm": "104", "Lh_mm": "104"}, "345", "1", "1200", "1200", "dh/h > 0.7"),
    ("C200", "circle75", {"s_mm": "500"}, "345", "1", "1500", "1500", "distancia libre < 457 mm"),
    ("C200", "rect60", {"dh_mm": "75"}, "345", "1", "1500", "1500", "no circular con dh > 63.5 mm"),
    ("C200", "circle18", {"dh_mm": "12", "Lh_mm": "12"}, "345", "1", "1500", "1500", "dh ≤ 14.3 mm"),
    ("Z200", "slot38", {}, "345", "1", "1500", "1500", "Z: 1.1.3 solo cubre secciones C"),
]


def build():
    cases = []

    def add(group, index, provision, equations, pages, inputs, expected, note):
        cases.append(case(f"{group}-{index:02}", provision, equations, pages, inputs, expected, note))

    average_equations = ["2.3.1-7", *(f"2.3.1-{n}" for n in range(9, 17))]
    for i, (name, hole_name, note) in enumerate(SECTION_CASES, 1):
        shape, dims, inputs = geometry(name)
        hole = hole_inputs(hole_name)
        gross, net, average = all_sections(shape, dims, hole)
        expected = {"gross": gross, "net": net, "average": average}
        equations = ["2.3.1-6", *average_equations, "F3.2-7", "F3.2-9", "G8.1-2"]
        pages = ["2-3", "2-4", "2-5", 53, 68]
        add("section", i, "2.3.1 (section)", equations, pages, inputs | hole, expected, note)

    for i, (name, hole_name, *lengths, note) in enumerate(COMPRESSION_GLOBAL, 1):
        shape, dims, inputs = geometry(name)
        hole = hole_inputs(hole_name)
        gross, _, average = all_sections(shape, dims, hole)
        lengths = tuple(map(D, lengths))
        expected = {"average": average, **global_compression(shape, gross, average, *lengths)}
        inputs |= hole | dict(zip(("KxLx_mm", "KyLy_mm", "KtLt_mm"), lengths, strict=True))
        own = ["2.3.1-4", "2.3.1.1.2-1"] if shape == "C" else []
        equations = ["2.3.1-1", "2.3.1-2", "2.3.1-3", *own, *average_equations, "2.3.1.1-1", "2.3.1.1.1-1"]
        add("global-P", i, "2.3.1.1", equations, ["2-3", "2-4", "2-5", "2-6"], inputs, expected, note)

    for i, (name, hole_name, bending, *values, note) in enumerate(FLEXURE_GLOBAL, 1):
        shape, dims, inputs = geometry(name)
        hole = hole_inputs(hole_name)
        gross, _, average = all_sections(shape, dims, hole)
        cb, kl, ktlt = map(D, values)
        expected = {"average": average, **global_flexure(shape, bending, gross, average, cb, dims[0], kl, ktlt)}
        length = "KyLy_mm" if bending == "x" else "KxLx_mm"
        inputs |= hole | {"bending": bending, "Cb": cb, length: kl, "KtLt_mm": ktlt}
        own = "2.3.1.2.2-1" if bending != "x" else "2.3.1.2.1-1" if shape == "C" else "2.3.1.2.3-1"
        equations = ["2.3.1-1", "2.3.1-2", "2.3.1-3", *average_equations, "2.3.1.2-1", own]
        add("global-M", i, "2.3.1.2", equations, ["2-3", "2-4", "2-5", "2-7", "2-8"], inputs, expected, note)

    for i, (name, hole_name, action, f, note) in enumerate(LOCAL_CASES, 1):
        shape, dims, inputs = geometry(name)
        hole = hole_inputs(hole_name)
        inputs |= hole | {"action": action, "f_MPa": D(f)}
        expected = local_buckling(shape, action, dims, hole["dh_mm"], D(f))
        provision = "2.3.2.1" if action == "compression" else "2.3.2.2"
        equations = [f"{provision}-1", f"{provision}-2", "Table 1.3-1", *([] if action != "flexure_x" else ["1.1.2-2", "1.2.2-2"])]
        pages = ["1-1", "1-4", "1-9", "1-10", "1-13", "2-10", "2-11"]
        add("local", i, provision, equations, pages, inputs, expected, note)

    for i, (name, action, lh, s, lm, note) in enumerate(DISTORTIONAL_CASES, 1):
        shape, dims, inputs = geometry(name)
        data = distortional_inputs(shape, action, dims)
        inputs |= {"action": action, **data, "Lh_mm": D(lh), "s_mm": D(s), "Lm_mm": optional(lm), "k_phi_N": D(0), "beta": D(1)}
        expected = distortional(shape, action, dims[3], dims[5], data, D(lh), D(s), optional(lm))
        numbers = {
            "compression": [f"2.3.3.1-{n}" for n in range(1, 8)],
            "flexure_x": ["2.3.3.1-3", "2.3.3.2-1", "2.3.3.2-2", *(f"2.3.3.2-{n}" for n in range(4, 8))],
            "flexure_y_lips_compressed": ["2.3.3.1-3", "2.3.3.2-1", "2.3.3.2-2", *(f"2.3.3.2-{n}" for n in range(8, 12))],
        }[action]
        pages = ["2-12", "2-13", "2-14", "2-15", "2-16", "2-17"]
        add("distortional", i, "2.3.3.3", ["2.3.3.3-1", "Table 2.3.3-1", *numbers], pages, inputs, expected, note)

    strengths = [
        ("E3.2", E3_2_CASES, e3_2, ["E3.2-1", "E3.2-2", "E3.2-3", "E3.2-4"], [44, 45],
         ("Anet_mm2", "Fy_MPa", "Pne_N", "Pcrl_gross_N", "Pcrl_net_N")),
        ("E4", E4_CASES, e4, ["E4-2", "E4-3", "E4-4", "E3.2-4"], [45, 46, 47], ("Ag_mm2", "Anet_mm2", "Fy_MPa", "Pcrd_N")),
        ("F3.2", F3_2_CASES, f3_2, [f"F3.2-{n}" for n in range(1, 10)], [48, 50, 51, 52, 53],
         ("Sf_mm3", "Zf_mm3", "Sfnet_mm3", "Zfnet_mm3", "Fy_MPa", "Mne_Nmm", "Mcrl_gross_Nmm", "Mcrl_net_Nmm", "alpha_s", "yc_mm",
          "d_mm")),
        ("F4", F4_CASES, f4, ["F4-2", "F4-3", "F4-4", "F3.2-7", "F3.2-8", "F3.2-9"], [48, 50, 53, 54, 55],
         ("Sf_mm3", "Zf_mm3", "Sfnet_mm3", "Zfnet_mm3", "Fy_MPa", "Mcrd_Nmm", "alpha_s", "yc_mm", "d_mm")),
    ]  # fmt: skip
    for provision, table, rule, equations, pages, keys in strengths:
        for i, (*values, note) in enumerate(table, 1):
            inputs = dict(zip(keys, map(D, values), strict=True))
            add(provision, i, provision, equations, pages, inputs, rule(*inputs.values()), note)

    for i, (name, hole_name, changes, fy, a, note) in enumerate(G3_CASES, 1):
        _, dims, _ = geometry(name)
        hole = hole_inputs(hole_name, **changes)
        web = {"h_mm": dims[0] - 2 * (dims[3] + dims[4]), "t_mm": dims[3], "bf_mm": dims[1], "Fy_MPa": D(fy)}
        inputs = {**web, **hole, "a_mm": D(a)}
        equations = [*(f"G3-{n}" for n in range(1, 11)), "G2.1-1", "G2.1-2", "G2.1-3", "G2.3-1", "G2.3-2", "G2.3-3"]
        add("G3", i, "G3", equations, [25, 56, 57, 58, 59], inputs, g3(*inputs.values()), note)

    for i, (name, hole_name, changes, support, load_case, fy, n, end, x, note) in enumerate(G6_CASES, 1):
        _, dims, _ = geometry(name)
        inputs = {"support": support, "load_case": load_case, "h_mm": dims[0] - 2 * (dims[3] + dims[4]), "t_mm": dims[3]}
        inputs |= {"Fy_MPa": D(fy), "R_mm": dims[4], "N_mm": D(n), "d_mm": dims[0], **hole_inputs(hole_name, **changes)}
        inputs |= {"end_to_hole_edge_mm": D(end), "x_mm": D(x)}
        equations = ["G5-1", "Table G5-2", "G6-1", "G6-2"]
        add("G6", i, "G6", equations, [60, 61, 62, 65], inputs, g6(*inputs.values()), note)

    for i, (name, hole_name, fy) in enumerate(G8_1_CASES, 1):
        shape, dims, inputs = geometry(name)
        hole = hole_inputs(hole_name)
        net = net_section(shape, *dims, hole["dh_mm"])
        expected = {"Cw_net_mm6": net["Cw_mm6"], "wn_max_net_mm2": net["wn_max_mm2"]}
        expected |= chapter_g.g8_1(D(fy), net["Cw_mm6"], net["wn_max_mm2"])
        note = f"{name} con {hole_name}: Cw y ωn,max de la sección neta"
        add("G8.1", i, "G8.1", ["G8.1-1", "G8.1-2"], [67, 68], inputs | hole | {"Fy_MPa": D(fy)}, expected, note)

    for i, (name, hole_name, changes, s_end, fy, *lengths, note) in enumerate(EWM_COMPRESSION, 1):
        shape, dims, inputs = geometry(name)
        hole, lengths = hole_inputs(hole_name, **changes), tuple(map(D, lengths))
        inputs |= hole | {"s_end_mm": D(s_end), "Fy_MPa": D(fy)}
        inputs |= dict(zip(("KxLx_mm", "KyLy_mm", "KtLt_mm"), lengths, strict=True))
        expected = ewm_compression(shape, dims, hole, D(s_end), D(fy), lengths)
        equations = ["E3.1-1", *(f"E2-{n}" for n in range(1, 5)), "1.1.1-1", "1.1.1-2", *(f"1.1-{n}" for n in range(1, 5))]
        equations += [*(f"1.3-{n}" for n in range(1, 12)), "Table 1.3-1"]
        pages = [43, 44, 45, "1-1", "1-2", "1-3", "1-9", "1-12", "1-13", "2-4", "2-5", "2-6"]
        add("E3.1", i, "E3.1", equations, pages, inputs, expected, note)

    for i, (name, hole_name, changes, fy, cb, kyly, ktlt, note) in enumerate(EWM_FLEXURE, 1):
        shape, dims, inputs = geometry(name)
        hole = hole_inputs(hole_name, **changes)
        inputs |= hole | {"Fy_MPa": D(fy), "Cb": D(cb), "KyLy_mm": D(kyly), "KtLt_mm": D(ktlt)}
        expected = ewm_flexure(shape, dims, hole, D(fy), D(cb), D(kyly), D(ktlt))
        equations = ["F3.1-1", *(f"F2.1-{n}" for n in range(3, 6)), *(f"1.1.2-{n}" for n in range(1, 8)), "1.2.2-1", "1.2.2-2"]
        equations += [*(f"1.3-{n}" for n in range(1, 12)), "Table 1.3-1", "2.3.1.2.1-1"]
        pages = [48, 49, 51, 52, "1-4", "1-6", "1-9", "1-10", "1-12", "1-13", "2-4", "2-5", "2-7"]
        add("F3.1", i, "F3.1", equations, pages, inputs, expected, note)
    return cases


if __name__ == "__main__":
    scope = "Miembros con agujeros en el alma: 2.3.1 (pp. 2-4 a 2-8), 2.3.2 (pp. 2-10 y 2-11), 2.3.3.3 (p. 2-17), 1.1.1 (pp. 1-2"
    scope += " y 1-3), 1.1.3 (p. 1-6), E3.1 y E3.2 (p. 45), E4 (p. 47), F3.1 (p. 52), F3.2 (p. 53), F4 (p. 55), G3 (pp. 58 y 59)"
    scope += ", G6 (p. 65) y G8.1 (p. 68)"
    write_reference("holes", scope, build())
