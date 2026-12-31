"""Limits within which the provisions for web holes apply (milestone M9). Decisions in docs/chapter-holes.md.

M9-2: the member has one line of equal holes, centred at mid-depth of the web and without edge stiffeners (models.HolesInput), so the
condition "centered at mid-depth of web" of G3(e) and G6(c) always holds. Outside a limit the check is OUT_OF_METHOD_SCOPE.
Appendix 2 (global, local and distortional buckling) sets no limits on the size of the hole. The position of the holes along the member
is not known: 1.1.1, 1.1.3 and G3 are applied at every station (M9-3).
"""
from typing import Any

from ..codes.aisi_s100_24 import appendix_1 as a1
from ..codes.aisi_s100_24 import shear as g3
from ..codes.aisi_s100_24 import web_crippling as wc
from ..errors import IncompleteDataError, OutOfMethodScopeError, RuleNotImplementedError
from ..models import HolesInput, WebCripplingInput
from . import DesignContext

TOLERANCE = 1e-9
"""Relative tolerance of the comparisons: 114.3/38.1 must count as 3."""

Limits = dict[str, tuple[float, float | None, float | None]]          # variable -> (value, minimum, maximum)
Checked = dict[str, dict[str, float]]                                 # variable -> value, with its `minimum` and its `limit` (maximum)


def _require(limits: Limits, provision: str) -> Checked:
    """The values with their limits; raises OutOfMethodScopeError with every violated one."""
    violations: list[dict[str, Any]] = []
    checked: Checked = {}
    for variable, (value, minimum, maximum) in limits.items():
        checked[variable] = {"value": value} | ({} if minimum is None else {"minimum": minimum}) | (
            {} if maximum is None else {"limit": maximum})
        if maximum is not None and value > maximum * (1 + TOLERANCE):
            violations.append({"variable": variable, "value": value, "limit": maximum})
        elif minimum is not None and value < minimum * (1 - TOLERANCE):
            violations.append({"variable": variable, "value": value, "minimum": minimum})
    if violations:
        raise OutOfMethodScopeError(f"web hole outside the limits of {provision}", details={"violations": violations, "decision": "M9-2"})
    return checked


def _spacing_and_radius(holes: HolesInput, t: float) -> Limits:
    """Clear distance between holes and corner radius, the same in G3(f), (h) and G6(d), (f)."""
    out: Limits = {}
    if holes.s is not None:
        out["hole_clear_mm"] = (holes.s - holes.length, g3.HOLE_CLEAR_MIN, None)
    if holes.shape != "circular":
        radius = holes.dh / 2 if holes.shape == "slotted" else holes.corner_radius
        if radius is None:
            raise IncompleteDataError("the corner radius of the rectangular holes is needed: holes.corner_radius",
                                      details={"missing": ["holes.corner_radius"]})
        out["hole_radius_t"] = (radius / t, g3.HOLE_RADIUS_T_MIN, None)
    return out


def check_g3(ctx: DesignContext, a: float) -> Checked:
    """Limits of G3 (p. 58) for a web without transverse stiffeners; `a` in mm, of the first hole. The Z has no critical load at the hole
    (buckling/analytical.py), so it does not get here."""
    holes, h = ctx.member.holes, ctx.section.elements["h"]
    assert holes is not None
    return _require({"dh_h": (holes.dh / h, None, g3.DH_H_MAX), "Lh_a": (holes.length / a, None, g3.LH_A_MAX),
                     "Lh_dh": (holes.length / holes.dh, g3.LH_DH_MIN, g3.LH_DH_MAX),
                     **_spacing_and_radius(holes, ctx.section.dimensions["t"])}, "G3 (p. 58)")


def _end_distance(holes: HolesInput) -> float:
    if holes.end_distance is None:
        raise IncompleteDataError("the distance from the end of the member to the first hole is needed: holes.end_distance",
                                  details={"missing": ["holes.end_distance"]})
    return holes.end_distance


def _size(holes: HolesInput, minimum: float, dh_max: float, lh_max: float, diameter_max: float) -> Limits:
    if holes.shape == "circular":
        return {"dh_mm": (holes.dh, minimum, diameter_max)}
    return {"dh_mm": (holes.dh, minimum, dh_max), "Lh_mm": (holes.length, None, lh_max)}


