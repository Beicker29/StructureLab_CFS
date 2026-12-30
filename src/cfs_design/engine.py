"""Member run: one check per demand (and interaction) and per method, then the member status.

The section is resolved first (sections/, M1) and its elastic critical loads computed (buckling/,
M2); the material is validated against A3.1.1 (D15). A blocked section or material makes every
check INCOMPLETE with that reason. With `method: both` each demand gets a DSM and an EWM check
(DC-1), except tension, shear and web crippling, whose provisions do not depend on the method: one check with
`method` null (M5-8). Implemented: E (M3) and F (M4) by DSM, D, G2 and G5 (M5); the rest yield INCOMPLETE naming
their milestone.
The cases come from ETABS (etabs.py, ET-1). A flexure check whose case carries a segment Cb (ET-3) gets the
member's elastic buckling recomputed with that Cb, cached by value.

Status precedence (DC-1, extended in D14): INCOMPLETE > OUT_OF_METHOD_SCOPE > FAIL > PASS;
NOT_APPLICABLE does not count unless every check is NOT_APPLICABLE. A capacity is reported only
with PASS or FAIL.
"""
import dataclasses
from collections.abc import Callable
from typing import Any

from .buckling import member_buckling
from .domain import DesignContext
from .domain.compression import compression_check
from .domain.flexure import flexure_check
from .domain.shear import shear_x_check, shear_y_check
from .domain.tension import tension_check
from .domain.web_crippling import web_crippling_check
from .errors import BLOCKING_ERRORS, CfsDesignError, OutOfMethodScopeError, RuleNotImplementedError
from .materials import get_material, validate_a3_1_1
from .models import CaseDemand, CaseResult, Check, DesignResult, FlexureInput, MemberInput, SegmentCb, Status
from .sections import resolve_section

# check name -> (S100-24 chapter/sections, milestone)
DEMAND_CHAPTERS: dict[str, tuple[str, str]] = {
    "compression": ("E", "M3"),
    "tension": ("D", "M5"),
    "flexure_x": ("F", "M4"),
    "flexure_y": ("F", "M4"),
    "shear_x": ("G2", "M5"),
    "shear_y": ("G2", "M5"),
    "web_crippling": ("G5", "M5"),
    "torsion": ("G8", "M8"),
    "interaction": ("H", "M6"),
}

PRECEDENCE = (Status.INCOMPLETE, Status.OUT_OF_METHOD_SCOPE, Status.FAIL, Status.PASS)

# demands whose provisions are the same for DSM and EWM (M5-8): one check, method None
METHOD_INDEPENDENT = ("tension", "shear_x", "shear_y", "web_crippling")

Calculator = Callable[[DesignContext, float, str], Check]


def demanded_checks(case: CaseDemand, bearings_declared: bool = True) -> list[tuple[str, float]]:
    """Checks the case requires, with their demand: magnitudes, except Muy, whose sign names the compressed side (D-F2).
    Web crippling at the declared bearing points; if the template declares none (bearings_declared False), in every case
    with shear in the web, where it stays INCOMPLETE (M5-2). Interaction when axial and flexure act together or flexure is
    biaxial or acts with shear, web crippling or torsion."""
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
    if case.Bu != 0:
        checks.append(("torsion", abs(case.Bu)))
    flexures = sum(1 for v in (case.Mux, case.Muy) if v != 0)
    if (case.Pu != 0 and flexures) or flexures == 2 or (flexures and (case.Vux or case.Vuy or crippling or case.Bu)):
        checks.append(("interaction", 0.0))
    return checks


def _not_implemented(check: str) -> Calculator:
    def calculator(ctx: DesignContext, demand: float, method: str) -> Check:
        chapter, milestone = DEMAND_CHAPTERS[check]
        raise RuleNotImplementedError(f"AISI S100-24 chapter {chapter} is not implemented yet (milestone {milestone})",
                                      details={"chapter": chapter, "milestone": milestone})
    return calculator


