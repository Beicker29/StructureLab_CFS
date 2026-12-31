"""Elastic critical loads (DC-2): analytical Appendix 2.3 in the core; with `source: fsm`, local and distortional by finite
strips (Appendix 2.2, optional extra [fsm])."""
from typing import Any

from ..errors import IncompleteDataError
from ..models import MemberInput
from ..sections import SectionProperties
from .analytical import elastic_buckling
from .fsm import finite_strip_buckling


def member_buckling(member: MemberInput, section: SectionProperties) -> dict[str, Any]:
    if member.buckling.source != "fsm":
        return elastic_buckling(member, section)
    try:
        return finite_strip_buckling(member, section)
    except IncompleteDataError as error:                         # the extra [fsm] is not installed
        return {"source": "fsm", "error": error.to_dict()}


__all__ = ["member_buckling"]
