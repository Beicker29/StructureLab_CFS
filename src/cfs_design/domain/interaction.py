"""Interaction checks, AISI S100-24 Chapter H (milestone M6). Decisions M6-1 to M6-4 in docs/chapter-h.md.

One check per provision: H1 (axial force and bending, or biaxial bending), H2 (bending and shear) and H3 (bending and web
crippling). They reuse the component checks of the same case and method, so the rows of Table B4.1-1 of every demand
involved have already been applied (D12). Each case is one ETABS row with its own P, M and V: Max and Min are never
crossed (M6-2). `demand` is the left-hand side of the governing equation, `capacity` its limit.

- H2 pairs M3 with V2 as the Specification does; M2 with V3 is a rational engineering analysis (M6-3), like shear_x (M5-6).
- H3 always applies Eq. H3-1b: the exception for interior supports of beams with several webs is not used (M6-4).
"""
from collections.abc import Callable, Mapping
from typing import Any

from ..codes.aisi_s100_24 import interaction as h
from ..errors import IncompleteDataError, OutOfMethodScopeError
from ..models import CaseDemand, Check, Status
from . import DesignContext
from .flexure import globally_braced_strength

Checks = Mapping[str, Check]
RATIONAL_NOTE = ("rational engineering analysis (A1.2.6(c), p. 2; M6-3): Eq. H2-1 extended to bending about y with shear in the "
                 "flanges, which G1 does not cover (M5-6)")


def _components(checks: Checks, names: list[str]) -> dict[str, float]:
    """Demand/capacity of the component checks; a component without capacity blocks the interaction with its own status."""
    blocked = {n: checks[n].status.value for n in names if checks[n].ratio is None}
    if blocked:
        details = {"components": blocked}
        if Status.INCOMPLETE.value in blocked.values():
            raise IncompleteDataError("the interaction needs component strengths that are not available", details=details)
        raise OutOfMethodScopeError("a component of the interaction is outside the scope of the method", details=details)
    return {n: r for n in names if (r := checks[n].ratio) is not None}


def _check(name: str, chapter: str, method: str, expressions: list[dict[str, Any]], result: dict[str, Any]) -> Check:
    """The governing expression (largest demand/limit) decides the check; all of them are reported."""
    for item in expressions:
        item["ratio"] = item["value"] / item["limit"]
    governing = max(expressions, key=lambda item: item["ratio"])
    return Check(check=name, chapter=chapter, demand=governing["value"], capacity=governing["limit"], ratio=governing["ratio"],
                 status=Status.PASS if governing["ratio"] <= 1 else Status.FAIL, method=method,
                 result={**result, "expressions": expressions, "governing": governing["equation"]})


def _tension_yield_ratio(ctx: DesignContext, check: Check, fy: float) -> dict[str, float]:
    """M/Maxt or M/Mayt of Eq. H1.1-1, with Sft of the extreme tension fiber of the bending case."""
    p = ctx.section.properties
    s_ft = {"flexure_x": p["Sx"], "flexure_y_tips_compression": p.get("Sy_web"),
            "flexure_y_web_compression": p.get("Sy_tip")}[check.result["case"]]
    assert s_ft is not None, "bending about y has a capacity only for the C (D8)"
    available = h.maxt(s_ft, fy) / 1e6
    return {"Sft_mm3": s_ft, "Mat_kNm": available, "ratio": check.demand / available}


