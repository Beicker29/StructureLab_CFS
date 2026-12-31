"""Compression check, AISI S100-24 Chapter E: Direct Strength Method (milestone M3) and Effective Width Method (M7).

E1: φcPn is the smallest of E2, E3 and E4; the method only changes E3 (E3.2 by DSM, E3.1 by EWM). Elastic critical loads come
from buckling/ (M2) and the effective area from effective_width.py. Decisions D12-D15 in docs/chapter-e.md, M7-1 to M7-6 in
docs/chapter-appendix-1.md.
"""
from typing import Any

from ..codes.aisi_s100_24 import compression as e
from ..errors import IncompleteDataError
from ..models import Check
from . import DesignContext, applicability, coverage, effective_width
from .evaluation import Evaluation, critical, require_slenderness, verdict

CHAPTER = "E"


def compression_check(ctx: DesignContext, demand: float, method: str) -> Check:
    """Design check for the factored axial compression `demand` (kN)."""
    fy, ag = ctx.material.Fy, ctx.section.properties["A"]
    result: dict[str, Any] = {"Fy_MPa": fy, "Ag_mm2": ag, "phi_c": e.PHI_C,
                              **applicability.check_method({"compression"}, ctx.section, fy, method)}
    evaluation = Evaluation()

    def e2() -> None:
        g = critical(ctx, "compression", "global")
        lam = e.lambda_c(fy, g["stress_MPa"])
        fn = e.fn_global(fy, lam)
        result["E2"] = {"Fcre_MPa": g["stress_MPa"], "mode": g["mode"], "lambda_c": lam, "Fn_MPa": fn,
                        "Pne_kN": e.pne(ag, fn) / 1e3, "equation": "Eqs. E2-1 to E2-4"}

    def e3_ewm() -> None:
        if "E2" not in result:
            raise IncompleteDataError("E3.1 needs Fn from E2", details={"missing": ["Fn"]})
        fn = result["E2"]["Fn_MPa"]
        effective = effective_width.compression_section(ctx.section, fn)
        result["E3"] = {"effective": effective, "equation": "Eq. E3.1-1",
                        "Pnl_kN": e.pnl_ewm(effective["Ae_mm2"], fn, result["E2"]["Pne_kN"] * 1e3) / 1e3}

    def e3_dsm() -> None:
        if "E2" not in result:
            raise IncompleteDataError("E3.2 needs Pne from E2", details={"missing": ["Pne"]})
        p_ne, p_crl = result["E2"]["Pne_kN"], critical(ctx, "compression", "local")["value"]
        lam = e.lambda_local(p_ne, p_crl)
        result["E3"] = {"Pcrl_kN": p_crl, "lambda_l": lam, "equation": "Eqs. E3.2-1, E3.2-2"}
        require_slenderness("λℓ", "lambda_l", lam, e.LAMBDA_DSM_MAX, "Eq. E3.2-1", alternative="E3.1 (EWM)")
        result["E3"]["Pnl_kN"] = e.pnl_dsm(p_ne, lam)

    def e4() -> None:
        d = critical(ctx, "compression", "distortional")
        p_y = e.py(ag, fy) / 1e3
        lam = e.lambda_distortional(p_y, d["value"])
        result["E4"] = {"Pcrd_kN": d["value"], "Py_kN": p_y, "lambda_d": lam, "Lm_mm": d["Lm_mm"],
                        "Lm_source": d["Lm_source"], "equation": "Eqs. E4-1 to E4-3"}
        require_slenderness("λd", "lambda_d", lam, e.LAMBDA_DSM_MAX, "Eq. E4-1")
        result["E4"]["Pnd_kN"] = e.pnd_dsm(p_y, lam)

    for name, fn in (("E2", e2), ("E3", e3_dsm if method == "DSM" else e3_ewm), ("E4", e4)):
        evaluation.run(name, fn)
    result["k_phi"] = ctx.buckling.get("k_phi")
    missing = coverage.missing_obligations("compression", evaluation.evaluated)
    if missing:
        result["missing_obligations"] = missing
        return Check(check="compression", chapter=CHAPTER, demand=demand, status=evaluation.blocked_status(missing), method=method,
                     result=result, errors=evaluation.errors)
    nominal = {"E2": result["E2"]["Pne_kN"], "E3": result["E3"]["Pnl_kN"], "E4": result["E4"]["Pnd_kN"]}
    governing = min(nominal, key=lambda k: nominal[k])
    result.update({"Pn_kN": nominal[governing], "governing": governing})
    return verdict("compression", CHAPTER, demand, e.PHI_C * nominal[governing], result, method)
