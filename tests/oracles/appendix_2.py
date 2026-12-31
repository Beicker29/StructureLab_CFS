"""Oráculo del Apéndice 2 de AISI S100-24, Sección 2.3: soluciones analíticas de pandeo elástico.

Global (2.3.1), local (2.3.2), Tabla 2.3.3-1, distorsional (2.3.3) y cortante (2.3.4). Miembros sin agujeros.
Las páginas del Apéndice 2 son «2-n» (índice del PDF = 204 + n).
"""

from decimal import Decimal as D

from _common import case, pi, sin_cos, text, write_reference

E = D(203000)  # MPa, p. 2-3: "29,500 ksi (203,000 MPa, or 2,070,000 kg/cm²)"
G = D(78000)  # MPa, p. 2-3: "11,300 ksi (78,000 MPa or 795,000 kg/cm²)"
MU = D("0.30")  # Símbolos, p. xxxii: "Poisson's ratio of steel = 0.30"
PI = pi()


# --- 2.3.1 Pandeo global ---------------------------------------------------------------------------------------------


def euler(inertia, effective_length):
    """Ecs. 2.3.1-1 y 2.3.1-2 (p. 2-3) y 2.3.1.1.1-1 (p. 2-5): P = π² E I/(K L)²."""
    return PI**2 * E * inertia / effective_length**2


def torsional(ro, j, cw, ktlt):
    """Ec. 2.3.1-3, p. 2-3: Pt = (1/ro²)[G J + π² E Cw/(Kt Lt)²]."""
    return (G * j + PI**2 * E * cw / ktlt**2) / ro**2


def polar_radius(a, ix, iy, xo, yo=D(0)):
    """Ec. 2.3.1-7, p. 2-4: ro = sqrt(Ix/A + Iy/A + xo² + yo²); se redondea a las cifras con que se escribe el dato."""
    return D(text((ix / a + iy / a + xo**2 + yo**2).sqrt()))


def smallest(forces):
    """Pcre = menor de las cargas; devuelve también cuál gobierna."""
    governing = min(forces, key=forces.get)
    return governing, forces[governing]


def compression_singly(ag, ix, iy, xo, ro, j, cw, kxlx, kyly, ktlt):
    """Sección 2.3.1.1.2, p. 2-6, con x como eje de simetría; Fcre = Pcre/Ag (2.3.1.1-1, p. 2-5).

    β = 1 - (xo/ro)² (Kt Lt/(Kx Lx))² (2.3.1-4, p. 2-3);
    Pcre = [(Pex + Pt) - sqrt((Pex + Pt)² - 4 β Pex Pt)]/(2β) (2.3.1.1.2-1). Rige el menor entre ella y 2.3.1.1.1.
    """
    pex, pey, pt = euler(ix, kxlx), euler(iy, kyly), torsional(ro, j, cw, ktlt)
    beta = 1 - (xo / ro) ** 2 * (ktlt / kxlx) ** 2
    total = pex + pt
    pft = (total - (total**2 - 4 * beta * pex * pt).sqrt()) / (2 * beta)
    governing, pcre = smallest({"flexural_x": pex, "flexural_y": pey, "flexural_torsional": pft})
    return {
        "Pex_N": pex,
        "Pey_N": pey,
        "Pt_N": pt,
        "beta": beta,
        "P_flexural_torsional_N": pft,
        "governing": governing,
        "Pcre_N": pcre,
        "Fcre_MPa": pcre / ag,
    }


def compression_point(ag, ix, iy, i_minor, ro, j, cw, kxlx, kyly, kl_minor, ktlt):
    """Sección 2.3.1.1.3, p. 2-6: menor de Pt y la Pcre de 2.3.1.1.1 (pp. 2-5 y 2-6), que incluye el eje principal menor.

    «For sections where the bracing directions do not align with the principal axes, Pcre shall also be checked for
    buckling about the minor principal axis using the largest unbraced length between adjacent brace locations.»
    """
    forces = {
        "flexural_x": euler(ix, kxlx),
        "flexural_y": euler(iy, kyly),
        "flexural_minor_principal": euler(i_minor, kl_minor),
        "torsional": torsional(ro, j, cw, ktlt),
    }
    governing, pcre = smallest(forces)
    return {
        "Pex_N": forces["flexural_x"],
        "Pey_N": forces["flexural_y"],
        "P_minor_N": forces["flexural_minor_principal"],
        "Pt_N": forces["torsional"],
        "governing": governing,
        "Pcre_N": pcre,
        "Fcre_MPa": pcre / ag,
    }


def bending_coefficient(m_max, m_a, m_b, m_c, free_end_unbraced):
    """Ec. 2.3.1-8, p. 2-4: Cb = 12.5 Mmax/(2.5 Mmax + 3 MA + 4 MB + 3 MC), en valor absoluto.

    Voladizo con extremo libre sin arriostrar: Cb = 1.0 (p. 2-4).
    """
    if free_end_unbraced:
        return {"Cb": D(1)}
    m_max, m_a, m_b, m_c = map(abs, (m_max, m_a, m_b, m_c))
    return {"Cb": D("12.5") * m_max / (D("2.5") * m_max + 3 * m_a + 4 * m_b + 3 * m_c)}


def moment_c_x(cb, iy, ro, j, cw, sfc, kyly, ktlt):
    """Sección 2.3.1.2.1, Ec. 2.3.1.2.1-1, p. 2-7: Mcre = Cb ro sqrt(Pey Pt); Fcre = Mcre/Sfc (2.3.1.2-1)."""
    pey, pt = euler(iy, kyly), torsional(ro, j, cw, ktlt)
    mcre = cb * ro * (pey * pt).sqrt()
    return {"Pey_N": pey, "Pt_N": pt, "Mcre_Nmm": mcre, "Fcre_MPa": mcre / sfc}


def moment_c_y(cb, ix, ro, j, cw, j_asym, compression_side, sfc, kxlx, ktlt):
    """Sección 2.3.1.2.2, Ec. 2.3.1.2.2-1, p. 2-8: Mcre = Cb Pex (Cs |j| + sqrt(j² + ro² Pt/Pex)).

    Cs = +1 si el momento comprime el lado del centro de cortante (en una C, el lado del alma) y -1 si lo tracciona.
    """
    cs = {"web": D(1), "lips": D(-1)}[compression_side]
    pex, pt = euler(ix, kxlx), torsional(ro, j, cw, ktlt)
    mcre = cb * pex * (cs * abs(j_asym) + (j_asym**2 + ro**2 * pt / pex).sqrt())
    return {"Pex_N": pex, "Pt_N": pt, "Cs": cs, "Mcre_Nmm": mcre, "Fcre_MPa": mcre / sfc}


