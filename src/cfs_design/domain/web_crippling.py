"""Web crippling check, AISI S100-24 Section G5 (milestone M5). The same for DSM and EWM (M5-8). Decisions in docs/chapter-g.md.

ETABS does not say how the member is connected, so the template declares in `web_crippling` the points where a load or
reaction bears on the flange (M5-1); etabs.py reads Pw there from V2. Without that declaration a case with shear in the
web is INCOMPLETE; an empty list states that nothing bears on the unstiffened web (M5-2).
With web holes the strength of G5 is multiplied by Rc (G6, M9). Bearing stiffeners (G7) are outside the scope (M5-5).
"""
from typing import Any

from ..codes.aisi_s100_24 import web_crippling as wc
from ..errors import IncompleteDataError, OutOfMethodScopeError, ValidationError
from ..models import Check, WebCripplingInput
from . import DesignContext
from .evaluation import verdict
from .holes import check_g6

CHAPTER = "G5"
TABLES = {"C_LIPPED": (wc.TABLE_G5_2_C, "Table G5-2 (p. 62)"), "Z_LIPPED": (wc.TABLE_G5_3_Z, "Table G5-3 (p. 63)")}


def _check_end_or_interior(point: WebCripplingInput, h: float) -> None:
    """G5 (p. 61): end loading if the bearing edge is at most 1.5h from the end of the member, interior if farther."""
    is_end = point.end_distance <= wc.END_DISTANCE_LIMIT * h
    if is_end != point.load_case.startswith("E"):
        raise ValidationError(
            f"web_crippling at x = {point.x:g} mm: load_case {point.load_case} contradicts end_distance = {point.end_distance:g} mm "
            f"(G5, p. 61: end loading up to 1.5h = {wc.END_DISTANCE_LIMIT * h:.1f} mm, interior beyond)",
            details={"x_mm": point.x, "load_case": point.load_case, "end_distance_mm": point.end_distance, "h_mm": h})


def _check_limits(ctx: DesignContext, point: WebCripplingInput, row: wc.Coefficients, table: str) -> dict[str, float]:
    """Limits of the table and of its row (M5-7); every violation is listed."""
    el, t, h = ctx.section.elements, ctx.section.dimensions["t"], ctx.section.elements["h"]
    values = {"h_t": el["h_t"], "N_t": point.N / t, "N_h": point.N / h, "R_t": el["R_t"]}
    maxima = {"h_t": wc.H_T_MAX, "N_t": wc.N_T_MAX, "N_h": wc.N_H_MAX, "R_t": row.R_t_max}
    violations = [{"variable": k, "value": values[k], "limit": maxima[k]} for k in values if values[k] > maxima[k]]
    minima = {"N_mm": (point.N, wc.N_MIN)}
    if point.load_case == "ITF" and point.fastened:
        minima["end_distance_h"] = (point.end_distance / h, wc.END_DISTANCE_MIN_FASTENED_ITF)
        if ctx.section.shape == "C_LIPPED":
            minima["depth_mm"] = (ctx.section.dimensions["H"], wc.DEPTH_MIN_C_FASTENED_ITF)
    violations += [{"variable": k, "value": value, "minimum": limit} for k, (value, limit) in minima.items() if value < limit]
    if violations:
        raise OutOfMethodScopeError(f"bearing point outside the limits of {table}",
                                    details={"violations": violations, "x_mm": point.x, "decision": "M5-7"})
    return values


def web_crippling_check(ctx: DesignContext, demand: float) -> Check:
    """Design check of one bearing point for the concentrated load or reaction `demand` (kN)."""
    if ctx.member.web_crippling is None:
        raise IncompleteDataError("the points where loads or reactions bear on the flange are not declared: list them in "
                                  "web_crippling, or state [] if none bears on the unstiffened web (G1, p. 56)",
                                  details={"missing": ["web_crippling"], "decision": "M5-2"})
    assert ctx.bearing is not None, "the engine asks for this check only at a declared bearing point"
    point = ctx.bearing.point
    if ctx.bearing.Pw is None:
        raise IncompleteDataError("Pw cannot be read from ETABS at the bearing point", details={
            "x_mm": point.x, "source": ctx.bearing.source, "decision": "M5-1"})
    table, table_name = TABLES[ctx.section.shape]
    row = table[(point.fastened, point.load_case)]
    t, r, h, fy = ctx.section.dimensions["t"], ctx.section.dimensions["R"], ctx.section.elements["h"], ctx.material.Fy
    _check_end_or_interior(point, h)
    limits = _check_limits(ctx, point, row, table_name)
    p_n = wc.pn(row, t, fy, r, point.N, h) / 1e3
    result: dict[str, Any] = {
        "point": point.model_dump(exclude_none=True), "Pw_source": ctx.bearing.source, "Fy_MPa": fy, "phi_w": row.phi_w, "limits": limits,
        "coefficients": {"C": row.C, "CR": row.CR, "CN": row.CN, "Ch": row.Ch, "R_t_max": row.R_t_max, "source": table_name},
        "h_mm": h, "Pn_kN": p_n, "equation": "Eq. G5-1, θ = 90°",
    }
    if point.load_case == "EOF":
        nominal, result["overhang"] = _overhang(p_n, table[(point.fastened, "IOF")], point, t, fy, r, h)
    else:
        nominal = p_n
    if ctx.member.holes is not None:
        hole_limits, dh = check_g6(ctx, point), ctx.member.holes.dh
        assert point.hole_distance is not None, "check_g6 requires it"
        rc = wc.rc_hole(point.load_case, dh, h, point.hole_distance)
        result["hole"] = {"limits": hole_limits, "dh_mm": dh, "Rc": rc, "Pn_kN": rc * nominal,
                          "equation": "Eq. G6-1" if point.load_case == "EOF" else "Eq. G6-2"}
        nominal = rc * nominal
    return verdict("web_crippling", CHAPTER, demand, row.phi_w * nominal, result)


def _overhang(p_n: float, interior: wc.Coefficients, point: WebCripplingInput, t: float, fy: float, r: float,
              h: float) -> tuple[float, dict[str, Any]]:
    """Pnc = α Pn, not larger than the interior one-flange strength (Eqs. G5-2, G5-3, pp. 60-61). It is a permitted
    alternative to Pn, so it never lowers it. Outside the R/t limit of the interior row there is no cap to compare: α = 1."""
    alpha = wc.alpha_overhang(point.end_distance, h, t)
    if r / t > interior.R_t_max:
        alpha = 1.0
    if alpha == 1.0:
        return p_n, {"Lo_h": point.end_distance / h, "alpha": 1.0, "Pnc_kN": p_n, "equation": "Eqs. G5-2, G5-3"}
    p_interior = wc.pn(interior, t, fy, r, point.N, h) / 1e3
    nominal = max(p_n, min(alpha * p_n, p_interior))
    return nominal, {"Lo_h": point.end_distance / h, "alpha": alpha, "Pn_IOF_kN": p_interior, "Pnc_kN": nominal,
                     "capped_by_IOF": alpha * p_n > p_interior, "equation": "Eqs. G5-2, G5-3"}
