"""Bimoment check, AISI S100-24 Section G8.1 (milestone M8b). The same for DSM and EWM. Decisions in docs/chapter-g.md.

- M8-7: ETABS gives no bimoment. B comes from the table that the user names in `etabs.bimoments`, one value per element,
  combination, step and station, from an analysis with warping (B = E·Cw·θ″) and second-order effects (H4, p. 73; C1).
- M8-8: Bn = By (Eq. G8.1-1). The Specification permits, and does not require, the equations with buckling; in a Z whose lips
  the bimoment compresses they can give less than By, so every result of a Z carries a warning.
- M8-16: G8.2, torsion shear strength, is reserved (p. 68) and A1.2.6 (p. 2) asks to establish what the Specification does not
  give. The template states in `torsion.shear_checked` that this shear was checked elsewhere; otherwise the check is INCOMPLETE.

A member that can twist has this check in every case, also where B = 0: the shear of
the torsion can be largest there, as at a pinned end.
"""
from typing import Any

from ..codes.aisi_s100_24 import torsion as g
from ..errors import IncompleteDataError
from ..models import Check, Status
from . import DesignContext, applicability

CHAPTER = "G8"
Z_WARNING = ("Bn = By does not consider buckling (M8-8): in a Z whose lips the bimoment compresses, the alternative of Eqs. G8.1-3 to "
             "G8.1-6 (p. 68) can give a lower strength")
SHEAR_NOTE = "declared: the shear stresses of the torsion were checked separately (G8.2 is reserved, p. 68; A1.2.6, p. 2; M8-16)"


def torsion_check(ctx: DesignContext, demand: float) -> Check:
    """Design check for the magnitude of the bimoment, `demand` in kN·m²; the bimoment of the case is in ctx.Bu."""
    limits = applicability.check_dsm({"torsion"}, ctx.section.elements, ctx.material.Fy)
    if ctx.Bu is None:
        raise IncompleteDataError("the member can twist and the case has no bimoment: G8.1 and H4 need it from etabs.bimoments",
                                  details={"missing": ["etabs.bimoments"], "decision": "M8-7"})
    if ctx.member.torsion is None or not ctx.member.torsion.shear_checked:
        raise IncompleteDataError("G8.2 (torsion shear strength) is reserved: state in torsion.shear_checked that the shear stresses of "
                                  "the torsion were checked separately (A1.2.6, p. 2)",
                                  details={"missing": ["torsion.shear_checked"], "decision": "M8-16"})
    p, fy = ctx.section.properties, ctx.material.Fy
    b_y = g.by(fy, p["Cw"], p["wn_max"]) / 1e9
    b_n = g.bn(b_y)
    capacity = g.PHI_B * b_n
    ratio = demand / capacity
    result: dict[str, Any] = {"Fy_MPa": fy, "B4_1": limits, "Cw_mm6": p["Cw"], "wn_max_mm2": p["wn_max"], "By_kNm2": b_y, "Bn_kNm2": b_n,
                              "phi_b": g.PHI_B, "torsion_shear": SHEAR_NOTE, "equation": "Eqs. G8.1-1, G8.1-2"}
    if ctx.section.shape == "Z_LIPPED":
        result["warning"] = Z_WARNING
    return Check(check="torsion", chapter=CHAPTER, demand=demand, status=Status.PASS if ratio <= 1 else Status.FAIL,
                 capacity=capacity, ratio=ratio, result=result)