def moment_z_x(cb, iy, ro, j, cw, d, sfc, kyly, ktlt):
    """Sección 2.3.1.2.3, p. 2-8: Mcre = (Cb ro/2) sqrt(Pey Pt) (2.3.1.2.3-1).

    Alternativa permitida: Mcre = Cb π² E d Iy/(4 (Ky Ly)²) (2.3.1.2.3-2).
    """
    pey, pt = euler(iy, kyly), torsional(ro, j, cw, ktlt)
    mcre = cb * ro / 2 * (pey * pt).sqrt()
    alternative = cb * PI**2 * E * d * iy / (4 * kyly**2)
    return {
        "Pey_N": pey,
        "Pt_N": pt,
        "Mcre_Nmm": mcre,
        "Fcre_MPa": mcre / sfc,
        "Mcre_alternative_Nmm": alternative,
        "Fcre_alternative_MPa": alternative / sfc,
    }


# --- 2.3.2 Pandeo local ----------------------------------------------------------------------------------------------


def plate_stress(k, t, w):
    """Ecs. 2.3.2.1-2 y 2.3.2.2-2, p. 2-10: Fcr = k π² E/(12 (1 - μ²)) (t/w)²."""
    return k * PI**2 * E / (12 * (1 - MU**2)) * (t / w) ** 2


def local_compression(elements, ag):
    """Sección 2.3.2.1, p. 2-10: Fcrl = menor de todos los elementos; Pcrl = Ag Fcrl (2.3.2.1-1)."""
    stresses = {name: plate_stress(item["k"], item["t_mm"], item["w_mm"]) for name, item in elements.items()}
    governing, fcrl = smallest(stresses)
    return {"Fcr_elements_MPa": stresses, "governing": governing, "Fcrl_MPa": fcrl, "Pcrl_N": ag * fcrl}


def local_flexure(elements, yc, sfc):
    """Sección 2.3.2.2, p. 2-10, y User Note, p. 2-11: Mcrl = Sfc Fcrl (2.3.2.2-1).

    Fcrl es la menor tensión de los elementos «when linearly extrapolated to the extreme compression fiber»:
    Fext = Fcr yc/y, con y la distancia del eje neutro a la fibra donde actúa la tensión de referencia del elemento.
    """
    stresses = {name: plate_stress(item["k"], item["t_mm"], item["w_mm"]) for name, item in elements.items()}
    extreme = {name: stress * yc / elements[name]["y_mm"] for name, stress in stresses.items()}
    governing, fcrl = smallest(extreme)
    return {
        "Fcr_elements_MPa": stresses,
        "Fcr_extreme_fiber_MPa": extreme,
        "governing": governing,
        "Fcrl_MPa": fcrl,
        "Mcrl_Nmm": sfc * fcrl,
    }


# --- 2.3.3 Pandeo distorsional ---------------------------------------------------------------------------------------


def flange(shape, b, d, t, theta):
    """Tabla 2.3.3-1, p. 2-12: propiedades del ala con labio simple; b y d a línea media, θ en grados.

    La columna C no contiene θ (labio a 90°). x positivo hacia la punta del ala, y positivo hacia abajo.
    """
    q = b + d
    common = {"Af_mm2": q * t, "Jf_mm4": b * t**3 / 3 + d * t**3 / 3}
    if shape == "C":
        if theta != 90:
            raise ValueError("la columna C de la Tabla 2.3.3-1 no contiene theta")
        ixf = t * (t**2 * b**2 + 4 * b * d**3 + t**2 * b * d + d**4) / (12 * q)
        iyf = t * (b**4 + 4 * d * b**3) / (12 * q)
        ixyf = t * b**2 * d**2 / (4 * q)
        xof = b**2 / (2 * q)
        xhf = -(b**2 + 2 * d * b) / (2 * q)
        yof = -(d**2) / (2 * q)
    else:
        sin, cos = sin_cos(theta)
        ixf = t * (t**2 * b**2 + 4 * b * d**3 - 4 * b * d**3 * cos**2 + t**2 * b * d + d**4 - d**4 * cos**2) / (12 * q)
        iyf = t * (b**4 + 4 * d * b**3 + 6 * d**2 * b**2 * cos + 4 * d**3 * b * cos**2 + d**4 * cos**2) / (12 * q)
        ixyf = t * b * d**2 * sin * (b + d * cos) / (4 * q)
        xof = (b**2 - d**2 * cos) / (2 * q)
        xhf = -(b**2 + 2 * d * b + d**2 * cos) / (2 * q)
        yof = -(d**2) * sin / (2 * q)
    return {
        **common,
        "Ixf_mm4": ixf,
        "Iyf_mm4": iyf,
        "Ixyf_mm4": ixyf,
        "Cwf_mm6": D(0),
        "xof_mm": xof,
        "xhf_mm": xhf,
        "yhf_mm": yof,
        "yof_mm": yof,
    }


def flange_warping(p):
    """Corchete común a 2.3.3.1-3, 2.3.3.1-7, 2.3.3.2-4 y 2.3.3.2-8: Cwf + Ixf (xof - xhf)² (1 - Ixyf²/(Ixf Iyf))."""
    return p["Cwf_mm6"] + p["Ixf_mm4"] * (p["xof_mm"] - p["xhf_mm"]) ** 2 * (1 - p["Ixyf_mm4"] ** 2 / (p["Ixf_mm4"] * p["Iyf_mm4"]))


def fourth_root(value):
    return value.sqrt().sqrt()


def elastic_flange(p, ld):
    """Ec. 2.3.3.1-3, p. 2-13: kφfe = (π/Ld)⁴ [E Cwf + E Ixf (xof - xhf)² (1 - Ixyf²/(Ixf Iyf))] + (π/Ld)² G Jf."""
    return (PI / ld) ** 4 * E * flange_warping(p) + (PI / ld) ** 2 * G * p["Jf_mm4"]


def flange_inertia(p):
    """Parte común a 2.3.3.1-5, 2.3.3.2-6 y 2.3.3.2-10: devuelve (suma sin el último término, último término de 2.3.3.1-5).

    Ixf + Iyf + Af [xhf² + yof² - 2 yof (xof - xhf)(Ixyf/Iyf)] y Af (xof - xhf)² (Ixyf/Iyf)².
    """
    lever, ratio = p["xof_mm"] - p["xhf_mm"], p["Ixyf_mm4"] / p["Iyf_mm4"]
    bracket = p["xhf_mm"] ** 2 + p["yof_mm"] ** 2 - 2 * p["yof_mm"] * lever * ratio
    return p["Ixf_mm4"] + p["Iyf_mm4"] + p["Af_mm2"] * bracket, p["Af_mm2"] * lever**2 * ratio**2


def plate_rigidity(t):
    """E t³/(12 (1 - μ²))."""
    return E * t**3 / (12 * (1 - MU**2))


