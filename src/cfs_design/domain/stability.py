"""Required moments of a case with axial compression and bending, AISI S100-24 C1 (pp. 30-35), decision M6-1.

ETABS does not export which analysis produced its forces, so the template declares it in `etabs.analysis`:
- second_order: the analysis includes P-Δ and P-δ (C1.1.1.1, p. 30); the moments are used as they come.
- p_delta: the analysis includes only P-Δ; the moments are amplified by B1 (C1.1.1.1, p. 31).
Without it the interaction H1.2 is INCOMPLETE. A first-order analysis is not admitted: B2 needs story data. The other
conditions of C1 (stiffness reduction and imperfections or notional loads in the model) are the analyst's responsibility.
"""
from typing import Any

from ..codes.aisi_s100_24 import stability as c1
from ..codes.aisi_s100_24.appendix_2 import E
from ..errors import IncompleteDataError
from ..models import CaseDemand
from . import DesignContext


def _amplifier(ctx: DesignContext, axis: str, pu: float) -> dict[str, Any]:
    """B1 for bending about one axis, or `unstable` when Pu reaches Pe1 (C1.2.1.1, p. 34)."""
    length = ctx.member.lengths.Lx if axis == "x" else ctx.member.lengths.Ly
    if length is None:
        raise IncompleteDataError(f"B1 needs the unbraced length in the plane of bending, L{axis}",
                                  details={"missing": [f"lengths.L{axis}"], "decision": "M6-1"})
    p = ctx.section.properties
    stiffness = ctx.buckling["holes"]["average"] if "holes" in ctx.buckling else p      # M9-10: average inertia with web holes
    p_y = ctx.material.Fy * p["A"] / 1e3
    tau = c1.tau_b(pu, p_y)
    p_e1 = c1.pe1(c1.flexural_stiffness(E, stiffness[f"I{axis}"], tau), length) / 1e3
    item: dict[str, Any] = {"L_mm": length, "K1": 1.0, "Cm": c1.CM_CONSERVATIVE, "tau_b": tau, "Pe1_kN": p_e1,
                            "equation": "Eqs. C1.2.1.1-3, C1.2.1.1-5, C1.1.1.3-1, C1.1.1.3-2"}
    if pu >= p_y or pu >= p_e1:                    # τb, and with it Pe1, vanishes at Py
        return {**item, "unstable": True, "limit_kN": p_y if pu >= p_y else p_e1}
    return {**item, "B1": c1.b1(c1.CM_CONSERVATIVE, pu, p_e1)}


def required_moments(ctx: DesignContext, case: CaseDemand) -> tuple[CaseDemand, dict[str, Any] | None]:
    """The case with its required moments and how they were obtained; None when C1 does not change it (no compression with
    bending). When they cannot be obtained the moments stay as in ETABS and the `error` keeps H1 INCOMPLETE."""
    if case.Pu <= 0 or (case.Mux == 0 and case.Muy == 0):
        return case, None
    analysis = ctx.member.etabs.analysis if ctx.member.etabs else None
    if analysis is None:
        error = IncompleteDataError("compression with bending needs second-order moments (H1.2, p. 70; C1): state in "
                                    "etabs.analysis whether ETABS included P-Δ and P-δ (second_order) or only P-Δ (p_delta)",
                                    details={"missing": ["etabs.analysis"], "decision": "M6-1"})
        return case, {"error": error.to_dict()}
    if analysis == "second_order":
        return case, {"analysis": analysis, "note": "declared: P-Δ and P-δ are in the ETABS moments (C1.1.1.1, p. 30)"}
    factors: dict[str, Any] = {"analysis": analysis, "note": "declared: only P-Δ; moments amplified by B1 (C1.1.1.1, p. 31)"}
    update: dict[str, float] = {}
    try:
        for axis, name in (("x", "Mux"), ("y", "Muy")):
            moment = getattr(case, name)
            if moment == 0:
                continue
            factors[axis] = {**_amplifier(ctx, axis, case.Pu), "M_etabs_kNm": moment}
            if "B1" in factors[axis]:
                update[name] = factors[axis]["B1"] * moment
    except IncompleteDataError as error:
        return case, {**factors, "error": error.to_dict()}
    return case.model_copy(update=update), factors
