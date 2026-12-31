"""Member run: one check per demand (and interaction) and per method, then the member status.

The section is resolved first (sections/, M1) and its elastic critical loads computed (buckling/,
M2); the material is validated against A3.1.1 (D15). A blocked section or material makes every
check INCOMPLETE with that reason. With `method: both` each demand gets a DSM and an EWM check
(DC-1), except tension, shear, web crippling and torsion, whose provisions do not depend on the method: one check with
`method` null (M5-8). Implemented: E and F by DSM (M3, M4) and EWM (M7), D, G2 and G5 (M5), H1 to H3 (M6), G8.1 and H4 (M8b).
A member that can twist has the torsion check in every case, with the bimoment of etabs.bimoments (M8-7).
The interaction checks of a case run after its component checks and reuse them; with
compression and bending the required moments are those of C1 (domain/stability.py, M6-1).
The cases come from ETABS (etabs.py, ET-1). A flexure check whose case carries a segment Cb (ET-3) gets the
member's elastic buckling recomputed with that Cb, cached by value.

Status precedence (DC-1, extended in D14): INCOMPLETE > OUT_OF_METHOD_SCOPE > FAIL > PASS;
NOT_APPLICABLE does not count unless every check is NOT_APPLICABLE. A capacity is reported only
with PASS or FAIL.
"""
import dataclasses
from collections.abc import Callable, Mapping
from typing import Any

from .buckling import member_buckling
from .domain import DesignContext
from .domain.compression import compression_check
from .domain.flexure import flexure_check
from .domain.interaction import h1_check, h2_flanges_check, h2_web_check, h3_check, h4_check, pmb_check
from .domain.shear import shear_x_check, shear_y_check
from .domain.stability import required_moments
from .domain.tension import tension_check
from .domain.torsion import torsion_check
from .domain.web_crippling import web_crippling_check
from .errors import BLOCKING_ERRORS, CfsDesignError, OutOfMethodScopeError
from .materials import get_material, validate_a3_1_1
from .models import CaseDemand, CaseResult, Check, DesignResult, FlexureInput, MemberInput, SegmentCb, Status
from .sections import resolve_section

# check name -> S100-24 chapter or section; interaction_PMB is a criterion of the project, not of the Specification (M8-11)
DEMAND_CHAPTERS: dict[str, str] = {
    "compression": "E",
    "tension": "D",
    "flexure_x": "F",
    "flexure_y": "F",
    "shear_x": "G2",
    "shear_y": "G2",
    "web_crippling": "G5",
    "torsion": "G8",
    "interaction_H1": "H1",
    "interaction_H2_web": "H2",
    "interaction_H2_flanges": "H2",
    "interaction_H3": "H3",
    "interaction_H4": "H4",
    "interaction_PMB": "M8-11",
}

PRECEDENCE = (Status.INCOMPLETE, Status.OUT_OF_METHOD_SCOPE, Status.FAIL, Status.PASS)

# demands whose provisions are the same for DSM and EWM (M5-8): one check, method None
METHOD_INDEPENDENT = ("tension", "shear_x", "shear_y", "web_crippling", "torsion")

Calculator = Callable[[DesignContext, float, str], Check]
Interaction = Callable[[DesignContext, CaseDemand, Mapping[str, Check], str], Check]