def restraint_length(lcrd, lm, k_phi):
    """Lm, p. 2-14 (igual en 2.3.3.1 y 2.3.3.2): «Distance between discrete restraints that restrict distortional buckling
    (for flanges with continuous rotational stiffness provided by restraining components, Lm = Lcrd)».

    Con kφ > 0, Lm = Lcrd aunque se declare otra distancia, en Ld y en β. Sin kφ, None significa Lm = Lcrd.
    """
    return lcrd if k_phi > 0 or lm is None else lm


def distortional_compression(p, t, ho, lm, k_phi, ag):
    """Sección 2.3.3.1, pp. 2-13 y 2-14.

    Lcrd = π ho {6 (1 - μ²)/(t³ ho³) [...]}^(1/4) (2.3.3.1-7); Ld = min(Lcrd, Lm); kφwe = E t³/(12 (1 - μ²)) (2/ho) (-4);
    kφfg = (π/Ld)² {Ixf + Iyf + Af [xhf² + yof² - 2 yof (xof - xhf)(Ixyf/Iyf) + (xof - xhf)² (Ixyf/Iyf)²]} (-5);
    kφwg = (π/Ld)² t ho³/60 (-6); Fcrd = (kφfe + kφwe + kφ)/(kφfg + kφwg) (-2); Pcrd = Ag Fcrd (-1).
    Lm según restraint_length: igual a Lcrd si kφ > 0.
    """
    lcrd = PI * ho * fourth_root(6 * (1 - MU**2) / (t**3 * ho**3) * flange_warping(p))
    ld = min(lcrd, restraint_length(lcrd, lm, k_phi))
    kfe = elastic_flange(p, ld)
    kwe = plate_rigidity(t) * 2 / ho
    kfg = (PI / ld) ** 2 * sum(flange_inertia(p))
    kwg = (PI / ld) ** 2 * t * ho**3 / 60
    fcrd = (kfe + kwe + k_phi) / (kfg + kwg)
    return {
        "Lcrd_mm": lcrd,
        "Ld_mm": ld,
        "k_phi_fe_N": kfe,
        "k_phi_we_N": kwe,
        "k_phi_fg_mm2": kfg,
        "k_phi_wg_mm2": kwg,
        "Fcrd_MPa": fcrd,
        "Pcrd_N": ag * fcrd,
    }


def moment_gradient(ld, lm, ratio):
    """Ec. 2.3.3.2-3, p. 2-14: 1.0 ≤ β = 1 + 0.4 (Ld/Lm)^0.7 (1 + M1/M2)^0.7 ≤ 1.3; ratio = None usa β = 1.0 (permitido)."""
    if ratio is None:
        return {"beta": D(1)}
    uncapped = 1 + D("0.4") * (ld / lm) ** D("0.7") * (1 + ratio) ** D("0.7")
    return {"beta_uncapped": uncapped, "beta": min(max(uncapped, D(1)), D("1.3"))}


def distortional_flexure_perpendicular(p, t, ho, f1, f2, lm, ratio, k_phi, sfc):
    """Sección 2.3.3.2(a), pp. 2-14 y 2-15: flexión alrededor del eje perpendicular al alma.

    Lcrd = π ho {4 (1 - μ²)/(t³ ho³) [...] + 1/720}^(1/4) (2.3.3.2-4); con u = π ho/Ld:
    kφwe = E t³/(12 (1 - μ²)) (3/ho) [1 + (2/15) u² + (1/720) u⁴] (-5);
    kφfg = (π/Ld)² {Ixf + Iyf + Af [xhf² + yof² - 2 yof (xof - xhf)(Ixyf/Iyf)]} (-6);
    kφwg = (π/Ld)² (t ho³/240) [1110 + 810 (1 - ξweb) + 8 u² + u⁴]/[420 + 28 u² + u⁴] (-7); ξweb = (f1 - f2)/f1.
    Fcrd = β (kφfe + kφwe + kφ)/(kφfg + kφwg) (-2); Mcrd = Sfc Fcrd (-1), Sfc en la unión ala-alma comprimida.
    """
    lcrd = PI * ho * fourth_root(4 * (1 - MU**2) / (t**3 * ho**3) * flange_warping(p) + D(1) / 720)
    lm = restraint_length(lcrd, lm, k_phi)
    ld = min(lcrd, lm)
    u = PI * ho / ld
    xi = (f1 - f2) / f1
    kfe = elastic_flange(p, ld)
    kwe = plate_rigidity(t) * 3 / ho * (1 + 2 * u**2 / 15 + u**4 / 720)
    kfg = (PI / ld) ** 2 * flange_inertia(p)[0]
    kwg = (PI / ld) ** 2 * t * ho**3 / 240 * (1110 + 810 * (1 - xi) + 8 * u**2 + u**4) / (420 + 28 * u**2 + u**4)
    gradient = moment_gradient(ld, lm, ratio)
    fcrd = gradient["beta"] * (kfe + kwe + k_phi) / (kfg + kwg)
    return {
        "Lcrd_mm": lcrd,
        "Ld_mm": ld,
        "xi_web": xi,
        "k_phi_fe_N": kfe,
        "k_phi_we_N": kwe,
        "k_phi_fg_mm2": kfg,
        "k_phi_wg_mm2": kwg,
        **gradient,
        "Fcrd_MPa": fcrd,
        "Mcrd_Nmm": sfc * fcrd,
    }


def distortional_flexure_parallel(p, t, f1, f2, fcg, lm, ratio, k_phi, sfc):
    """Sección 2.3.3.2(b), pp. 2-15 y 2-16: flexión alrededor del eje paralelo al alma, «with the web in tension».

    he = 3.5 sqrt(Iyf/Af + xhf²) (2.3.3.2-11); Lcrd = π he {6 (1 - μ²)/(t³ he³) [...] + 1/120}^(1/4) (-8);
    con u = π he/Ld: kφwe = E t³/(12 (1 - μ²)) (2/he) [1 + (1/6) u² + (1/120) u⁴] (-9);
    kφfg = (π/Ld)² {Ixf + Iyf + Af [xhf² + yof² - 2 yof (xof - xhf)(Ixyf/Iyf)]} ψf + (π/Ld)² Iyf ξf (-10); kφwg = 0;
    ξf = (f1 - f2)/f1, ψf = fcg/f1. f1: fibra extrema comprimida del ala y el labio; f2: unión ala-alma.
    """
    if f2 >= 0:
        return {
            "out_of_scope": True,
            "reason": "alma no traccionada: 2.3.3.2(b) solo cubre «with the web in tension» (p. 2-15); usar 2.2",
        }
    he = D("3.5") * (p["Iyf_mm4"] / p["Af_mm2"] + p["xhf_mm"] ** 2).sqrt()
    lcrd = PI * he * fourth_root(6 * (1 - MU**2) / (t**3 * he**3) * flange_warping(p) + D(1) / 120)
    lm = restraint_length(lcrd, lm, k_phi)
    ld = min(lcrd, lm)
    u = PI * he / ld
    xi, psi = (f1 - f2) / f1, fcg / f1
    kfe = elastic_flange(p, ld)
    kwe = plate_rigidity(t) * 2 / he * (1 + u**2 / 6 + u**4 / 120)
    kfg = (PI / ld) ** 2 * (flange_inertia(p)[0] * psi + p["Iyf_mm4"] * xi)
    gradient = moment_gradient(ld, lm, ratio)
    fcrd = gradient["beta"] * (kfe + kwe + k_phi) / kfg
    return {
        "he_mm": he,
        "Lcrd_mm": lcrd,
        "Ld_mm": ld,
        "xi_f": xi,
        "psi_f": psi,
        "k_phi_fe_N": kfe,
        "k_phi_we_N": kwe,
        "k_phi_fg_mm2": kfg,
        "k_phi_wg_mm2": D(0),
        **gradient,
        "Fcrd_MPa": fcrd,
        "Mcrd_Nmm": sfc * fcrd,
    }


