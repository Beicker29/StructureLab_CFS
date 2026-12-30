"""Shear checks, AISI S100-24 Section G2 (milestone M5). The same for DSM and EWM (M5-8). Decisions in docs/chapter-g.md.

- shear_y (V2, plane of the web): G2.1 with the Vcr of the full cross-section (Appendix 2.3.4, M5-4), φv = 0.90.
- shear_x (V3, plane of the flanges): G1 (p. 56) covers only shear in the plane of the web. By decision M5-6 it is a
  rational engineering analysis (A1.2.6(c), p. 2): the two flanges act as webs of flat depth b in the equations of G2.1,
  with kv = 5.34 of G2.3 and φ = 0.80; the lips add no strength.
Elastic critical forces come from buckling/. Transverse stiffeners (G2.2) and holes (G3) are outside the scope (M5-5).
"""
from typing import Any

from ..codes.aisi_s100_24 import shear as g
from ..errors import IncompleteDataError
from ..models import Check, Status
from . import DesignContext, applicability

CHAPTER = "G2"
RATIONAL_NOTE = ("rational engineering analysis (A1.2.6(c), p. 2; M5-6): G1 covers only shear in the plane of the web; the two "
                 "flanges act as webs, kv = 5.34 assumes that the lip supports the edge of the flange, and the lips add no strength")


def _critical(ctx: DesignContext, part: str) -> dict[str, Any]:
    if "error" in ctx.buckling:
        raise IncompleteDataError("elastic buckling is not available", details={"buckling": ctx.buckling["error"]})
    item: dict[str, Any] = ctx.buckling["shear"][part]
    return item


def _strength(width: float, t: float, fy: float, vcr_kn: float) -> dict[str, float]:
    """G2.1 for one flat element, in kN."""
    v_y = g.vy(width, t, fy) / 1e3
    lam = g.lambda_v(v_y, vcr_kn)
    return {"Vy_kN": v_y, "Vcr_kN": vcr_kn, "lambda_v": lam, "Vn_kN": g.vn(v_y, lam)}


def _check(check: str, demand: float, phi: float, v_n: float, result: dict[str, Any]) -> Check:
    capacity = phi * v_n
    ratio = demand / capacity
    return Check(check=check, chapter=CHAPTER, demand=demand, status=Status.PASS if ratio <= 1 else Status.FAIL,
                 capacity=capacity, ratio=ratio, result=result)


def shear_y_check(ctx: DesignContext, demand: float) -> Check:
    """Shear in the plane of the web, `demand` in kN."""
    el, t, fy = ctx.section.elements, ctx.section.dimensions["t"], ctx.material.Fy
    limits = applicability.check_dsm({"shear_y"}, el, fy)
    web = _critical(ctx, "web")
    strength = _strength(el["h"], t, fy, web["value"])
    flat = _strength(el["h"], t, fy, web["flat_web_alone"]["value"])
    result = {"Fy_MPa": fy, "phi_v": g.PHI_V, "B4_1": limits, "h_mm": el["h"], "kv": web["kv"], **strength,
              "equation": "Eqs. G2.1-1 to G2.1-3; Vcr by 2.3.4",
              "flat_web_alone": {"kv": web["flat_web_alone"]["kv"], **flat, "phi_Vn_kN": g.PHI_V * flat["Vn_kN"],
                                 "note": "for comparison (M5-4): Vcr of G2.3, flat web alone"}}
    return _check("shear_y", demand, g.PHI_V, strength["Vn_kN"], result)


def shear_x_check(ctx: DesignContext, demand: float) -> Check:
    """Shear in the plane of the flanges, `demand` in kN (M5-6)."""
    el, t, fy = ctx.section.elements, ctx.section.dimensions["t"], ctx.material.Fy
    limits = applicability.check_dsm({"shear_x"}, el, fy)
    flange = _critical(ctx, "one_flange")
    one = _strength(el["b"], t, fy, flange["value"])
    result = {"Fy_MPa": fy, "phi": g.PHI_RATIONAL_MEMBER, "B4_1": limits, "b_mm": el["b"], "kv": flange["kv"], "one_flange": one,
              "Vn_kN": 2 * one["Vn_kN"], "equation": "2 × Eq. G2.1-1 with h = b", "basis": RATIONAL_NOTE}
    return _check("shear_x", demand, g.PHI_RATIONAL_MEMBER, 2 * one["Vn_kN"], result)
