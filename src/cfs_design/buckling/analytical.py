"""Elastic critical loads of C_LIPPED and Z_LIPPED members by AISI S100-24 Appendix 2.3 (analytical).

Selection only; formulas live in codes/aisi_s100_24/appendix_2.py and appendix_1.py. Decisions
D5-D11 are in docs/chapter-appendix-2.md. Each quantity is computed independently: missing data
(lengths, Cb, Lm) or a case outside the analytical solutions blocks only that quantity.
Internal units N, mm, MPa; reported forces in kN, moments in kN·m, stresses in MPa, lengths in mm.
Each quantity also reports the intermediate values of its equations (`terms`), so that reporting/ never recalculates.

Members with web holes (M9, docs/chapter-holes.md): global buckling with the average properties of 2.3.1 (p. 2-4), local buckling of
the gross section and, in its item `net`, of the net section (2.3.2, pp. 2-10, 2-11), distortional with the reduced web thickness tr
(2.3.3.3, p. 2-17), and shear with the hole by G3 (p. 59).
"""
import math
from collections.abc import Callable
from functools import partial
from typing import Any

from ..codes.aisi_s100_24 import appendix_1 as a1
from ..codes.aisi_s100_24 import appendix_2 as a2
from ..codes.aisi_s100_24 import shear as g2
from ..errors import BLOCKING_ERRORS, IncompleteDataError, RuleNotImplementedError
from ..models import HolesInput, MemberInput
from ..sections import SectionProperties, polar_radius, principal_inertias, section_geometry
from ..sections.geometry import Line

Stress = Callable[[float, float], float]  # (x, y) -> stress, compression positive


