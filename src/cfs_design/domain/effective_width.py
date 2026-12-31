"""Effective section of the C and the Z with simple lips, AISI S100-24 Appendix 1 (milestone M7).

Compression (E3.1, p. 45): every element at the uniform stress Fn. Flexure about x (F3.1, p. 51): extreme compression fiber at Fn;
the stresses of the lip and the web are those of the effective section (1.1.2, p. 1-4; 1.2.2, p. 1-9), so the neutral axis is
found by iteration. The compression flange takes f = Fn, the stress of its extreme fiber (1.1(a), p. 1-1).
Decisions M7-1 to M7-6 in docs/chapter-appendix-1.md:
- M7-1: bending about y is not covered (1.3 needs uniform compression and 1.1.2(a)(1) is only for webs).
- OR-1: the limits of Table 1.3-1 (D/w, θ) apply only where its k is used, w/t > 0.328S (p. 1-12).
- M7-6: 1.3 (p. 1-13) refers to Section 1.1.1, which is for elements with holes; b is taken from 1.1(a).
Web holes (M9, docs/chapter-holes.md): in compression 1.1.1(a) (p. 1-3); in bending 1.1.3(a) (p. 1-6). Their limits are checked in
holes.py before calling here.
The members are symmetric (C) or point-symmetric (Z): the compression flange of the calculation is the top one.
"""
from typing import Any

from ..codes.aisi_s100_24 import appendix_1 as a1
from ..errors import IncompleteDataError, OutOfMethodScopeError, RuleNotImplementedError
from ..models import HolesInput
from ..sections import SectionProperties, section_geometry
from ..sections.effective import (
    FLANGE_BOTTOM,
    FLANGE_TOP,
    LIP_BOTTOM,
    LIP_TOP,
    WEB,
    EffectiveSection,
    Gap,
    effective_section,
    flat_ends,
)
from ..sections.geometry import Geometry

MAX_ITERATIONS = 500
TOLERANCE = 1e-12
"""Change of the neutral axis between iterations, relative to the depth H."""

Values = dict[str, Any]


def lip_is_adequate(section: SectionProperties, f: float) -> bool:
    """Is ≥ Ia at the stress f (Eqs. 1.3-8 and 1.3-10), which sets the limit of b/t in Table B4.1-1 (M7-4: f = Fy)."""
    t, el = section.dimensions["t"], section.elements
    i_a = a1.adequate_inertia(el["b_t"], a1.s_parameter(f), t)
    return a1.lip_inertia(el["d"], t, section.dimensions["lip_angle"]) >= i_a


def _check_table_1_3_1(section: SectionProperties) -> None:
    """D/w and θ for which Table 1.3-1 gives k. Only for w/t > 0.328S: below it the flange needs no stiffener and no k (OR-1)."""
    d_w, theta = section.dimensions["D"] / section.elements["b"], section.dimensions["lip_angle"]
    low, high = a1.LIP_ANGLE
    violations: list[Values] = []
    if d_w > a1.D_W_MAX:
        violations.append({"variable": "D_w", "value": d_w, "limit": a1.D_W_MAX})
    if theta > high:
        violations.append({"variable": "theta", "value": theta, "limit": high})
    if theta < low:
        violations.append({"variable": "theta", "value": theta, "minimum": low})
    if violations:
        raise OutOfMethodScopeError("the edge stiffener is outside Table 1.3-1 (p. 1-13)", details={"violations": violations})


def _plate(k: float, k_source: str, f: float, w: float, t: float) -> Values:
    """1.1(a): Fcrℓ, λ, ρ and b of a flat width w at the stress f."""
    f_crl = a1.fcrl(k, t, w)
    lam = a1.slenderness(f, f_crl)
    rho = a1.reduction(lam)
    return {"w_mm": w, "f_MPa": f, "k": k, "k_source": k_source, "Fcrl_MPa": f_crl, "lambda": lam, "rho": rho,
            "b_mm": a1.effective_width(rho, w)}