def demanded_checks(case: CaseDemand, bearings_declared: bool = True, can_twist: bool = False) -> list[tuple[str, float]]:
    """Checks the case requires, with their demand: magnitudes, except Muy, whose sign names the compressed side (D-F2).
    Web crippling at the declared bearing points; if the template declares none (bearings_declared False), in every case
    with shear in the web, where it stays INCOMPLETE (M5-2). Interactions after their components: H1 with axial force and
    bending or biaxial bending, H2 with bending and shear in the same plane (M6-3), H3 at a bearing point, H4 with bending and
    Bu, and P + M + B with axial force and Bu (M8-11). A member that can twist has the torsion check in every case and, without
    its bimoment (Bu None), these two as well, which stay INCOMPLETE (M8-15)."""
    checks: list[tuple[str, float]] = []
    if case.Pu > 0:
        checks.append(("compression", case.Pu))
    elif case.Pu < 0:
        checks.append(("tension", -case.Pu))
    for name, value in (("flexure_x", case.Mux), ("flexure_y", case.Muy), ("shear_x", case.Vux), ("shear_y", case.Vuy)):
        if value != 0:
            checks.append((name, value if name == "flexure_y" else abs(value)))
    crippling = case.bearing.Pw != 0 if case.bearing is not None else not bearings_declared and case.Vuy != 0
    if crippling:
        checks.append(("web_crippling", (case.bearing.Pw or 0.0) if case.bearing is not None else 0.0))
    warping = can_twist if case.Bu is None else case.Bu != 0
    if warping or can_twist:
        checks.append(("torsion", abs(case.Bu or 0.0)))
    flexures = sum(1 for v in (case.Mux, case.Muy) if v != 0)
    interactions = {
        "interaction_H1": flexures == 2 or (case.Pu != 0 and flexures == 1),
        "interaction_H2_web": case.Mux != 0 and case.Vuy != 0,
        "interaction_H2_flanges": case.Muy != 0 and case.Vux != 0,
        "interaction_H3": case.Mux != 0 and case.bearing is not None and case.bearing.Pw != 0,
        "interaction_H4": warping and flexures > 0,
        "interaction_PMB": warping and case.Pu != 0,
    }
    return checks + [(name, 0.0) for name, acts in interactions.items() if acts]


CALCULATORS: dict[str, Calculator] = {
    "compression": compression_check,
    "tension": lambda ctx, demand, method: tension_check(ctx, demand),
    "flexure_x": lambda ctx, demand, method: flexure_check(ctx, "flexure_x", demand, method),
    "flexure_y": lambda ctx, demand, method: flexure_check(ctx, "flexure_y", demand, method),
    "shear_x": lambda ctx, demand, method: shear_x_check(ctx, demand),
    "shear_y": lambda ctx, demand, method: shear_y_check(ctx, demand),
    "web_crippling": lambda ctx, demand, method: web_crippling_check(ctx, demand),
    "torsion": lambda ctx, demand, method: torsion_check(ctx, demand),
}

INTERACTIONS: dict[str, Interaction] = {
    "interaction_H1": h1_check,
    "interaction_H2_web": h2_web_check,
    "interaction_H2_flanges": h2_flanges_check,
    "interaction_H3": h3_check,
    "interaction_H4": h4_check,
    "interaction_PMB": pmb_check,
}


def _run_check(ctx: DesignContext | None, check: str, demand: float, calculation: str, blocked: list[dict[str, Any]],
               case: CaseDemand, done: Mapping[str, Check]) -> Check:
    """The calculator receives the signed demand (D-F2); every check reports its magnitude."""
    chapter, magnitude = DEMAND_CHAPTERS[check], abs(demand)
    method = None if check in METHOD_INDEPENDENT else calculation
    if ctx is None:
        return Check(check=check, chapter=chapter, demand=magnitude, status=Status.INCOMPLETE, method=method, errors=blocked)
    try:
        if check in INTERACTIONS:
            return INTERACTIONS[check](ctx, case, done, calculation)
        return CALCULATORS[check](ctx, demand, calculation)
    except OutOfMethodScopeError as error:
        return Check(check=check, chapter=chapter, demand=magnitude, status=Status.OUT_OF_METHOD_SCOPE, method=method,
                     errors=[error.to_dict()])
    except BLOCKING_ERRORS as error:
        return Check(check=check, chapter=chapter, demand=magnitude, status=Status.INCOMPLETE, method=method,
                     errors=[error.to_dict()])