def _blocked(fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    try:
        return fn()
    except BLOCKING_ERRORS as error:
        return {"error": error.to_dict()}


def _need(**values: float | None) -> dict[str, float]:
    missing = [k for k, v in values.items() if v is None]
    if missing:
        raise IncompleteDataError(f"elastic buckling needs {', '.join(missing)}", details={"missing": missing})
    return {k: float(v) for k, v in values.items() if v is not None}


def _average_properties(member: MemberInput, section: SectionProperties, holes: HolesInput) -> dict[str, Any]:
    """Properties of a member with holes for global buckling (2.3.1, p. 2-4): averages along the member, and Cw of the net section. For a
    single hole, s is half the unbraced length (p. 2-5): the shortest one, which gives the hole the largest weight."""
    gross, net = section.properties, section.net
    assert net is not None, "resolve_section must receive the holes of the member"
    if holes.s is not None:
        s, source = holes.s, "input"
    else:
        lengths = [v for v in (member.lengths.Lx, member.lengths.Ly, member.lengths.Lz) if v is not None]
        s, source = max(min(lengths, default=0.0) / 2, holes.length), "2.3.1: single hole, half the shortest unbraced length"
    avg = {k: a2.average_property(gross[k], net[k], s, holes.length) for k in ("A", "Ix", "Iy", "Ixy", "J", "j_asym", "xo")}
    avg["ro"] = polar_radius(math.sqrt(avg["Ix"] / avg["A"]), math.sqrt(avg["Iy"] / avg["A"]), avg["xo"])
    avg["Cw"] = net["Cw"]
    if section.shape == "Z_LIPPED":
        avg["I2"] = principal_inertias(avg["Ix"], avg["Iy"], avg["Ixy"])[1]
    return {"s_mm": s, "s_source": source, "Lh_mm": holes.length, "average": avg, "equation": "Eqs. 2.3.1-7, 2.3.1-9 to 2.3.1-16"}


class _Member:
    """Section, geometry and member data shared by the buckling quantities."""

    def __init__(self, member: MemberInput, section: SectionProperties):
        self.member, self.section = member, section
        self.p, self.dims = section.properties, section.dimensions
        self.holes, self.net = member.holes, section.net
        self.averages = None if member.holes is None else _average_properties(member, section, member.holes)
        self.g: dict[str, float] = self.p if self.averages is None else self.averages["average"]      # for global buckling
        self.t, self.H, self.B = self.dims["t"], self.dims["H"], self.dims["B"]
        self.is_c = section.shape == "C_LIPPED"
        geometry = section_geometry(section.shape, self.H, self.B, self.dims["D"], self.t, self.dims["R"], self.dims["lip_angle"])
        lines = [e for e in geometry.midline if isinstance(e, Line)]
        # top half: lip (p = tip, q = bend), flange, web; flat widths from geometry.flats
        self.elements = [("lip", lines[0], geometry.flats[0]), ("flange", lines[1], geometry.flats[1]),
                         ("web", lines[2], geometry.flats[2])]
        self.xc = self.p["xcent"] if self.is_c else 0.0   # C: web outer face at x = 0; Z: web midline at x = 0
        el = section.elements
        if self.is_c:
            self.flange = a2.flange_properties_c(el["b_mid"], el["d_mid"], self.t)
        else:
            self.flange = a2.flange_properties_z(el["b_mid"], el["d_mid"], self.t, math.radians(self.dims["lip_angle"]))
        self.junction_x = geometry.vertices[2][0]           # flange/web junction of the mid-line (Table 2.3.3-1)
        lengths, factors = member.lengths, member.factors
        self.kxlx = None if lengths.Lx is None else factors.Kx * lengths.Lx
        self.kyly = None if lengths.Ly is None else factors.Ky * lengths.Ly
        self.ktlt = None if lengths.Lz is None else factors.Kt * lengths.Lz
        self.cb = member.flexure.Cb if member.flexure else None
        self.k_phi = member.buckling.k_phi if member.buckling.k_phi is not None else 0.0
        self.lm = member.buckling.Lm

    def pt(self, ktlt: float) -> float:
        return a2.torsional_buckling_force(self.g["ro"], self.g["J"], self.g["Cw"], ktlt)

    def ld(self, lcrd: float) -> tuple[float, float, str]:
        """Ld = min(Lcrd, Lm) (2.3.3.1, 2.3.3.2; p. 2-14). With continuous rotational stiffness the definition of Lm sets
        Lm = Lcrd, even if a shorter Lm is declared (A2-1, reported). Without Lm, Lm = Lcrd: no discrete restraint
        shorter than the critical half-wavelength, the conservative case (D14, reported)."""
        if self.k_phi > 0:
            shorter = self.lm is not None and self.lm < lcrd
            return lcrd, lcrd, "2.3.3: continuous restraint, Lm = Lcrd" + ("; declared Lm not used (A2-1)" if shorter else "")
        if self.lm is None:
            return lcrd, lcrd, "D14: Lm not given, Lm = Lcrd (conservative)"
        return min(lcrd, self.lm), self.lm, "input"

    def web_thickness(self, ld: float) -> tuple[float, dict[str, float]]:
        """Web thickness for distortional buckling: tr with holes (2.3.3.3, p. 2-17), Ldh = min(Lcrd, Lm, s) = min(Ld, s); a single hole
        has no spacing. And what the result reports of it."""
        if self.holes is None:
            return self.t, {}
        l_dh = ld if self.holes.s is None else min(ld, self.holes.s)
        tr = a2.modified_web_thickness(self.t, self.holes.length, l_dh)
        return tr, {"Ldh_mm": l_dh, "Lh_mm": self.holes.length, "tr_mm": tr}


# --- global ----------------------------------------------------------------------------------------------------------

def _compression_global(m: _Member) -> dict[str, Any]:
    v = _need(KxLx=m.kxlx, KyLy=m.kyly, KtLt=m.ktlt)
    p = m.g
    modes = {"flexural_x": a2.flexural_buckling_force(p["Ix"], v["KxLx"]),
             "flexural_y": a2.flexural_buckling_force(p["Iy"], v["KyLy"])}
    terms = {"KxLx_mm": v["KxLx"], "KyLy_mm": v["KyLy"], "KtLt_mm": v["KtLt"], "Pt_kN": m.pt(v["KtLt"]) / 1e3}
    if m.is_c:
        beta = a2.beta_flexural_torsional(p["xo"], p["ro"], v["KtLt"], v["KxLx"])
        terms["beta"] = beta
        modes["flexural_torsional"] = a2.flexural_torsional_force(modes["flexural_x"], m.pt(v["KtLt"]), beta)
        equation = "2.3.1.1.1-1; 2.3.1.1.2-1"
    else:
        modes["torsional"] = m.pt(v["KtLt"])
        modes["flexural_minor_principal"] = a2.flexural_buckling_force(p["I2"], max(v["KxLx"], v["KyLy"]))
        equation = "2.3.1.1.1-1; 2.3.1.1.3"
    mode = min(modes, key=lambda k: modes[k])
    pcre = modes[mode]
    return {"value": pcre / 1e3, "stress_MPa": pcre / m.p["A"], "mode": mode, "equation": f"Eq. {equation}; 2.3.1.1-1",
            "modes_kN": {k: val / 1e3 for k, val in modes.items()}, "terms": terms}


def _flexure_global(m: _Member, axis: str, compression_at_tips: bool) -> dict[str, Any]:
    p = m.g
    if axis == "x":
        v = _need(KyLy=m.kyly, KtLt=m.ktlt, Cb=m.cb)
        p_ey, p_t = a2.flexural_buckling_force(p["Iy"], v["KyLy"]), m.pt(v["KtLt"])
        terms = {"KyLy_mm": v["KyLy"], "KtLt_mm": v["KtLt"], "Pey_kN": p_ey / 1e3, "Pt_kN": p_t / 1e3}
        if m.is_c:
            mcre, eq, sfc = a2.mcre_symmetric_axis(v["Cb"], p["ro"], p_ey, p_t), "2.3.1.2.1-1", m.p["Sx"]
        else:
            mcre, eq, sfc = a2.mcre_point_symmetric(v["Cb"], p["ro"], p_ey, p_t), "2.3.1.2.3-1", m.p["Sx"]
    else:
        if not m.is_c:
            raise RuleNotImplementedError("Mcre of the Z about the y-axis needs Appendix 2.3.1.2.5 or a numerical solution (D8)",
                                          details={"decision": "D8"})
        v = _need(KxLx=m.kxlx, KtLt=m.ktlt, Cb=m.cb)
        compression_side = 1 if compression_at_tips else -1          # +x is toward the tips
        cs = 1 if compression_side * p["xo"] > 0 else -1             # shear centre on the compression side
        p_ex = a2.flexural_buckling_force(p["Ix"], v["KxLx"])
        p_t = m.pt(v["KtLt"])
        terms = {"KxLx_mm": v["KxLx"], "KtLt_mm": v["KtLt"], "Pex_kN": p_ex / 1e3, "Pt_kN": p_t / 1e3, "Cs": cs}
        mcre, eq = a2.mcre_non_symmetric_axis(v["Cb"], p_ex, cs, p["j_asym"], p["ro"], p_t), "2.3.1.2.2-1"
        sfc = m.p["Sy_tip"] if compression_at_tips else m.p["Sy_web"]
    return {"value": mcre / 1e6, "stress_MPa": mcre / sfc, "equation": f"Eq. {eq}; 2.3.1.2-1", "Cb": v["Cb"], "terms": terms}


# --- local -----------------------------------------------------------------------------------------------------------

def _element_stress(m: _Member, kind: str, line: Line, w: float, f: Stress, f_ext: float) -> tuple[float, float, str, float] | None:
    """Local buckling stress of one element referred to the extreme compression fiber (D11), its k, the source of k and the
    extrapolation f_ext/f1 (User Note, p. 2-11); None if the element is in tension."""
    fp, fq = f(*line.p), f(*line.q)
    f1, f2 = max(fp, fq), min(fp, fq)
    if f1 <= 0:
        return None
    if kind in ("lip", "web_strip"):                   # unstiffened; q is the supported end (a bend)
        f_sup, f_free = fq, fp
        if f2 < 0:
            raise RuleNotImplementedError("lip under stress gradient with tension is not implemented",
                                          details={"element": "lip"})
        if math.isclose(f_sup, f_free, rel_tol=1e-9):
            k, eq = a1.K_UNSTIFFENED, "1.2.1"
        elif f_free < f_sup:
            k, eq = a1.k_unstiffened_decreasing_to_free_edge(f_free / f_sup), "Eq. 1.2.2-2"
        else:
            k, eq = a1.k_unstiffened_increasing_to_free_edge(f_sup / f_free), "Eq. 1.2.2-3"
    elif f2 < 0:
        k, eq = a1.k_web_compression_tension(abs(f2 / f1)), "Eq. 1.1.2-2"
    elif math.isclose(f1, f2, rel_tol=1e-9):
        k, eq = a1.K_STIFFENED, "1.1"
    else:
        k, eq = a1.k_stiffened_both_compression(f2 / f1), "Eq. 1.1.2-8"
    fcr = a2.plate_buckling_stress(k, m.t, w)
    return fcr * f_ext / f1, k, eq, f_ext / f1


def _element(m: _Member, kind: str, line: Line, w: float, f: Stress, f_ext: float) -> dict[str, dict[str, Any]]:
    r = _element_stress(m, kind, line, w, f, f_ext)
    return {} if r is None else {kind: {"Fcr_MPa": r[0], "k": r[1], "k_source": r[2], "extrapolation": r[3], "w_mm": w}}


def _smallest(elements: dict[str, dict[str, Any]], sfc_or_area: float, to_unit: float, equation: str) -> dict[str, Any]:
    governing = min(elements, key=lambda k: elements[k]["Fcr_MPa"])
    fcr = elements[governing]["Fcr_MPa"]
    return {"value": sfc_or_area * fcr / to_unit, "stress_MPa": fcr, "governing_element": governing, "equation": equation,
            "elements": elements}


def _local(m: _Member, f: Stress, f_ext: float, sfc_or_area: float, to_unit: float, equation: str,
           net: str = "") -> dict[str, Any]:
    """Pcrℓ or Mcrℓ of the gross section. With web holes the result has the load of the net section in `net`; the argument names its area
    or modulus."""
    elements: dict[str, dict[str, Any]] = {}
    for kind, line, w in m.elements:
        elements |= _element(m, kind, line, w, f, f_ext)
    out = _smallest(elements, sfc_or_area, to_unit, equation)
    if m.net is not None:
        out["net"] = _local_net(m, elements, f, f_ext, m.net[net] / sfc_or_area, sfc_or_area, to_unit)
    return out


def _local_net(m: _Member, gross: dict[str, dict[str, Any]], f: Stress, f_ext: float, ratio: float, sfc_or_area: float,
               to_unit: float) -> dict[str, Any]:
    """The web at the hole is an unstiffened strip on each side, of which the more compressed is checked. Its stress times `ratio`,
    Anet/Ag or Sfcnet/Sfc, is a stress of the gross section, and as such it is referred to the extreme fiber (Commentary 2.3.2.2,
    p. 2-43). The other elements keep their stress: the text only modifies the strips (pp. 2-10, 2-11)."""
    assert m.holes is not None
    _, web, h = m.elements[2]
    strip = Line((web.p[0], math.copysign(m.holes.dh / 2, web.p[1])), web.p)
    elements = {k: e for k, e in gross.items() if k != "web"}
    for kind, e in _element(m, "web_strip", strip, (h - m.holes.dh) / 2, f, f_ext).items():
        elements[kind] = {**e, "Fcr_MPa": e["Fcr_MPa"] * ratio, "net_ratio": ratio}
    return _smallest(elements, sfc_or_area, to_unit, "2.3.2.1, 2.3.2.2 (pp. 2-10, 2-11): elements with holes")


# --- distortional ----------------------------------------------------------------------------------------------------

def _stiffnesses(k_fe: float, k_we: float, k_phi: float, k_fg: float, k_wg: float) -> dict[str, float]:
    """Rotational stiffnesses of Eqs. 2.3.3.1-2 and 2.3.3.2-2: elastic (N·mm/mm/rad) and geometric (mm²)."""
    return {"k_phi_fe": k_fe, "k_phi_we": k_we, "k_phi": k_phi, "k_phi_fg": k_fg, "k_phi_wg": k_wg}


def _with_web(m: _Member, ld: float, stiffnesses: Callable[[float], dict[str, float]],
              fcrd: Callable[..., float]) -> tuple[dict[str, float], float, dict[str, float]]:
    """Stiffnesses and Fcrd with the thickness of the web, tr if it has holes; then also what the result reports of tr. Fcrd is not
    larger than without holes (M9-11, not in the text): tr reduces also the geometric stiffness of the web, which divides."""
    tw, reduced = m.web_thickness(ld)
    terms = stiffnesses(tw)
    stress = fcrd(*terms.values())
    if reduced:
        reduced |= {"reduced_web_MPa": stress, "without_holes_MPa": fcrd(*stiffnesses(m.t).values())}
        stress = min(stress, reduced["without_holes_MPa"])
    return terms, stress, reduced


def _compression_distortional(m: _Member) -> dict[str, Any]:
    f, t, ho = m.flange, m.t, m.H
    lcrd = a2.lcrd_compression(f, t, ho)
    ld, lm, lm_source = m.ld(lcrd)
    terms, fcrd, reduced = _with_web(m, ld, lambda tw: _stiffnesses(
        a2.k_phi_fe(f, ld), a2.k_phi_we_compression(tw, ho), m.k_phi, a2.k_phi_fg_compression(f, ld),
        a2.k_phi_wg_compression(tw, ho, ld)), a2.fcrd_compression)
    return {"value": m.p["A"] * fcrd / 1e3, "stress_MPa": fcrd, "Lcrd_mm": lcrd, "Lm_mm": lm, "Lm_source": lm_source,
            "Ld_mm": ld, **reduced, "terms": terms, "equation": "Eqs. 2.3.3.1-1 to 2.3.3.1-7; Table 2.3.3-1"}


def _flexure_x_distortional(m: _Member, f_web: tuple[float, float]) -> dict[str, Any]:
    f, t, ho = m.flange, m.t, m.H
    lcrd = a2.lcrd_flexure_perpendicular(f, t, ho)
    ld, lm, lm_source = m.ld(lcrd)
    xi_web = (f_web[0] - f_web[1]) / f_web[0]
    terms, fcrd, reduced = _with_web(m, ld, lambda tw: _stiffnesses(
        a2.k_phi_fe(f, ld), a2.k_phi_we_flexure_perpendicular(tw, ho, ld), m.k_phi, a2.k_phi_fg_flexure(f, ld),
        a2.k_phi_wg_flexure_perpendicular(tw, ho, ld, xi_web)), partial(a2.fcrd_flexure, 1.0))
    return {"value": m.p["Sx"] * fcrd / 1e6, "stress_MPa": fcrd, "Lcrd_mm": lcrd, "Lm_mm": lm, "Lm_source": lm_source,
            "Ld_mm": ld, **reduced, "xi_web": xi_web, "beta": 1.0, "terms": terms,
            "equation": "Eqs. 2.3.3.2-1 to 2.3.3.2-7, case (a); Table 2.3.3-1"}


def _flexure_y_distortional(m: _Member, compression_at_tips: bool) -> dict[str, Any]:
    if not m.is_c:
        raise RuleNotImplementedError("Mcrd of the Z about the y-axis is outside Appendix 2.3.3.2 (D8)", details={"decision": "D8"})
    if not compression_at_tips:
        raise RuleNotImplementedError("Mcrd with the web in compression is outside Appendix 2.3.3.2(b) (D8)",
                                      details={"decision": "D8"})
    f, t = m.flange, m.t
    he = a2.he_parallel(f)
    lcrd = a2.lcrd_flexure_parallel(f, t, he)
    ld, lm, lm_source = m.ld(lcrd)
    f1 = m.B - m.xc                                             # extreme compression fiber of flange and stiffener
    xi_f = (f1 - (m.junction_x - m.xc)) / f1
    psi_f = (m.junction_x - f.xhf - m.xc) / f1                  # flange centroid = junction − xhf
    terms, fcrd, reduced = _with_web(m, ld, lambda tw: _stiffnesses(
        a2.k_phi_fe(f, ld), a2.k_phi_we_flexure_parallel(tw, he, ld), m.k_phi, a2.k_phi_fg_flexure_parallel(f, ld, psi_f, xi_f),
        0.0), partial(a2.fcrd_flexure, 1.0))
    return {"value": m.p["Sy_tip"] * fcrd / 1e6, "stress_MPa": fcrd, "Lcrd_mm": lcrd, "Lm_mm": lm, "Lm_source": lm_source,
            "Ld_mm": ld, **reduced, "he_mm": he, "xi_f": xi_f, "psi_f": psi_f, "beta": 1.0, "terms": terms,
            "equation": "Eqs. 2.3.3.2-1 to 2.3.3.2-3, 2.3.3.2-8 to 2.3.3.2-11, case (b)"}


# --- shear -----------------------------------------------------------------------------------------------------------

def _shear(m: _Member) -> dict[str, Any]:
    """Vcr of the web with the restraint of the flange (2.3.4, M5-4), of the flat web alone (G2.3), and of one flange taken
    as a web (rational analysis, M5-6). No transverse web stiffeners: Lv = 0.85h."""
    h, b, t = m.section.elements["h"], m.section.elements["b"], m.t
    lv = a2.LV_H_MAX * h
    eps = a2.epsilon_flange_restraint(a2.k_phi_fe(m.flange, lv), h, t)
    kv = a2.kv_flange_restraint(eps, lv / h)
    at_hole = {} if m.holes is None else {"web_at_hole": _blocked(lambda: _shear_at_hole(m, h))}
    return {
        "web": {"value": a2.vcr_section(kv, h, t) / 1e3, "kv": kv, "epsilon": eps, "Lv_mm": lv,
                "equation": "Eqs. 2.3.4-1 to 2.3.4-8; 2.3.3.1-3",
                "flat_web_alone": {"value": g2.vcr_flat_web(h, t, g2.KV_UNREINFORCED) / 1e3, "kv": g2.KV_UNREINFORCED,
                                   "equation": "Eqs. G2.3-1 to G2.3-3"}},
        "one_flange": {"value": g2.vcr_flat_web(b, t, g2.KV_UNREINFORCED) / 1e3, "kv": g2.KV_UNREINFORCED,
                       "equation": "Eqs. G2.3-1 to G2.3-3 with h = b (rational analysis, M5-6)"},
        **at_hole,
    }


def _shear_at_hole(m: _Member, h: float) -> dict[str, Any]:
    """Vcrh of G3 (p. 59) for the web at a hole: Vcr of the flat web alone (G2.3) with the kv of Eq. G3-8, times αvh. With a row of holes
    `a` belongs to the first one and grows for the others: kv is the lesser of the first and of the limit a → ∞ (M9-9)."""
    holes = m.holes
    assert holes is not None
    if not m.is_c:
        raise RuleNotImplementedError("G3 covers the shear strength of C-section webs with holes, not of Z-sections (M9-1)",
                                      details={"decision": "M9-1"})
    if holes.end_distance is None:
        raise IncompleteDataError("G3 needs the distance from the end of the member to the first hole, holes.end_distance (p. 58)",
                                  details={"missing": ["holes.end_distance"]})
    dh, lh, a = holes.dh, holes.length, 2 * (holes.end_distance + holes.length / 2)
    if holes.shape != "rectangular":
        dh, lh = g2.equivalent_hole(dh, lh, holes.dh * (holes.length - holes.dh) + math.pi * holes.dh**2 / 4)
    first = g2.kv_hole(dh, h, a, m.B)
    kv = first if holes.single else min(first, g2.kv_hole(dh, h, math.inf, m.B))
    alpha, vcr = g2.alpha_vh(dh, lh, h), g2.vcr_flat_web(h, m.t, kv)
    return {"value": alpha * vcr / 1e3, "Vcr_kN": vcr / 1e3, "kv": kv, "kv_first_hole": first, "a_mm": a, "alpha_vh": alpha, "dh_mm": dh,
            "Lh_mm": lh, "Vyh_Vy": g2.vyh_ratio(dh, lh, h), "equation": "Eqs. G3-1 to G3-10"}


# --- assembly --------------------------------------------------------------------------------------------------------

def elastic_buckling(member: MemberInput, section: SectionProperties) -> dict[str, Any]:
    """Pcre, Pcrl, Pcrd, Mcre, Mcrl, Mcrd for each bending case, and Vcr; blocked quantities carry their error."""
    m = _Member(member, section)
    out: dict[str, Any] = {
        "source": "analytical (S100-24 Appendix 2.3)",
        "constants": {"E_MPa": a2.E, "G_MPa": a2.G, "mu": a2.MU},
        "k_phi": {"value_N_mm_per_mm_rad": m.k_phi,
                  "source": "input" if member.buckling.k_phi is not None else "2.3.3: conservatively taken as zero"},
        "beta_distortional": {"value": 1.0, "source": "Eq. 2.3.3.2-3: conservatively taken as 1.0"},
    }
    if m.averages is not None:
        out["holes"] = m.averages
    half_h = m.H / 2
    out["compression"] = {
        "global": _blocked(lambda: _compression_global(m)),
        "local": _blocked(lambda: _local(m, lambda x, y: 1.0, 1.0, m.p["A"], 1e3, "Eqs. 2.3.2.1-1, 2.3.2.1-2", "A")),
        "distortional": _blocked(lambda: _compression_distortional(m)),
    }
    web = m.elements[2][1]
    out["flexure_x"] = {
        "global": _blocked(lambda: _flexure_global(m, "x", True)),
        "local": _blocked(lambda: _local(m, lambda x, y: y, half_h, m.p["Sx"], 1e6, "Eqs. 2.3.2.2-1, 2.3.2.2-2", "Sx")),
        "distortional": _blocked(lambda: _flexure_x_distortional(m, (web.p[1], web.q[1]))),
    }
    for name, tips in (("flexure_y_tips_compression", True), ("flexure_y_web_compression", False)):
        out[name] = _flexure_y(m, tips)
    out["shear"] = _shear(m)
    return out


def _flexure_y_local(m: _Member, tips: bool) -> dict[str, Any]:
    if not m.is_c:
        raise RuleNotImplementedError("Mcrl of the Z about the y-axis is not implemented (D8)", details={"decision": "D8"})
    sign, modulus = (1.0, "Sy_tip") if tips else (-1.0, "Sy_web")

    def stress(x: float, y: float) -> float:
        return sign * (x - m.xc)

    return _local(m, stress, (m.B - m.xc) if tips else m.xc, m.p[modulus], 1e6, "Eqs. 2.3.2.2-1, 2.3.2.2-2", modulus)


def _flexure_y(m: _Member, tips: bool) -> dict[str, Any]:
    """Bending about y: C with the tips (lips) or the web in compression; the Z is outside the scope (D8)."""
    return {"global": _blocked(lambda: _flexure_global(m, "y", tips)),
            "local": _blocked(lambda: _flexure_y_local(m, tips)),
            "distortional": _blocked(lambda: _flexure_y_distortional(m, tips))}
