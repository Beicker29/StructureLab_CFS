"""Flexure check, AISI S100-24 Chapter F: Direct Strength Method (milestone M4) and Effective Width Method (M7).

F1 (p. 48): φbMn is the smallest of F2 (yielding and global), F3 (local) and F4 (distortional). The method changes F2 (F2.2 by
DSM, F2.1 by EWM) and F3 (F3.2, F3.1); F4 is the same. Elastic critical moments come from buckling/ (M2) and the effective
section from effective_width.py. By EWM there is no inelastic reserve (F2.1.1, F3.1.1; M7-2) and no bending about y (M7-1).
Decisions D-F1 to D-F6 in docs/chapter-f.md:
- D-F1: Chapter F applies to a member loaded through the shear center or restrained against twisting
  (p. 48); the user states it in `flexure.twisting_prevented`. Missing → INCOMPLETE. When false, the strength is
  that of Chapter F (H4, p. 73) and the case needs its bimoment, which enters in H4 (M8-15);
  lateral-torsional buckling is always considered (M8-14).
- D-F2: Muy > 0 puts the lip tips of the C in compression, Muy < 0 its web; the Z about y is out of
  the analytical scope (D8).
- D-F4: αs per the User Notes of pp. 53 and 55 (ALPHA_S below).
"""
from typing import Any

from ..codes.aisi_s100_24 import flexure as f
from ..errors import IncompleteDataError, OutOfMethodScopeError, RuleNotImplementedError
from ..models import Check, Status
from . import DesignContext, applicability, coverage, effective_width

CHAPTER = "F"

# bending case -> (αs local F3.2, αs distortional F4, reason); User Notes pp. 53 and 55 (D-F4)
ALPHA_S = {
    "flexure_x": (1.0, 1.0, "flange/web corners at the extreme compression fiber do not translate (User Notes pp. 53, 55)"),
    "flexure_y_tips_compression": (1.0, 0.0, "local: flange/lip corners at the extreme compression fiber do not translate "
                                             "(p. 53); distortional: those corners translate (p. 55)"),
    "flexure_y_web_compression": (1.0, 1.0, "web/flange corners at the extreme compression fiber do not translate "
                                            "(User Notes pp. 53, 55)"),
}


def _case(ctx: DesignContext, check: str, demand: float, method: str) -> str:
    """Bending case, which names the buckling block and the Table B4.1-1 rows (D-F2, D-F5)."""
    if check == "flexure_x":
        return "flexure_x"
    if ctx.section.shape != "C_LIPPED":
        raise RuleNotImplementedError("flexure of the Z about the y-axis is outside the analytical scope (D8)",
                                      details={"decision": "D8"})
    if ctx.member.etabs is None or ctx.member.etabs.positive_M2_compresses is None:
        raise IncompleteDataError("which side of the C a positive ETABS M2 compresses is not declared",
                                  details={"missing": ["etabs.positive_M2_compresses"], "decision": "ET-2"})
    if method == "EWM":
        raise RuleNotImplementedError("Appendix 1 does not give the effective width of a flange with a lip under stress gradient: "
                                      "no bending about y by the Effective Width Method (M7-1)", details={"decision": "M7-1"})
    return "flexure_y_tips_compression" if demand > 0 else "flexure_y_web_compression"


def _geometry(ctx: DesignContext, case: str) -> dict[str, float]:
    """Sf (first yield), Zf, d and yc for My, Mp and βs (F2.1-2, F2.2-3, F3.2-4)."""
    p, dims = ctx.section.properties, ctx.section.dimensions
    if case == "flexure_x":
        return {"Sf": p["Sx"], "Zf": p["Zx"], "d": dims["H"], "yc": dims["H"] / 2}
    sf = min(p["Sy_web"], p["Sy_tip"])                       # extreme fiber in first yielding: the farthest one
    yc = dims["B"] - p["xcent"] if case == "flexure_y_tips_compression" else p["xcent"]
    return {"Sf": sf, "Zf": p["Zy"], "d": dims["B"], "yc": yc}