# --- 2.3.4 Pandeo por cortante ---------------------------------------------------------------------------------------


def shear_coefficients(ratio, epsilon):
    """Ecs. 2.3.4-2 a 2.3.4-7, p. 2-18, con r = Lv/h y φ dado por su coseno.

    C1 = (5.143ε² + 64.58ε + 108.6)/(ε² + 20.57ε + 108.6) (-4); C2 = (2.472ε² + 41.14ε + 217.2)/(mismo denominador) (-5);
    C3 = (1.5 C2 - 2/r²)/(4 C2 + C1 r²) (-6); C4 = (3/r²)/(4 C2 + C1 r²) (-7); cos φ = sqrt(C3 + sqrt(C3² + C4)) (-3);
    kv = 0.9/sin 2φ [1/(r² cos²φ) + C1 r² cos²φ + C2 (1 + 2 sin²φ)] (-2).
    """
    r2 = ratio**2
    denominator = epsilon**2 + D("20.57") * epsilon + D("108.6")
    c1 = (D("5.143") * epsilon**2 + D("64.58") * epsilon + D("108.6")) / denominator
    c2 = (D("2.472") * epsilon**2 + D("41.14") * epsilon + D("217.2")) / denominator
    c3 = (D("1.5") * c2 - 2 / r2) / (4 * c2 + c1 * r2)
    c4 = 3 / r2 / (4 * c2 + c1 * r2)
    cos2 = c3 + (c3**2 + c4).sqrt()
    sin2 = 1 - cos2
    kv = D("0.9") / (2 * (sin2 * cos2).sqrt()) * (1 / (r2 * cos2) + c1 * r2 * cos2 + c2 * (1 + 2 * sin2))
    return {"C1": c1, "C2": c2, "C3": c3, "C4": c4, "cos_phi": cos2.sqrt(), "kv": kv}


def shear_buckling(p, t, h, spacing):
    """Sección 2.3.4, pp. 2-17 y 2-18, con la restricción del ala comprimida con labio.

    Lv = menor de 0.85 h y la distancia entre rigidizadores transversales que cumplan G4 (None: no hay);
    kφfe de 2.3.3.1-3 con Ld = Lv; ε = kφfe h/(E t³/(12 (1 - μ²))) (-8); Vcr = π² E kv h t/(12 (1 - μ²)(h/t)²) (-1).
    """
    lv = D("0.85") * h if spacing is None else min(D("0.85") * h, spacing)
    kfe = elastic_flange(p, lv)
    epsilon = kfe * h / plate_rigidity(t)
    coefficients = shear_coefficients(lv / h, epsilon)
    vcr = h * t * plate_stress(coefficients["kv"], t, h)
    return {"Lv_mm": lv, "k_phi_fe_N": kfe, "epsilon": epsilon, **coefficients, "Vcr_N": vcr}


# --- Casos -----------------------------------------------------------------------------------------------------------

# Propiedades brutas de secciones de ejemplo (datos, no se verifican aquí). x: eje perpendicular al alma.
C100 = {"A": "272", "Ix": "440000", "Iy": "94000", "xo": "-42", "J": "130.6", "Cw": "210000000"}
C200 = {"A": "699", "Ix": "4200000", "Iy": "330000", "xo": "-45", "J": "932", "Cw": "2600000000"}
C250 = {"A": "1085", "Ix": "10100000", "Iy": "740000", "xo": "-49", "J": "2260", "Cw": "9000000000"}
Z200 = {"A": "698", "Ix": "4200000", "Iy": "580000", "I_minor": "220000", "xo": "0", "J": "931", "Cw": "4300000000"}
Z250 = {"A": "1070", "Ix": "9900000", "Iy": "1250000", "I_minor": "490000", "xo": "0", "J": "2230", "Cw": "14600000000"}
SECTIONS = {"C100": C100, "C200": C200, "C250": C250, "Z200": Z200, "Z250": Z250}

# (id, sección, Kx Lx, Ky Ly, Kt Lt, nota)
SINGLY_CASES = [
    ("01", "C200", "3000", "3000", "3000", "longitudes iguales"),
    ("02", "C200", "6000", "3000", "1500", "torsión arriostrada: gobierna la flexión en y"),
    ("03", "C100", "1200", "1200", "1200", "sección pequeña y corta, longitudes iguales"),
    ("04", "C250", "5000", "2500", "2500", "arriostramiento a media altura en y y en torsión"),
    ("05", "C250", "5000", "1000", "5000", "gobierna la flexotorsión con J y Cw influyentes"),
    ("06", "C200", "1500", "1500", "4000", "Kt Lt > Kx Lx: beta < 0; la ecuación sigue dando una raíz positiva"),
    ("07", "C200", "3000", "2910", "3000", "Pey 4 % mayor que la flexotorsional"),
    ("08", "C200", "3000", "3030", "3000", "Pey 4 % menor que la flexotorsional"),
    ("15", "C200", "1500", "1500", "3070", "beta cercano a 0 (la ecuación es indeterminada en beta = 0)"),
]
SINGLY_FLIPPED = "igual que 2.3.1.1-01 con xo > 0: beta depende de xo², mismo resultado"

# (id, sección, Kx Lx, Ky Ly, KL del eje principal menor, Kt Lt, nota)
POINT_CASES = [
    ("10", "Z200", "3000", "3000", "3000", "3000", "longitudes iguales: gobierna el eje principal menor"),
    ("11", "Z200", "2000", "2000", "2000", "4500", "torsión sin arriostrar: gobierna Pt"),
    ("12", "Z250", "12000", "2000", "2000", "2000", "gobierna la flexión en x"),
    ("13", "Z250", "2000", "4000", "2000", "2000", "gobierna la flexión en y"),
    ("14", "Z250", "6000", "3000", "3000", "3000", "arriostramiento a media altura; el eje principal menor sigue rigiendo"),
]