def _with_cb(ctx: DesignContext | None, cb: SegmentCb | None,
             cache: dict[float, tuple[MemberInput, dict[str, Any]]]) -> DesignContext | None:
    """The context of a flexure check whose case carries a segment Cb (ET-3); the base context otherwise."""
    if ctx is None or cb is None:
        return ctx
    if cb.Cb not in cache:
        flexure = (ctx.member.flexure or FlexureInput()).model_copy(update={"Cb": cb.Cb})
        member = ctx.member.model_copy(update={"flexure": flexure})
        cache[cb.Cb] = (member, member_buckling(member, ctx.section))
    member, buckling = cache[cb.Cb]
    return dataclasses.replace(ctx, member=member, buckling=buckling, cb=cb)


def _aggregate(statuses: list[Status]) -> Status:
    for status in PRECEDENCE:
        if status in statuses:
            return status
    return Status.NOT_APPLICABLE


def _max_ratio(ratios: list[float | None]) -> float | None:
    known = [r for r in ratios if r is not None]
    return max(known) if known else None


def _run_case(ctx: DesignContext | None, member: MemberInput, case: CaseDemand, blocked: list[dict[str, Any]],
              cache: dict[float, tuple[MemberInput, dict[str, Any]]]) -> CaseResult:
    """Component checks first and then the interactions, which reuse those of their method."""
    forces = {k: getattr(case, k) for k in ("Pu", "Mux", "Muy", "Vux", "Vuy", "Bu")}
    if ctx is not None:
        case, stability = required_moments(ctx, case)
        ctx = dataclasses.replace(ctx, bearing=case.bearing, stability=stability, Bu=case.Bu)
    methods = ("DSM", "EWM") if member.method == "both" else (member.method,)
    done: dict[str, dict[str, Check]] = {m: {} for m in methods}
    checks: list[Check] = []
    for name, demand in demanded_checks(case, member.web_crippling is not None, member.can_twist):
        cb = case.Cb_x if name == "flexure_x" else case.Cb_y if name == "flexure_y" else None
        check_ctx = _with_cb(ctx, cb, cache)
        for method in methods[:1] if name in METHOD_INDEPENDENT else methods:
            check = _run_check(check_ctx, name, demand, method, blocked, case, done[method])
            checks.append(check)
            for m in methods if name in METHOD_INDEPENDENT else (method,):
                done[m][name] = check
    return CaseResult(name=case.name, element=case.element, combination=case.combination, station_m=case.station_m,
                      forces=forces, status=_aggregate([c.status for c in checks]),
                      ratio=_max_ratio([c.ratio for c in checks]), checks=checks)


def run_member(member: MemberInput, cases: list[CaseDemand], etabs: dict[str, Any] | None = None) -> DesignResult:
    """Evaluate every load case of one member (from etabs.load_cases; `etabs` is its import summary).
    Raises CfsDesignError only for invalid input (unknown material or section)."""
    material = get_material(member.material)
    section: dict[str, Any] | None = None
    buckling: dict[str, Any] | None = None
    blocked: list[dict[str, Any]] = []
    ctx: DesignContext | None = None
    try:
        resolved = resolve_section(member.section, member.holes)
        section = resolved.to_dict()
        buckling = member_buckling(member, resolved)
        try:
            validate_a3_1_1(material)
            ctx = DesignContext(member, material, resolved, buckling)
        except BLOCKING_ERRORS as error:
            blocked.append(error.to_dict())
    except BLOCKING_ERRORS as error:
        blocked.append(error.to_dict())
    cache: dict[float, tuple[MemberInput, dict[str, Any]]] = {}
    results = [_run_case(ctx, member, case, blocked, cache) for case in cases]
    ratios = [(c.ratio, c.name) for c in results if c.ratio is not None]
    governing = max(ratios)[1] if ratios else None
    return DesignResult(status=_aggregate([c.status for c in results]), ratio=_max_ratio([c.ratio for c in results]),
                        governing=governing, material=material.to_dict(), section=section, buckling=buckling, etabs=etabs,
                        cases=results, errors=blocked)


__all__ = ["DEMAND_CHAPTERS", "CfsDesignError", "demanded_checks", "run_member"]
