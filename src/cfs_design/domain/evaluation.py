"""What the checks of every chapter do in the same way: read a critical load, evaluate the obligations and give the verdict."""
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from ..errors import IncompleteDataError, OutOfMethodScopeError, RuleNotImplementedError
from ..models import Check, Status
from . import DesignContext


def critical(ctx: DesignContext, case: str, mode: str) -> dict[str, Any]:
    """Elastic critical load of a mode (or part, in shear), or the blocking error that buckling/ recorded for it."""
    if "error" in ctx.buckling:
        raise IncompleteDataError("elastic buckling is not available", details={"buckling": ctx.buckling["error"]})
    item: dict[str, Any] = ctx.buckling[case][mode]
    if "error" in item:
        raise IncompleteDataError(f"elastic {mode} buckling is not available", details={"buckling": item["error"]})
    return item


def lesser_local(elastic: dict[str, Any]) -> float:
    """Pcrℓ or Mcrℓ of Eqs. E3.2-2 and F3.2-2: of the gross section and, in members with holes, the lesser of it and that of the net
    section (E3.2, p. 45; F3.2, p. 53)."""
    return min(elastic["value"], elastic["net"]["value"]) if "net" in elastic else elastic["value"]


def require_slenderness(symbol: str, key: str, lam: float, limit: float, equation: str, alternative: str | None = None) -> None:
    """The DSM equations are not extrapolated beyond their slenderness limit (D13)."""
    if lam > limit:
        details = {key: lam, "limit": limit} | ({"alternative": alternative} if alternative else {})
        raise OutOfMethodScopeError(f"{symbol} > {limit:g}: {equation} does not apply (no extrapolation; D13)", details=details)


@dataclass
class Evaluation:
    """The obligations of a check (domain/coverage.py): those evaluated, and the errors of the others."""

    evaluated: set[str] = field(default_factory=set)
    errors: list[dict[str, Any]] = field(default_factory=list)
    out_of_scope: list[str] = field(default_factory=list)

    def run(self, name: str, fn: Callable[[], None]) -> None:
        """Evaluate one obligation; a blocking error is kept and the others go on."""
        try:
            fn()
            self.evaluated.add(name)
        except (IncompleteDataError, RuleNotImplementedError) as error:
            self.errors.append(error.to_dict())
        except OutOfMethodScopeError as error:
            self.errors.append(error.to_dict())
            self.out_of_scope.append(name)

    def blocked_status(self, missing: list[str]) -> Status:
        """A missing datum dominates a method-scope limit (same precedence as engine._aggregate)."""
        return Status.OUT_OF_METHOD_SCOPE if set(missing) <= set(self.out_of_scope) else Status.INCOMPLETE


def verdict(check: str, chapter: str, demand: float, capacity: float, result: dict[str, Any], method: str | None = None) -> Check:
    """PASS if the demand does not exceed the capacity (or the left-hand side of an interaction, its limit)."""
    ratio = demand / capacity
    return Check(check=check, chapter=chapter, demand=demand, capacity=capacity, ratio=ratio,
                 status=Status.PASS if ratio <= 1 else Status.FAIL, method=method, result=result)