# (id, Mmax, MA, MB, MC, extremo libre sin arriostrar, nota)
CB_CASES = [
    ("01", "8000000", "8000000", "8000000", "8000000", False, "momento uniforme: Cb = 1"),
    ("02", "8000000", "6000000", "8000000", "6000000", False, "carga uniforme en apoyo simple: Cb = 1.1364"),
    ("03", "8000000", "6000000", "4000000", "2000000", False, "diagrama lineal hasta cero: Cb = 5/3"),
    ("04", "8000000", "4000000", "0", "-4000000", False, "doble curvatura: Cb = 25/11; exige valor absoluto en MC"),
    ("05", "-9000000", "-3500000", "1200000", "2900000", False, "tramo continuo con momentos de ambos signos"),
    ("06", "9000000", "1000000", "7000000", "5000000", False, "MA, MB y MC distintos: distingue los coeficientes 3, 4 y 3"),
    ("07", "8000000", "4500000", "2000000", "500000", True, "voladizo con extremo libre sin arriostrar: Cb = 1.0"),
]

# (id, sección, Cb, Sfc, Ky Ly, Kt Lt, nota)
C_X_CASES = [
    ("08", "C200", "1", "42000", "3000", "3000", "C, eje x, Cb = 1"),
    ("09", "C200", "1.6", "42000", "1500", "1500", "C, eje x, Cb > 1 y tramo corto"),
    ("10", "C250", "1.14", "80800", "2500", "5000", "C, eje x, Ky Ly distinta de Kt Lt"),
    ("11", "C100", "1", "8800", "4000", "2000", "C, eje x, domina G J en Pt"),
]

# (id, sección, Cb, j, lado comprimido, Sfc, Kx Lx, Kt Lt, nota)
C_Y_CASES = [
    ("12", "C200", "1", "98.5", "web", "19400", "3000", "3000", "C, eje y, alma comprimida: Cs = +1"),
    ("13", "C200", "1", "98.5", "lips", "7650", "3000", "3000", "C, eje y, labios comprimidos: Cs = -1"),
    ("14", "C200", "1", "-98.5", "lips", "7650", "3000", "3000", "igual que 2.3.1.2-13 con j < 0: la ecuación usa |j|"),
    ("15", "C250", "1.3", "121.4", "web", "36800", "5000", "2500", "C, eje y, Kx Lx distinta de Kt Lt"),
    ("16", "C250", "1.3", "121.4", "lips", "13500", "5000", "2500", "igual que 2.3.1.2-15 con los labios comprimidos"),
    ("17", "C100", "1", "57.2", "lips", "2900", "1200", "1200", "C pequeña, eje y"),
]

# (id, sección, Cb, d, Sfc, Ky Ly, Kt Lt, nota)
Z_X_CASES = [
    ("18", "Z200", "1", "200", "42000", "3000", "3000", "Z, eje x: mitad de la ecuación de la C"),
    ("19", "Z200", "1.67", "200", "42000", "1500", "1500", "Z, Cb > 1 y tramo corto"),
    ("20", "Z250", "1.14", "250", "79200", "3000", "6000", "Z, Ky Ly distinta de Kt Lt"),
]

WEB = {"k": "4", "t_mm": "2", "w_mm": "190"}
FLANGE = {"k": "4", "t_mm": "2", "w_mm": "50"}
LIP = {"k": "0.43", "t_mm": "2", "w_mm": "15"}
# (id, elementos, Ag, nota)
LOCAL_COMPRESSION_CASES = [
    ("01", {"web": WEB}, "699", "una sola placa, k = 4"),
    ("02", {"web": WEB, "flange": FLANGE, "lip": LIP}, "699", "gobierna el alma"),
    (
        "03",
        {
            "web": {"k": "4", "t_mm": "1.2", "w_mm": "60"},
            "flange": {"k": "2.37", "t_mm": "1.2", "w_mm": "55"},
            "lip": {"k": "0.43", "t_mm": "1.2", "w_mm": "12"},
        },
        "245",
        "gobierna el ala, k no entero",
    ),
    (
        "04",
        {
            "web": {"k": "4", "t_mm": "2.5", "w_mm": "90"},
            "flange": {"k": "3.1", "t_mm": "2.5", "w_mm": "60"},
            "lip": {"k": "0.43", "t_mm": "2.5", "w_mm": "33"},
        },
        "720",
        "gobierna el labio",
    ),
]
# (id, elementos, yc, Sfc, nota)
LOCAL_FLEXURE_CASES = [
    (
        "05",
        {"web": {"k": "23.9", "t_mm": "2", "w_mm": "190", "y_mm": "95"}},
        "100",
        "42000",
        "una sola placa, tensión de referencia fuera de la fibra extrema",
    ),
    (
        "06",
        {"flange": {"k": "4", "t_mm": "1.2", "w_mm": "44", "y_mm": "50"}},
        "50",
        "8800",
        "y = yc: sin extrapolación",
    ),
    (
        "07",
        {
            "flange": {"k": "4", "t_mm": "1.7272", "w_mm": "58.42", "y_mm": "100.7364"},
            "web": {"k": "23.9", "t_mm": "1.7272", "w_mm": "198.12", "y_mm": "99.06"},
        },
        "101.6",
        "40000",
        "ejemplo del Commentary 2.3.2.2, p. 2-42, en mm: gobierna el alma",
    ),
    (
        "08",
        {
            "flange": {"k": "3.2", "t_mm": "2", "w_mm": "71.5", "y_mm": "124"},
            "web": {"k": "24", "t_mm": "2", "w_mm": "200", "y_mm": "110"},
        },
        "125",
        "80800",
        "la placa de menor Fcr es el alma, pero al extrapolar gobierna el ala",
    ),
    (
        "09",
        {
            "lip": {"k": "0.43", "t_mm": "1.5", "w_mm": "18", "y_mm": "39.25"},
            "flange": {"k": "5.8", "t_mm": "1.5", "w_mm": "52", "y_mm": "36"},
        },
        "40",
        "5400",
        "flexión sobre el eje débil con los labios comprimidos",
    ),
]

# (id, forma, b, d, t, θ, nota)
FLANGE_CASES = [
    ("01", "C", "58", "19", "2", "90", "C 200x60x20x2 a línea media"),
    ("02", "C", "48.8", "14.4", "1.2", "90", "C 100x50x15x1.2 a línea media"),
    ("03", "C", "72.5", "18.75", "2.5", "90", "C 250x75x20x2.5 a línea media"),
    ("04", "C", "30", "28", "6", "90", "labio casi igual al ala y espesor grande: pesan los términos con t² y d⁴"),
    ("05", "Z", "58", "19", "2", "90", "Z a 90°: control contra la columna C (caso 01)"),
    ("06", "Z", "58", "19", "2", "60", "Z a 60°"),
    ("07", "Z", "58", "19", "2", "50", "Z a 50°"),
    ("08", "Z", "58", "19", "2", "45", "Z a 45°"),
    ("09", "Z", "72.6", "21.8", "2.4", "50", "otra Z a 50°"),
    ("10", "Z", "30", "28", "6", "45", "labio casi igual al ala y espesor grande, θ = 45°"),
]