def _flange(section: SectionProperties, f: float) -> Values:
    """1.3(a): compression flange with a simple lip."""
    t, w, w_t = section.dimensions["t"], section.elements["b"], section.elements["b_t"]
    s = a1.s_parameter(f)
    i_a = a1.adequate_inertia(w_t, s, t)
    i_s = a1.lip_inertia(section.elements["d"], t, section.dimensions["lip_angle"])
    r_i = a1.inertia_ratio(i_s, i_a)
    out: Values = {"S": s, "w_t": w_t, "Ia_mm4": i_a, "Is_mm4": i_s, "RI": r_i, "stiffener_needed": i_a > 0}
    if i_a == 0:
        out |= {"w_mm": w, "f_MPa": f, "b_mm": w}
    else:
        _check_table_1_3_1(section)
        d_w = section.dimensions["D"] / w
        n = a1.lip_exponent(w_t, s)
        out |= {"D_w": d_w, "n": n, **_plate(a1.k_edge_stiffened(d_w, r_i, n), "Table 1.3-1", f, w, t)}
    b1, b2 = a1.flange_effective_parts(out["b_mm"], r_i)
    return {**out, "b1_mm": b1, "b2_mm": b2}


def _lip(section: SectionProperties, f1: float, f2: float, r_i: float) -> Values:
    """d′s of the lip by 1.2.1 (uniform) or 1.2.2(a)(1), f1 at the bend and f2 at the tip, and ds = d′s·RI (1.3)."""
    if f2 < 0:
        raise RuleNotImplementedError("lip under stress gradient with tension is not implemented", details={"element": "lip"})
    if f1 == f2:
        k, source = a1.K_UNSTIFFENED, "1.2.1"
    else:
        k, source = a1.k_unstiffened_decreasing_to_free_edge(f2 / f1), "Eq. 1.2.2-2"
    out = {"f1_MPa": f1, "f2_MPa": f2, "psi": f2 / f1, **_plate(k, source, f1, section.elements["d"], section.dimensions["t"])}
    return {**out, "ds_mm": a1.lip_reduced_width(out["b_mm"], r_i)}


def _flange_gap(segment: int, flange: Values) -> Gap:
    """b1 next to the lip, b2 next to the web (Figure 1.3-1, p. 1-13)."""
    w = flange["w_mm"]
    first, last = ("b1_mm", "b2_mm") if segment == FLANGE_TOP else ("b2_mm", "b1_mm")
    return Gap(segment, flange[first], w - flange[last])


def _lip_gap(segment: int, lip: Values) -> Gap:
    """ds measured from the bend (Figure 1.3-1): the tip is the ineffective part."""
    w, ds = lip["w_mm"], lip["ds_mm"]
    return Gap(segment, 0.0, w - ds) if segment == LIP_TOP else Gap(segment, ds, w)


def _build(section: SectionProperties, geometry: Geometry, gaps: list[Gap]) -> EffectiveSection:
    p = section.properties
    x_gross = p["xcent"] if section.shape == "C_LIPPED" else 0.0          # the Z is point-symmetric about the web midline
    return effective_section(geometry, section.dimensions["t"], p["A"], p["Ix"], x_gross, gaps)


def _geometry(section: SectionProperties) -> Geometry:
    d = section.dimensions
    return section_geometry(section.shape, d["H"], d["B"], d["D"], d["t"], d["R"], d["lip_angle"])


def _compressed_web(section: SectionProperties, fn: float, holes: HolesInput | None) -> tuple[Values, float]:
    """Uniformly compressed web and its effective width at each end: 1.1(a), or 1.1.1(a) with holes. Around a circular hole the total b is
    placed half at each end, as in Figure 1.1-1; at other holes each unstiffened strip keeps its b next to the bend (Figure 1.1.1-1)."""
    t, h = section.dimensions["t"], section.elements["h"]
    if holes is not None and holes.shape != "circular":
        strip = _plate(a1.K_UNSTIFFENED, "1.1.1", fn, (h - holes.dh) / 2, t)
        return {**strip, "hole": "noncircular", "dh_mm": holes.dh}, strip["b_mm"]
    web = _plate(a1.K_STIFFENED, "1.1", fn, h, t)
    if holes is not None:
        b = a1.effective_width_circular_hole(h, holes.dh, web["lambda"])
        web |= {"hole": "circular", "dh_mm": holes.dh, "rho": b / h, "b_mm": b}
    return web, web["b_mm"] / 2


def compression_section(section: SectionProperties, fn: float, holes: HolesInput | None = None) -> Values:
    """Ae of E3.1 at the uniform stress Fn: web by 1.1 or 1.1.1, flanges by 1.3, lips by 1.2.1 and 1.3."""
    h = section.elements["h"]
    web, end = _compressed_web(section, fn, holes)
    flange = _flange(section, fn)
    lip = _lip(section, fn, fn, flange["RI"])
    gaps = [_lip_gap(LIP_TOP, lip), _flange_gap(FLANGE_TOP, flange), Gap(WEB, end, h - end),
            _flange_gap(FLANGE_BOTTOM, flange), _lip_gap(LIP_BOTTOM, lip)]
    e = _build(section, _geometry(section), gaps)
    return {"f_MPa": fn, "Ae_mm2": e.A, "Ae_Ag": e.A / section.properties["A"], "centroid_shift_mm": e.x_shift,
            "elements": {"web": web, "flange": flange, "lip": lip}}


