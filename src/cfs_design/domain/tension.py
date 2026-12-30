"""Tension check, AISI S100-24 Chapter D (milestone M5). The same for DSM and EWM (M5-8).

D1 (p. 42): φtTn is the lesser of D2 (yielding of the gross section) and D3 (rupture of the net section). D1 also limits
Tn by the connection strength (Chapter J), outside the scope of the repository: every result says so.
Decisions in docs/chapter-d.md: the net area is declared as `tension.Anet_Ag`; without it D3, and the check, are INCOMPLETE.
"""
from typing import Any

from ..codes.aisi_s100_24 import tension as d
from ..errors import IncompleteDataError
from ..models import Check, Status
from . import DesignContext, coverage

CHAPTER = "D"
CONNECTION_NOTE = "not evaluated: D1 (p. 42) also limits Tn by the strength of the connections (Chapter J), outside the scope"


def tension_check(ctx: DesignContext, demand: float) -> Check:
    """Design check for the factored axial tension `demand` (kN)."""
    ag, fy, fu = ctx.section.properties["A"], ctx.material.Fy, ctx.material.Fu
    assert fu is not None, "A3.1.1 validation (D15) requires Fu"
    t_yielding = d.tn_yielding(ag, fy) / 1e3
    result: dict[str, Any] = {
        "Ag_mm2": ag, "Fy_MPa": fy, "Fu_MPa": fu, "connection_strength": CONNECTION_NOTE,
        "D2": {"Tn_kN": t_yielding, "phi_t": d.PHI_T_YIELDING, "phi_Tn_kN": d.PHI_T_YIELDING * t_yielding, "equation": "Eq. D2-1"},
    }
    ratio_net = ctx.member.tension.Anet_Ag if ctx.member.tension else None
    if ratio_net is None:
        error = IncompleteDataError("D3 needs the net area: state Anet/Ag in tension.Anet_Ag (1.0 without holes)",
                                    details={"missing": ["tension.Anet_Ag"], "decision": "M5-3"})
        result["missing_obligations"] = coverage.missing_obligations("tension", {"D2"})
        return Check(check="tension", chapter=CHAPTER, demand=demand, status=Status.INCOMPLETE, result=result,
                     errors=[error.to_dict()])
    t_rupture = d.tn_rupture(ratio_net * ag, fu) / 1e3
    result["D3"] = {"Anet_Ag": ratio_net, "Anet_mm2": ratio_net * ag, "Tn_kN": t_rupture, "phi_t": d.PHI_T_RUPTURE,
                    "phi_Tn_kN": d.PHI_T_RUPTURE * t_rupture, "equation": "Eq. D3-1"}
    if ratio_net < 1:
        result["holes"] = "Anet < Ag: the checks of Chapters E, F and G do not consider holes (M5-5)"
    available = {k: result[k]["phi_Tn_kN"] for k in coverage.OBLIGATIONS["tension"]}
    governing = min(available, key=lambda k: available[k])
    capacity = available[governing]
    ratio = demand / capacity
    result["governing"] = governing
    return Check(check="tension", chapter=CHAPTER, demand=demand, status=Status.PASS if ratio <= 1 else Status.FAIL,
                 capacity=capacity, ratio=ratio, result=result)