F200 = ("C", "58", "19", "2", "90")
F100 = ("C", "48.8", "14.4", "1.2", "90")
F250 = ("C", "72.5", "18.75", "2.5", "90")
FZ50 = ("Z", "72.6", "21.8", "2.4", "50")
FZ60 = ("Z", "58", "19", "2", "60")
FZ45 = ("Z", "58", "19", "2", "45")
FZ90 = ("Z", "58", "19", "2", "90")

# (id, ala, ho, Lm, kφ, Ag, nota)
DISTORTIONAL_COMPRESSION_CASES = [
    ("01", F200, "200", "3000", "0", "699", "Lm > Lcrd: Ld = Lcrd"),
    ("02", F200, "200", "300", "0", "699", "Lm < Lcrd: Ld = Lm"),
    ("03", F200, "200", "3000", "900", "699", "kφ > 0 con Ld = Lcrd"),
    ("04", F200, "200", None, "900", "699", "restricción rotacional continua: Lm = Lcrd (p. 2-14); igual que 2.3.3.1-03"),
    ("05", F100, "100", "2400", "0", "272", "C pequeña"),
    ("06", F250, "250", "500", "0", "1085", "Lm < Lcrd, t = 2.5"),
    ("07", FZ50, "250", "3000", "0", "1070", "Z a 50°, Lm > Lcrd"),
    ("08", FZ45, "200", "250", "0", "698", "Z a 45°, Lm < Lcrd"),
    ("09", FZ60, "200", "3000", "450", "698", "Z a 60°, kφ > 0"),
    ("10", FZ90, "200", "3000", "0", "698", "Z a 90°"),
    ("11", F200, "200", "560", "0", "699", "Lm 5 % menor que Lcrd: Ld = Lm"),
    ("12", F200, "200", "650", "0", "699", "Lm 11 % mayor que Lcrd: Ld = Lcrd"),
    ("13", F200, "200", "300", "900", "699", "C, kφ > 0 y Lm declarada ≈ Lcrd/2: Lm = Lcrd (p. 2-14); igual que 2.3.3.1-03"),
    ("14", FZ50, "250", "350", "900", "1070", "Z a 50°, kφ > 0 y Lm declarada ≈ Lcrd/2: Lm = Lcrd (p. 2-14)"),
]

# (id, ala, ho, f1, f2, Lm, M1/M2, kφ, Sfc, nota)
PERPENDICULAR_CASES = [
    ("01", F200, "200", "345", "-345", "3000", None, "0", "42000", "C, Lm > Lcrd, beta = 1.0 permitido"),
    ("02", F200, "200", "345", "-345", "300", None, "0", "42000", "C, Lm < Lcrd: Ld = Lm"),
    ("03", F200, "200", "345", "-345", "3000", "0", "0", "42000", "beta con Ld/Lm < 1 y M1 = 0"),
    ("04", F200, "200", "345", "-345", "1500", "0.6", "0", "42000", "beta con doble curvatura, sin tope"),
    ("05", F200, "200", "345", "-345", "300", "-0.34", "0", "42000", "Ld/Lm = 1, justo antes del tope beta = 1.3"),
    ("06", F200, "200", "345", "-345", "300", "-0.33", "0", "42000", "Ld/Lm = 1, justo después del tope beta = 1.3"),
    ("07", F200, "200", "345", "-345", "300", "1", "0", "42000", "doble curvatura completa: tope beta = 1.3 activo"),
    ("08", F200, "200", "345", "-345", "300", "-1", "0", "42000", "momento uniforme: beta = 1.0"),
    ("09", F250, "250", "340", "-255", "4000", None, "1500", "80800", "f2 distinto de -f1 y kφ > 0"),
    ("10", F250, "250", "340", "-340", None, "-0.6", "1500", "80800", "kφ > 0 con Lm = Lcrd (p. 2-14): Ld/Lm = 1 en beta"),
    ("11", F100, "100", "230", "115", "2000", None, "0", "8800", "alma toda comprimida: xi_web = 0.5"),
    ("12", FZ50, "250", "380", "-380", "3000", None, "0", "79200", "Z a 50°, Lm > Lcrd"),
    ("13", FZ45, "200", "345", "-345", "250", "-0.8", "0", "42000", "Z a 45°, Lm < Lcrd"),
    ("14", FZ60, "200", "345", "-310.5", "2500", "0.4", "0", "42000", "Z a 60°, f2 distinto de -f1"),
    ("15", FZ90, "200", "345", "-345", "3000", None, "700", "42000", "Z a 90°, kφ > 0"),
    ("24", F200, "200", "345", "-345", "500", "-0.7", "0", "42000", "Lm 6 % menor que Lcrd: Ld = Lm"),
    ("25", F200, "200", "345", "-345", "580", "-0.7", "0", "42000", "Lm 9 % mayor que Lcrd: Ld = Lcrd y Ld/Lm < 1 en beta"),
    ("28", F200, "200", "345", "-345", "265", "-0.7", "900", "42000", "kφ > 0 y Lm declarada ≈ Lcrd/2: Lm = Lcrd (p. 2-14)"),
    (
        "30",
        F200,
        "200",
        "345",
        "-345",
        "1600",
        "-0.7",
        "900",
        "42000",
        "kφ > 0 y Lm declarada ≈ 3 Lcrd: Lm = Lcrd también en beta (p. 2-14)",
    ),
]

# (id, ala, f1, f2, fcg, Lm, M1/M2, kφ, Sfc, nota)
PARALLEL_CASES = [
    ("16", F200, "100", "-37.4", "48.2", "3000", None, "0", "7650", "C, Lm > Lcrd, beta = 1.0 permitido"),
    ("17", F200, "100", "-37.4", "48.2", "250", None, "0", "7650", "C, Lm < Lcrd: Ld = Lm"),
    ("18", F200, "100", "-37.4", "48.2", "3000", None, "600", "7650", "kφ > 0 con Ld = Lcrd"),
    ("19", F250, "345", "-118.7", "160.8", "2000", "0.25", "0", "13500", "beta con Ld/Lm < 1"),
    ("20", F250, "345", "-118.7", "160.8", None, "-0.7", "1500", "13500", "kφ > 0 con Lm = Lcrd (p. 2-14)"),
    ("21", F100, "230", "-121", "94.5", "300", "0.5", "0", "2900", "tope beta = 1.3 activo"),
    ("22", F100, "230", "-121", "94.5", "2400", None, "0", "2900", "C pequeña, Lm > Lcrd"),
    ("23", F200, "-100", "37.4", "-48.2", "3000", None, "0", "19400", "alma comprimida: sin ecuación en 2.3.3.2"),
    ("26", F200, "100", "-37.4", "48.2", "510", "-0.7", "0", "7650", "Lm 6 % menor que Lcrd: Ld = Lm"),
    ("27", F200, "100", "-37.4", "48.2", "600", "-0.7", "0", "7650", "Lm 11 % mayor que Lcrd: Ld = Lcrd y Ld/Lm < 1 en beta"),
    ("29", F200, "100", "-37.4", "48.2", "270", "-0.7", "600", "7650", "kφ > 0 y Lm declarada ≈ Lcrd/2: Lm = Lcrd (p. 2-14)"),
    (
        "31",
        F200,
        "100",
        "-37.4",
        "48.2",
        "1600",
        "-0.7",
        "600",
        "7650",
        "kφ > 0 y Lm declarada ≈ 3 Lcrd: Lm = Lcrd también en beta (p. 2-14)",
    ),
]