def _web(section: SectionProperties, f1: float, f2: float, compressed: float) -> Values:
    """1.1.2(a)(1): web with f1 in compression and f2 in tension; `compressed` is the flat depth in compression."""
    d = section.dimensions
    psi, ho_bo = abs(f2 / f1), d["H"] / d["B"]
    out = _plate(a1.k_web_compression_tension(psi), "Eq. 1.1.2-2", f1, section.elements["h"], d["t"])
    b1, b2 = a1.web_effective_parts(out["b_mm"], psi, ho_bo)
    fully = b1 + b2 >= compressed
    return {**out, "f1_MPa": f1, "f2_MPa": f2, "psi": psi, "ho_bo": ho_bo, "b1_mm": b1, "b2_mm": b2, "compressed_mm": compressed,
            "fully_effective": fully, "ineffective_mm": 0.0 if fully else compressed - b1 - b2}


def _web_strip(section: SectionProperties, f1: float, f2: float, dh: float) -> Values:
    """1.1.3(a) for dh/h ≥ 0.38: the compressed web next to the hole is an unstiffened element, 1.2.2(a), with f1 at the bend and f2 at the
    hole. What is not effective of it is removed together with the hole."""
    if f2 < 0:
        raise RuleNotImplementedError("the neutral axis of the effective section is in the compressed strip of the web, next to the hole",
                                      details={"element": "web"})
    width = (section.elements["h"] - dh) / 2
    psi = f2 / f1
    out = _plate(a1.k_unstiffened_decreasing_to_free_edge(psi), "Eq. 1.2.2-2", f1, width, section.dimensions["t"])
    return {**out, "hole": "strip", "dh_mm": dh, "f1_MPa": f1, "f2_MPa": f2, "psi": psi, "b1_mm": out["b_mm"],
            "ineffective_mm": width - out["b_mm"] + dh}


def flexure_x_section(section: SectionProperties, fn: float, holes: HolesInput | None = None) -> Values:
    """Sec and Set of F3.1 about x with the extreme compression fiber at Fn (p. 51: every effective width at Fn). A web hole with
    dh/h < 0.38 does not change them (1.1.3(a), p. 1-6; M9-4)."""
    strip_dh = holes.dh if holes is not None and holes.dh / section.elements["h"] >= a1.GRADIENT_DH_H_UNSTIFFENED else None
    geometry, top = _geometry(section), section.dimensions["H"] / 2
    flange = _flange(section, fn)
    tip, bend = flat_ends(geometry, LIP_TOP)
    web_top, web_bottom = flat_ends(geometry, WEB)
    yc = 0.0
    for iteration in range(1, MAX_ITERATIONS + 1):
        def stress(y: float, axis: float = yc) -> float:
            return fn * (y - axis) / (top - axis)

        lip = _lip(section, stress(bend[1]), stress(tip[1]), flange["RI"])
        web = _web(section, stress(web_top[1]), stress(web_bottom[1]), web_top[1] - yc) if strip_dh is None else \
            _web_strip(section, stress(web_top[1]), stress(strip_dh / 2), strip_dh)
        gaps = [_lip_gap(LIP_TOP, lip), _flange_gap(FLANGE_TOP, flange),
                Gap(WEB, web["b1_mm"], web["b1_mm"] + web["ineffective_mm"])]
        e = _build(section, geometry, gaps)
        if abs(e.yc - yc) <= TOLERANCE * 2 * top:
            return {"f_MPa": fn, "Ae_mm2": e.A, "Ixe_mm4": e.Ix, "ycg_mm": top - e.yc, "Sec_mm3": e.Ix / (top - e.yc),
                    "Set_mm3": e.Ix / (top + e.yc), "Sec_Sx": e.Ix / (top - e.yc) / section.properties["Sx"],
                    "iterations": iteration, "elements": {"web": web, "flange": flange, "lip": lip}}
        yc = e.yc
    raise IncompleteDataError("the neutral axis of the effective section did not converge", details={"iterations": MAX_ITERATIONS})