def _critical(ctx: DesignContext, case: str, mode: str) -> dict[str, Any]:
    """Elastic critical moment of a mode, or the blocking error that buckling/ recorded for it."""
    if "error" in ctx.buckling:
        raise IncompleteDataError("elastic buckling is not available", details={"buckling": ctx.buckling["error"]})
    item = ctx.buckling[case][mode]
    if "error" in item:
        raise IncompleteDataError(f"elastic {mode} buckling is not available", details={"buckling": item["error"]})
    return item


def _twisting_condition(ctx: DesignContext) -> dict[str, Any] | None:
    """D-F1: the error that keeps the check INCOMPLETE; None when the user states the condition of Chapter F or the case has the
    bimoment with which H4 completes the check (M8-15)."""
    flexure = ctx.member.flexure
    stated = None if flexure is None else flexure.twisting_prevented
    if stated is None:
        return IncompleteDataError("Chapter F needs the member loaded through the shear center or restrained against "
                                   "twisting (p. 48): state it in flexure.twisting_prevented",
                                   details={"missing": ["flexure.twisting_prevented"], "decision": "D-F1"}).to_dict()
    if not stated and ctx.Bu is None:
        return IncompleteDataError("the member is not restrained against twisting: bending needs the bimoment of the case (H4, p. 73)",
                                   details={"missing": ["etabs.bimoments"], "decision": "M8-15"}).to_dict()
    return None


def _yield_values(case: str, g: dict[str, float], fy: float, m_y: float, m_p: float) -> dict[str, Any]:
    """Values of F2 to F4 that depend only on the section; by EWM only F4 uses Mp, ks, βs and My3."""
    alpha_l, alpha_d, alpha_reason = ALPHA_S[case]
    return {"Fy_MPa": fy, "phi_b": f.PHI_B, "Sf_mm3": g["Sf"], "Zf_mm3": g["Zf"], "My_kNm": m_y, "Mp_kNm": m_p,
            "My3_kNm": f.my3(m_p, m_y), "ks": f.ks(m_p, m_y), "d_mm": g["d"], "yc_mm": g["yc"], "beta_s": f.beta_s(g["yc"], g["d"]),
            "alpha_s": {"local": alpha_l, "distortional": alpha_d, "source": f"D-F4: {alpha_reason}"},
            "equations": "Eqs. F2.1-2, F2.2-3, F3.2-3 to F3.2-5, F4-3"}


def _step(name: str, fn: Any, evaluated: set[str], errors: list[dict[str, Any]], out_of_scope: list[str]) -> None:
    """Evaluate one obligation; a blocking error is kept and the others go on."""
    try:
        fn()
        evaluated.add(name)
    except (IncompleteDataError, RuleNotImplementedError) as error:
        errors.append(error.to_dict())
    except OutOfMethodScopeError as error:
        errors.append(error.to_dict())
        out_of_scope.append(name)


def _global_strength(critical: dict[str, Any], method: str, fy: float, sf: float, m_y: float, m_p: float) -> dict[str, Any]:
    """Mne of F2.2 (DSM) or F2.1 (EWM, about x: Sfc = Sf). Moments in kN·m, moduli in mm³."""
    out = {"Mcre_kNm": critical["value"], "elastic": critical, "Cb": critical["Cb"]}
    if method == "DSM":
        return {**out, "Mne_kNm": f.mne_dsm(m_p, critical["value"]), "equation": "Eqs. F2.2-1 to F2.2-3"}
    fn = f.fn_ewm(fy, critical["stress_MPa"])
    return {**out, "Fcre_MPa": critical["stress_MPa"], "Fn_MPa": fn, "Mne_kNm": f.mne_ewm(sf, fn, m_y * 1e6) / 1e6,
            "equation": "Eqs. F2.1-1 to F2.1-5"}


def _local_ewm(ctx: DesignContext, fn: float) -> dict[str, Any]:
    """Mnℓ of Eq. F3.1-1 at the global stress Fn."""
    effective = effective_width.flexure_x_section(ctx.section, fn)
    return {"effective": effective, "Mnl_kNm": f.mnl_ewm(effective["Sec_mm3"], fn, effective["Set_mm3"], ctx.material.Fy) / 1e6}