# (id, Lv/h, ε, nota): ecuaciones de kv aisladas
SHEAR_COEFFICIENT_CASES = [
    ("01", "0.85", "0", "ε = 0: C1 = 1 y C2 = 2 (alma simplemente apoyada en las alas)"),
    ("02", "0.85", "3", "restricción baja: pesan los términos constantes y lineales"),
    ("03", "0.85", "25", "restricción media: pesan los tres términos"),
    ("04", "0.85", "2000", "restricción alta: C1 tiende a 5.143 y C2 a 2.472"),
    ("05", "0.4", "25", "Lv/h menor que 0.85: C3 negativo"),
]
# (id, ala, h plana, separación de rigidizadores, nota)
SHEAR_CASES = [
    ("06", F200, "190", None, "C 200x60x20x2, R = 3: Lv = 0.85 h"),
    ("07", F100, "92.6", None, "C 100x50x15x1.2, R = 2.5"),
    ("08", F250, "237", None, "C 250x75x20x2.5, R = 4"),
    ("09", FZ50, "237.2", None, "Z a 50°, t = 2.4, R = 4"),
    ("10", FZ45, "190", None, "Z a 45°"),
    ("11", F200, "190", "120", "rigidizadores G4 a menos de 0.85 h: Lv = separación (fuera del alcance sin rigidizadores)"),
    ("12", F200, "190", "300", "rigidizadores G4 a más de 0.85 h: Lv = 0.85 h; igual que 2.3.4-06"),
]


def section_data(name):
    data = {key: D(value) for key, value in SECTIONS[name].items()}
    data["ro"] = polar_radius(data["A"], data["Ix"], data["Iy"], data["xo"])
    return data


def build_global():
    cases = []

    def add_singly(number, name, sign, lengths, note):
        s = section_data(name)
        inputs = {
            "symmetry": "single",
            "Ag_mm2": s["A"],
            "Ix_mm4": s["Ix"],
            "Iy_mm4": s["Iy"],
            "xo_mm": sign * s["xo"],
            "ro_mm": s["ro"],
            "J_mm4": s["J"],
            "Cw_mm6": s["Cw"],
            **dict(zip(("KxLx_mm", "KyLy_mm", "KtLt_mm"), map(D, lengths), strict=True)),
        }
        equations = ["2.3.1-1", "2.3.1-2", "2.3.1-3", "2.3.1-4", "2.3.1.1-1", "2.3.1.1.1-1", "2.3.1.1.2-1"]
        expected = compression_singly(*list(inputs.values())[1:])
        cases.append(case(f"2.3.1.1-{number}", "2.3.1.1", equations, ["2-3", "2-5", "2-6"], inputs, expected, note))

    for number, name, *lengths, note in SINGLY_CASES:
        add_singly(number, name, 1, lengths, note)
    add_singly("09", "C200", -1, ("3000", "3000", "3000"), SINGLY_FLIPPED)
    for number, name, kxlx, kyly, kl_minor, ktlt, note in POINT_CASES:
        s = section_data(name)
        inputs = {
            "symmetry": "point",
            "Ag_mm2": s["A"],
            "Ix_mm4": s["Ix"],
            "Iy_mm4": s["Iy"],
            "I_minor_mm4": s["I_minor"],
            "ro_mm": s["ro"],
            "J_mm4": s["J"],
            "Cw_mm6": s["Cw"],
            "KxLx_mm": D(kxlx),
            "KyLy_mm": D(kyly),
            "KL_minor_mm": D(kl_minor),
            "KtLt_mm": D(ktlt),
        }
        equations = ["2.3.1-1", "2.3.1-2", "2.3.1-3", "2.3.1.1-1", "2.3.1.1.1-1"]
        expected = compression_point(*list(inputs.values())[1:])
        cases.append(case(f"2.3.1.1-{number}", "2.3.1.1", equations, ["2-3", "2-5", "2-6"], inputs, expected, note))

    def add_flexure(number, equations, pages, inputs, expected, note):
        cases.append(case(f"2.3.1.2-{number}", "2.3.1.2", equations, pages, inputs, expected, note))

    for number, *moments, free_end, note in CB_CASES:
        inputs = {
            "kind": "Cb",
            **dict(zip(("Mmax_Nmm", "MA_Nmm", "MB_Nmm", "MC_Nmm"), map(D, moments), strict=True)),
            "free_end_unbraced": free_end,
        }
        add_flexure(number, ["2.3.1-8"], ["2-4"], inputs, bending_coefficient(*list(inputs.values())[1:]), note)
    for number, name, cb, sfc, kyly, ktlt, note in C_X_CASES:
        s = section_data(name)
        inputs = {
            "kind": "C_x",
            "Cb": D(cb),
            "Iy_mm4": s["Iy"],
            "ro_mm": s["ro"],
            "J_mm4": s["J"],
            "Cw_mm6": s["Cw"],
            "Sfc_mm3": D(sfc),
            "KyLy_mm": D(kyly),
            "KtLt_mm": D(ktlt),
        }
        equations = ["2.3.1-2", "2.3.1-3", "2.3.1.2-1", "2.3.1.2.1-1"]
        add_flexure(number, equations, ["2-3", "2-7"], inputs, moment_c_x(*list(inputs.values())[1:]), note)
    for number, name, cb, j_asym, side, sfc, kxlx, ktlt, note in C_Y_CASES:
        s = section_data(name)
        inputs = {
            "kind": "C_y",
            "Cb": D(cb),
            "Ix_mm4": s["Ix"],
            "ro_mm": s["ro"],
            "J_mm4": s["J"],
            "Cw_mm6": s["Cw"],
            "j_mm": D(j_asym),
            "compression_side": side,
            "Sfc_mm3": D(sfc),
            "KxLx_mm": D(kxlx),
            "KtLt_mm": D(ktlt),
        }
        equations = ["2.3.1-1", "2.3.1-3", "2.3.1.2-1", "2.3.1.2.2-1"]
        add_flexure(number, equations, ["2-3", "2-7", "2-8"], inputs, moment_c_y(*list(inputs.values())[1:]), note)
    for number, name, cb, d, sfc, kyly, ktlt, note in Z_X_CASES:
        s = section_data(name)
        inputs = {
            "kind": "Z_x",
            "Cb": D(cb),
            "Iy_mm4": s["Iy"],
            "ro_mm": s["ro"],
            "J_mm4": s["J"],
            "Cw_mm6": s["Cw"],
            "d_mm": D(d),
            "Sfc_mm3": D(sfc),
            "KyLy_mm": D(kyly),
            "KtLt_mm": D(ktlt),
        }
        equations = ["2.3.1-2", "2.3.1-3", "2.3.1.2-1", "2.3.1.2.3-1", "2.3.1.2.3-2"]
        add_flexure(number, equations, ["2-3", "2-7", "2-8"], inputs, moment_z_x(*list(inputs.values())[1:]), note)
    return cases