def h1_check(ctx: DesignContext, case: CaseDemand, checks: Checks, method: str) -> Check:
    """H1.1 with axial tension, H1.2 with axial compression or biaxial bending alone (H1, p. 69: "and/or bending")."""
    stability = ctx.stability or {}
    if "error" in stability:
        raise IncompleteDataError(stability["error"]["message"], details=stability["error"]["details"])
    result: dict[str, Any] = {"required_moments": ctx.stability} if ctx.stability else {}
    unstable = [stability[a] for a in ("x", "y") if stability.get(a, {}).get("unstable")]
    if unstable:
        return _check("interaction_H1", "H1", method, [
            {"equation": "αP < Pe1 and Py (C1.2.1.1-3, C1.1.1.3-2)", "value": case.Pu, "limit": item["limit_kN"]} for item in unstable], {
            **result, "note": "Pu reaches Py or the elastic load Pe1 with reduced stiffness: B1 has no value and the member is unstable"})
    axial = "compression" if case.Pu > 0 else "tension" if case.Pu < 0 else None
    bending = [n for n, m in (("flexure_x", case.Mux), ("flexure_y", case.Muy)) if m != 0]
    ratios = _components(checks, ([axial] if axial else []) + bending)
    r_axial = ratios[axial] if axial else 0.0
    rx, ry = ratios.get("flexure_x", 0.0), ratios.get("flexure_y", 0.0)
    result["component_ratios"] = ratios
    if axial != "tension":
        return _check("interaction_H1", "H1", method,
                      [{"equation": "Eq. H1.2-1", "value": h.h1_2_1(r_axial, rx, ry), "limit": h.LIMIT_H1}], result)
    yielding = {n: _tension_yield_ratio(ctx, checks[n], ctx.material.Fy) for n in bending}
    result["tension_yielding"] = {**yielding, "equation": "Eq. H1.1-3b"}
    tx, ty = (yielding[n]["ratio"] if n in yielding else 0.0 for n in ("flexure_x", "flexure_y"))
    return _check("interaction_H1", "H1", method, [
        {"equation": "Eq. H1.1-1", "value": h.h1_1_1(tx, ty, r_axial), "limit": h.LIMIT_H1},
        {"equation": "Eq. H1.1-2", "value": h.h1_1_2(rx, ry, r_axial), "limit": h.LIMIT_H1}], result)


def _h2(name: str, flexure: str, shear: str) -> Callable[[DesignContext, CaseDemand, Checks, str], Check]:
    def check(ctx: DesignContext, case: CaseDemand, checks: Checks, method: str) -> Check:
        moment = case.Mux if flexure == "flexure_x" else case.Muy
        braced = globally_braced_strength(ctx, flexure, moment, method)
        v_ratio = _components(checks, [shear])[shear]
        m_ratio = abs(moment) / braced["Malo_kNm"]
        result: dict[str, Any] = {"Malo": braced, "M_kNm": abs(moment), "M_Malo": m_ratio, "V_Va": v_ratio, "shear_check": shear}
        if shear == "shear_x":
            result["basis"] = RATIONAL_NOTE
        return _check(name, "H2", method, [{"equation": "Eq. H2-1", "value": h.h2_1(m_ratio, v_ratio), "limit": h.LIMIT_H2}], result)
    return check


h2_web_check = _h2("interaction_H2_web", "flexure_x", "shear_y")
h2_flanges_check = _h2("interaction_H2_flanges", "flexure_y", "shear_x")


def h3_check(ctx: DesignContext, case: CaseDemand, checks: Checks, method: str) -> Check:
    """H3(a), p. 71: M ≤ Maℓo and Eq. H3-1b; P ≤ Pa is the web_crippling check of the case."""
    braced = globally_braced_strength(ctx, "flexure_x", case.Mux, method)
    _components(checks, ["web_crippling"])
    crippling = checks["web_crippling"]
    assert crippling.capacity is not None
    p_n = crippling.capacity / crippling.result["phi_w"]
    moment = abs(case.Mux)
    value = h.h3_1(crippling.demand / p_n, moment / braced["Mnlo_kNm"])
    return _check("interaction_H3", "H3", method, [
        {"equation": "Eq. H3-1b", "value": value, "limit": h.LIMIT_H3},
        {"equation": "M ≤ Maℓo (H3, p. 71)", "value": moment, "limit": braced["Malo_kNm"]}],
        {"Malo": braced, "Pw_kN": crippling.demand, "Pn_kN": p_n, "M_kNm": moment, "phi": h.PHI_H3})