def _braced_ewm(ctx: DesignContext, case: str) -> dict[str, Any]:
    """Mnℓo and Maℓo by EWM: Eq. F3.1-1 with Fn = Fy."""
    local = _local_ewm(ctx, ctx.material.Fy)
    return {"case": case, "Fy_MPa": ctx.material.Fy, "effective": local["effective"], "Mnlo_kNm": local["Mnl_kNm"], "phi_b": f.PHI_B,
            "Malo_kNm": f.PHI_B * local["Mnl_kNm"], "equation": "Eq. F3.1-1 with Fn = Fy"}


def globally_braced_strength(ctx: DesignContext, check: str, moment: float, method: str) -> dict[str, Any]:
    """Mnℓo and Maℓo of H2 and H3 (pp. 71, 73): Section F3 with Mne = My, for a member without transverse web stiffeners.

    Only local buckling enters: F4 is checked on its own in the flexure check. Same case, Table B4.1-1 rows and Chapter F
    condition as that check. Mne = My gives M̄ne = My in Eq. F3.2-1, whose cap is still My3; by EWM it gives Fn = Fy in Eq. F3.1-1.
    """
    case = _case(ctx, check, moment, method)
    applicability.check_method({case}, ctx.section, ctx.material.Fy, method)
    condition = _twisting_condition(ctx)
    if condition is not None:
        raise IncompleteDataError(condition["message"], details=condition["details"])
    if method == "EWM":
        return _braced_ewm(ctx, case)
    g = _geometry(ctx, case)
    m_y, m_p = f.my(g["Sf"], ctx.material.Fy) / 1e6, f.mp(g["Zf"], ctx.material.Fy) / 1e6
    m_crl = _critical(ctx, case, "local")["value"]
    lam = f.lambda_local(m_y, m_crl)
    if lam > f.LAMBDA_DSM_MAX:
        raise OutOfMethodScopeError("λℓ > 5: Eq. F3.2-1 does not apply (no extrapolation; D13)",
                                    details={"lambda_l": lam, "limit": f.LAMBDA_DSM_MAX})
    k_s, alpha, b_s, m_y3 = f.ks(m_p, m_y), ALPHA_S[case][0], f.beta_s(g["yc"], g["d"]), f.my3(m_p, m_y)
    m_nlo = f.mnl_dsm(k_s, m_y, alpha, b_s, lam, m_y3)
    return {"case": case, "Fy_MPa": ctx.material.Fy, "Sf_mm3": g["Sf"], "Zf_mm3": g["Zf"], "d_mm": g["d"], "yc_mm": g["yc"],
            "Mp_kNm": m_p, "My3_kNm": m_y3, "ks": k_s, "beta_s": b_s, "alpha_s": alpha, "My_kNm": m_y,
            "Mcrl_kNm": m_crl, "lambda_l": lam, "Mnlo_kNm": m_nlo, "phi_b": f.PHI_B,
            "Malo_kNm": f.PHI_B * m_nlo, "equation": "Eq. F3.2-1 with Mne = My"}


def _nominal(result: dict[str, Any]) -> dict[str, float]:
    """Mne, Mnℓ and Mnd; without Mnd when the distortional mode does not exist (M8-10)."""
    values = {"F2": "Mne_kNm", "F3": "Mnl_kNm", "F4": "Mnd_kNm"}
    return {state: result[state][key] for state, key in values.items() if key in result[state]}