def build_local():
    cases = []
    for number, elements, *data, note in LOCAL_COMPRESSION_CASES + LOCAL_FLEXURE_CASES:
        elements = {name: {key: D(value) for key, value in item.items()} for name, item in elements.items()}
        if len(data) == 1:
            inputs = {"member": "compression", "elements": elements, "Ag_mm2": D(data[0])}
            equations, pages, expected = ["2.3.2.1-1", "2.3.2.1-2"], ["2-10"], local_compression(elements, D(data[0]))
        else:
            yc, sfc = map(D, data)
            inputs = {"member": "flexure", "elements": elements, "yc_mm": yc, "Sfc_mm3": sfc}
            equations, pages = ["2.3.2.2-1", "2.3.2.2-2"], ["2-10", "2-11"]
            expected = local_flexure(elements, yc, sfc)
        cases.append(case(f"2.3.2-{number}", "2.3.2", equations, ["xxxii", *pages], inputs, expected, note))
    return cases


def flange_inputs(shape, b, d, t, theta):
    inputs = {"shape": shape, "b_mm": D(b), "d_mm": D(d), "t_mm": D(t), "theta_deg": D(theta)}
    return inputs, flange(*inputs.values())


def optional(value):
    return None if value is None else D(value)


def build_distortional():
    cases = []
    for number, *geometry, note in FLANGE_CASES:
        inputs, expected = flange_inputs(*geometry)
        cases.append(case(f"T2.3.3-1-{number}", "Table 2.3.3-1", ["Table 2.3.3-1"], ["2-12"], inputs, expected, note))
    for number, geometry, ho, lm, k_phi, ag, note in DISTORTIONAL_COMPRESSION_CASES:
        inputs, p = flange_inputs(*geometry)
        data = {"ho_mm": D(ho), "Lm_mm": optional(lm), "k_phi_N": D(k_phi), "Ag_mm2": D(ag)}
        expected = distortional_compression(p, inputs["t_mm"], *data.values())
        equations = [f"2.3.3.1-{n}" for n in range(1, 8)]
        pages = ["xxxii", "2-3", "2-12", "2-13", "2-14"]
        cases.append(case(f"2.3.3.1-{number}", "2.3.3.1", equations, pages, {**inputs, **data}, expected, note))
    for number, geometry, ho, f1, f2, lm, ratio, k_phi, sfc, note in PERPENDICULAR_CASES:
        inputs, p = flange_inputs(*geometry)
        data = {
            "ho_mm": D(ho),
            "f1_MPa": D(f1),
            "f2_MPa": D(f2),
            "Lm_mm": optional(lm),
            "M1_over_M2": optional(ratio),
            "k_phi_N": D(k_phi),
            "Sfc_mm3": D(sfc),
        }
        expected = distortional_flexure_perpendicular(p, inputs["t_mm"], *data.values())
        equations = ["2.3.3.1-3", *(f"2.3.3.2-{n}" for n in range(1, 8))]
        pages = ["xxxii", "2-3", "2-12", "2-13", "2-14", "2-15"]
        inputs = {"axis": "perpendicular_to_web", **inputs, **data}
        cases.append(case(f"2.3.3.2-{number}", "2.3.3.2", equations, pages, inputs, expected, note))
    for number, geometry, f1, f2, fcg, lm, ratio, k_phi, sfc, note in PARALLEL_CASES:
        inputs, p = flange_inputs(*geometry)
        data = {
            "f1_MPa": D(f1),
            "f2_MPa": D(f2),
            "fcg_MPa": D(fcg),
            "Lm_mm": optional(lm),
            "M1_over_M2": optional(ratio),
            "k_phi_N": D(k_phi),
            "Sfc_mm3": D(sfc),
        }
        expected = distortional_flexure_parallel(p, inputs["t_mm"], *data.values())
        equations = ["2.3.3.1-3", *(f"2.3.3.2-{n}" for n in (1, 2, 3, 8, 9, 10, 11))]
        pages = ["xxxii", "2-3", "2-12", "2-13", "2-14", "2-15", "2-16"]
        inputs = {"axis": "parallel_to_web", **inputs, **data}
        cases.append(case(f"2.3.3.2-{number}", "2.3.3.2", equations, pages, inputs, expected, note))
    return cases


def build_shear():
    cases = []
    for number, ratio, epsilon, note in SHEAR_COEFFICIENT_CASES:
        inputs = {"kind": "coefficients", "Lv_over_h": D(ratio), "epsilon": D(epsilon)}
        equations = [f"2.3.4-{n}" for n in range(2, 8)]
        expected = shear_coefficients(D(ratio), D(epsilon))
        cases.append(case(f"2.3.4-{number}", "2.3.4", equations, ["2-18"], inputs, expected, note))
    for number, geometry, h, spacing, note in SHEAR_CASES:
        inputs, p = flange_inputs(*geometry)
        data = {"h_mm": D(h), "transverse_stiffener_spacing_mm": optional(spacing)}
        equations = ["2.3.3.1-3", *(f"2.3.4-{n}" for n in range(1, 9))]
        pages = ["xxxii", "2-3", "2-12", "2-13", "2-17", "2-18"]
        inputs = {"kind": "web_with_flange_restraint", **inputs, **data}
        expected = shear_buckling(p, inputs["t_mm"], *data.values())
        cases.append(case(f"2.3.4-{number}", "2.3.4", equations, pages, inputs, expected, note))
    return cases


if __name__ == "__main__":
    sections = "Apéndice 2: 2.3.1 (pp. 2-3 a 2-8), 2.3.2 (pp. 2-10 y 2-11), 2.3.3 (pp. 2-12 a 2-16) y 2.3.4 (pp. 2-17 y 2-18)"
    write_reference("appendix_2", sections, build_global() + build_local() + build_distortional() + build_shear())