CALCULATORS: dict[str, Calculator] = {name: _not_implemented(name) for name in DEMAND_CHAPTERS}
CALCULATORS["compression"] = compression_check
CALCULATORS["tension"] = lambda ctx, demand, method: tension_check(ctx, demand)
CALCULATORS["shear_x"] = lambda ctx, demand, method: shear_x_check(ctx, demand)
CALCULATORS["shear_y"] = lambda ctx, demand, method: shear_y_check(ctx, demand)
CALCULATORS["web_crippling"] = lambda ctx, demand, method: web_crippling_check(ctx, demand)
CALCULATORS["flexure_x"] = lambda ctx, demand, method: flexure_check(ctx, "flexure_x", demand, method)
CALCULATORS["flexure_y"] = lambda ctx, demand, method: flexure_check(ctx, "flexure_y", demand, method)


def _run_check(ctx: DesignContext | None, check: str, demand: float, calculation: str, blocked: list[dict[str, Any]]) -> Check:
    """The calculator receives the signed demand (D-F2); every check reports its magnitude."""
    chapter, magnitude = DEMAND_CHAPTERS[check][0], abs(demand)
    method = None if check in METHOD_INDEPENDENT else calculation
    if ctx is None:
        return Check(check=check, chapter=chapter, demand=magnitude, status=Status.INCOMPLETE, method=method, errors=blocked)
    try:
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
    return DesignContext(member, ctx.material, ctx.section, buckling, cb)


def _aggregate(statuses: list[Status]) -> Status:
    for status in PRECEDENCE:
        if status in statuses:
            return status
    return Status.NOT_APPLICABLE


def _max_ratio(ratios: list[float | None]) -> float | None:
    known = [r for r in ratios if r is not None]
    return max(known) if known else None


def run_member(member: MemberInput, cases: list[CaseDemand], etabs: dict[str, Any] | None = None) -> DesignResult:
    """Evaluate every load case of one member (from etabs.load_cases; `etabs` is its import summary).
    Raises CfsDesignError only for invalid input (unknown material or section)."""
    material = get_material(member.material)
    section: dict[str, Any] | None = None
    buckling: dict[str, Any] | None = None
    blocked: list[dict[str, Any]] = []
    ctx: DesignContext | None = None
    try:
        resolved = resolve_section(member.section)
        section = resolved.to_dict()
        buckling = member_buckling(member, resolved)
        try:
            validate_a3_1_1(material)
            ctx = DesignContext(member, material, resolved, buckling)
        except BLOCKING_ERRORS as error:
            blocked.append(error.to_dict())
    except BLOCKING_ERRORS as error:
        blocked.append(error.to_dict())
    methods = ("DSM", "EWM") if member.method == "both" else (member.method,)
    cache: dict[float, tuple[MemberInput, dict[str, Any]]] = {}
    results: list[CaseResult] = []
    for case in cases:
        checks = []
        for name, demand in demanded_checks(case, member.web_crippling is not None):
            cb = case.Cb_x if name == "flexure_x" else case.Cb_y if name == "flexure_y" else None
            check_ctx = _with_cb(ctx, cb, cache)
            if check_ctx is not None and name == "web_crippling":
                check_ctx = dataclasses.replace(check_ctx, bearing=case.bearing)
            for method in methods[:1] if name in METHOD_INDEPENDENT else methods:
                checks.append(_run_check(check_ctx, name, demand, method, blocked))
        results.append(CaseResult(name=case.name, status=_aggregate([c.status for c in checks]),
                                  ratio=_max_ratio([c.ratio for c in checks]), checks=checks))
    ratios = [(c.ratio, c.name) for c in results if c.ratio is not None]
    governing = max(ratios)[1] if ratios else None
    return DesignResult(status=_aggregate([c.status for c in results]), ratio=_max_ratio([c.ratio for c in results]),
                        governing=governing, material=material.to_dict(), section=section, buckling=buckling, etabs=etabs,
                        cases=results, errors=blocked)


__all__ = ["DEMAND_CHAPTERS", "CfsDesignError", "demanded_checks", "run_member"]