def check_1_1_1(ctx: DesignContext, holes: HolesInput) -> Checked:
    """Limits of Appendix 1.1.1(a) (p. 1-3) for a uniformly compressed web with holes."""
    el, dh, h = ctx.section.elements, holes.dh, ctx.section.elements["h"]
    if holes.shape == "circular":
        limits: Limits = {"dh_h": (dh / h, None, a1.CIRCULAR_DH_W_MAX), "w_t": (el["w_t"], None, a1.CIRCULAR_W_T_MAX)}
        if holes.s is not None:
            limits["hole_s_mm"] = (holes.s, max(a1.CIRCULAR_S_W_MIN * h, a1.CIRCULAR_S_DH_MIN * dh), None)
        return _require(limits, "1.1.1 (p. 1-3)")
    limits = {"hole_end_mm": (_end_distance(holes), a1.NONCIRCULAR_END_MIN, None), "dh_mm": (dh, None, a1.NONCIRCULAR_DH_MAX),
              "Lh_mm": (holes.length, None, a1.NONCIRCULAR_LH_MAX),
              "dh_H": (dh / ctx.section.dimensions["H"], None, a1.NONCIRCULAR_DH_WO_MAX)}
    if holes.s is not None:
        limits["hole_s_mm"] = (holes.s, a1.NONCIRCULAR_S_MIN, None)
    return _require(limits, "1.1.1 (p. 1-3)")


def check_1_1_3(ctx: DesignContext, holes: HolesInput) -> Checked:
    """Limits of Appendix 1.1.3 (p. 1-6) for the web of a C under stress gradient."""
    if ctx.section.shape != "C_LIPPED":
        raise RuleNotImplementedError("Appendix 1.1.3 covers C-section webs with holes, not Z-sections: no bending by the Effective Width "
                                      "Method (M9-1)", details={"decision": "M9-1"})
    el = ctx.section.elements
    return _require({"dh_h": (holes.dh / el["h"], None, a1.GRADIENT_DH_H_MAX), "h_t": (el["h_t"], None, a1.GRADIENT_H_T_MAX),
                     **_spacing_and_radius(holes, ctx.section.dimensions["t"]),
                     **_size(holes, a1.GRADIENT_DH_MIN, a1.GRADIENT_DH_MAX, a1.GRADIENT_LH_MAX, a1.GRADIENT_DIAMETER_MAX)},
                    "1.1.3 (p. 1-6)")


def check_g6(ctx: DesignContext, point: WebCripplingInput) -> Checked:
    """Limits of G6 (p. 65) at a bearing point. A hole within the bearing length requires a bearing stiffener (G7, not covered)."""
    holes = ctx.member.holes
    assert holes is not None
    if ctx.section.shape != "C_LIPPED":
        raise RuleNotImplementedError("G6 covers C-section webs with holes, not Z-sections (M9-1)", details={"decision": "M9-1"})
    if point.load_case not in wc.G6_N_MIN:
        raise RuleNotImplementedError("G6 (p. 65) only covers one-flange loading: no reduction factor for two-flange loading",
                                      details={"x_mm": point.x, "load_case": point.load_case, "decision": "M9-1"})
    if point.hole_distance is None:
        raise IncompleteDataError("G6 needs the distance from the bearing edge to the nearest hole: web_crippling.hole_distance",
                                  details={"missing": ["web_crippling.hole_distance"], "x_mm": point.x})
    if point.hole_distance < 0:
        raise RuleNotImplementedError("a web hole within the bearing length requires a bearing stiffener (G6, p. 65), and G7 is outside "
                                      "the scope (M5-5)", details={"x_mm": point.x, "decision": "M5-5"})
    el, dims = ctx.section.elements, ctx.section.dimensions
    return _require({"dh_h": (holes.dh / el["h"], None, wc.G6_DH_H_MAX), "h_t": (el["h_t"], None, wc.G6_H_T_MAX),
                     "hole_end_mm": (_end_distance(holes), dims["H"], None), **_spacing_and_radius(holes, dims["t"]),
                     **_size(holes, wc.G6_DH_MIN, wc.G6_DH_MAX, wc.G6_LH_MAX, wc.G6_DIAMETER_MAX),
                     "N_mm": (point.N, wc.G6_N_MIN[point.load_case], None)}, "G6 (p. 65)")