def flexure_check(ctx: DesignContext, check: str, demand: float, method: str) -> Check:
    """Design check for the factored moment `demand` (kN·m); its sign matters only about y (D-F2)."""
    case = _case(ctx, check, demand, method)
    fy = ctx.material.Fy
    g = _geometry(ctx, case)
    limits = applicability.check_method({case}, ctx.section, fy, method)
    m_y, m_p = f.my(g["Sf"], fy) / 1e6, f.mp(g["Zf"], fy) / 1e6
    alpha_l, alpha_d, _ = ALPHA_S[case]
    result: dict[str, Any] = {"case": case, **limits, **_yield_values(case, g, fy, m_y, m_p)}
    b_s = result["beta_s"]
    if ctx.stability is not None:
        result["required_moments"] = ctx.stability
    evaluated: set[str] = set()
    errors: list[dict[str, Any]] = []
    out_of_scope: list[str] = []
    condition = _twisting_condition(ctx)
    result["twisting_prevented"] = None if ctx.member.flexure is None else ctx.member.flexure.twisting_prevented
    if condition is not None:
        errors.append(condition)

    def f2() -> None:
        result["F2"] = _global_strength(_critical(ctx, case, "global"), method, fy, g["Sf"], m_y, m_p)
        if ctx.cb is not None:
            result["F2"]["Cb_segment"] = {**ctx.cb.model_dump(), "equation": "Eq. 2.3.1-8 (ET-3)"}

    def f3_ewm() -> None:
        if "F2" not in result:
            raise IncompleteDataError("F3.1 needs Fn from F2.1", details={"missing": ["Fn"]})
        result["F3"] = {**_local_ewm(ctx, result["F2"]["Fn_MPa"]), "equation": "Eq. F3.1-1"}

    def f3_dsm() -> None:
        if "F2" not in result:
            raise IncompleteDataError("F3.2 needs Mne from F2.2", details={"missing": ["Mne"]})
        m_ne_bar = f.mne_bar(result["F2"]["Mne_kNm"], m_y)
        m_crl = _critical(ctx, case, "local")["value"]
        lam = f.lambda_local(m_ne_bar, m_crl)
        result["F3"] = {"Mcrl_kNm": m_crl, "Mne_bar_kNm": m_ne_bar, "lambda_l": lam, "equation": "Eqs. F3.2-1 to F3.2-5"}
        if lam > f.LAMBDA_DSM_MAX:
            raise OutOfMethodScopeError("λℓ > 5: Eq. F3.2-1 does not apply (no extrapolation; D13)",
                                        details={"lambda_l": lam, "limit": f.LAMBDA_DSM_MAX, "alternative": "F3.1 (EWM)"})
        result["F3"]["Mnl_kNm"] = f.mnl_dsm(result["ks"], m_ne_bar, alpha_l, b_s, lam, result["My3_kNm"])

    def f4() -> None:
        d = _critical(ctx, case, "distortional")
        if d.get("occurs") is False:                         # finite strips: the mode does not exist and F4 sets no limit (M8-10)
            result["F4"] = {"occurs": False, "equation": d["equation"], "decision": d["decision"]}
            return
        lam = f.lambda_distortional(m_y, d["value"])
        result["F4"] = {"Mcrd_kNm": d["value"], "lambda_d": lam, "Lm_mm": d["Lm_mm"], "Lm_source": d["Lm_source"],
                        "equation": "Eqs. F4-1 to F4-3"}
        if lam > f.LAMBDA_DSM_MAX:
            raise OutOfMethodScopeError("λd > 5: Eq. F4-1 does not apply (no extrapolation; D13)",
                                        details={"lambda_d": lam, "limit": f.LAMBDA_DSM_MAX})
        result["F4"]["Mnd_kNm"] = f.mnd_dsm(m_p, alpha_d, b_s, lam, result["My3_kNm"])

    for name, fn in (("F2", f2), ("F3", f3_dsm if method == "DSM" else f3_ewm), ("F4", f4)):
        _step(name, fn, evaluated, errors, out_of_scope)
    result["k_phi"] = ctx.buckling.get("k_phi")
    missing = coverage.missing_obligations("flexure", evaluated)
    if missing or condition is not None:
        result["missing_obligations"] = missing
        # a missing datum or the Chapter F condition dominates a method-scope limit (same precedence as engine._aggregate)
        status = Status.OUT_OF_METHOD_SCOPE if condition is None and set(missing) <= set(out_of_scope) else Status.INCOMPLETE
        return Check(check=check, chapter=CHAPTER, demand=abs(demand), status=status, method=method, result=result,
                     errors=errors)
    nominal = _nominal(result)
    governing = min(nominal, key=lambda k: nominal[k])
    capacity = f.PHI_B * nominal[governing]
    ratio = abs(demand) / capacity
    result.update({"Mn_kNm": nominal[governing], "governing": governing})
    return Check(check=check, chapter=CHAPTER, demand=abs(demand), status=Status.PASS if ratio <= 1 else Status.FAIL,
                 capacity=capacity, ratio=ratio, method=method, result=result)
