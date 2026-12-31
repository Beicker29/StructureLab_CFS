"""Compression check, AISI S100-24 Chapter E: Direct Strength Method (milestone M3) and Effective Width Method (M7).

E1: φcPn is the smallest of E2, E3 and E4; the method only changes E3 (E3.2 by DSM, E3.1 by EWM). Elastic critical loads come
from buckling/ (M2) and the effective area from effective_width.py. With web holes E3.2 and E4 add the equations of the net section
(Eqs. E3.2-3 and E4-4). Decisions D12-D15 in docs/chapter-e.md, M7-1 to M7-6 in docs/chapter-appendix-1.md, M9-1 to M9-10 in
docs/chapter-holes.md.
"""
from typing import Any

from ..codes.aisi_s100_24 import compression as e
from ..errors import IncompleteDataError
from ..models import Check
from . import DesignContext, applicability, coverage, effective_width
from . import holes as web_holes
from .evaluation import Evaluation, critical, lesser_local, require_slenderness, verdict

CHAPTER = "E"


def _local_net(p_ynet: float, p_ne: float, p_crl_net: float) -> dict[str, float]:
    """Eq. E3.2-3 at the net section, with its own λℓ."""
    lam = e.lambda_local(p_ne, p_crl_net)
    require_slenderness("λℓ", "lambda_l", lam, e.LAMBDA_DSM_MAX, "Eq. E3.2-3")
    return {"Pcrl_kN": p_crl_net, "lambda_l": lam, "Pnl_kN": e.pnl_dsm_net(p_ynet, p_ne, lam)}


def compression_check(ctx: DesignContext, demand: float, method: str) -> Check:
    """Design check for the factored axial compression `demand` (kN)."""
    fy, ag = ctx.material.Fy, ctx.section.properties["A"]
    result: dict[str, Any] = {"Fy_MPa": fy, "Ag_mm2": ag, "phi_c": e.PHI_C,
                              **applicability.check_method({"compression"}, ctx.section, fy, method)}
    p_ynet = None if ctx.section.net is None else e.pynet(ctx.section.net["A"], fy) / 1e3
    if ctx.section.net is not None:
        result.update({"Anet_mm2": ctx.section.net["A"], "Pynet_kN": p_ynet})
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
        fn, holes = result["E2"]["Fn_MPa"], ctx.member.holes
        at_hole: dict[str, Any] = {}
        if holes is not None and ctx.section.net is not None:       # E3.1 (p. 45): Fcre times Ag/Anet, only to find this Fn
            fcre = result["E2"]["Fcre_MPa"] * ag / ctx.section.net["A"]
            lam = e.lambda_c(fy, fcre)
            fn = e.fn_global(fy, lam)
            at_hole = {"hole": {"limits": web_holes.check_1_1_1(ctx, holes), "Fcre_MPa": fcre, "lambda_c": lam, "Fn_MPa": fn}}
        effective = effective_width.compression_section(ctx.section, fn, holes)
        result["E3"] = {"effective": effective, **at_hole, "equation": "Eq. E3.1-1",
                        "Pnl_kN": e.pnl_ewm(effective["Ae_mm2"], fn, result["E2"]["Pne_kN"] * 1e3) / 1e3}

    def e3_dsm() -> None:
        if "E2" not in result:
            raise IncompleteDataError("E3.2 needs Pne from E2", details={"missing": ["Pne"]})
        p_ne, elastic = result["E2"]["Pne_kN"], critical(ctx, "compression", "local")
        p_crl = lesser_local(elastic)
        lam = e.lambda_local(p_ne, p_crl)
        result["E3"] = {"Pcrl_kN": p_crl, "lambda_l": lam, "equation": "Eqs. E3.2-1, E3.2-2"}
        require_slenderness("λℓ", "lambda_l", lam, e.LAMBDA_DSM_MAX, "Eq. E3.2-1", alternative="E3.1 (EWM)")
        p_nl = e.pnl_dsm(p_ne, lam)
        if p_ynet is not None:
            net = result["E3"]["net"] = _local_net(p_ynet, p_ne, elastic["net"]["value"])
            result["E3"]["Pnl_gross_kN"] = p_nl
            p_nl = min(p_nl, net["Pnl_kN"])
        result["E3"]["Pnl_kN"] = p_nl

    def e4() -> None:
        d = critical(ctx, "compression", "distortional")
        p_y = e.py(ag, fy) / 1e3
        lam = e.lambda_distortional(p_y, d["value"])
        result["E4"] = {"Pcrd_kN": d["value"], "Py_kN": p_y, "lambda_d": lam, "Lm_mm": d["Lm_mm"],
                        "Lm_source": d["Lm_source"], "equation": "Eqs. E4-1 to E4-3"}
        require_slenderness("λd", "lambda_d", lam, e.LAMBDA_DSM_MAX, "Eq. E4-1")
        result["E4"]["Pnd_kN"] = e.pnd_dsm(p_y, lam) if p_ynet is None else e.pnd_dsm_net(p_ynet, p_y, lam)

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
