"""Selection and calculation per chapter, applicability (Table B4.1-1) and coverage of obligations."""
from dataclasses import dataclass
from typing import Any

from ..materials import Material
from ..models import BearingDemand, MemberInput, SegmentCb
from ..sections import SectionProperties


@dataclass(frozen=True)
class DesignContext:
    """Member data resolved once by the engine and shared by every check."""

    member: MemberInput
    material: Material
    section: SectionProperties
    buckling: dict[str, Any]
    cb: SegmentCb | None = None
    """Cb of Eq. 2.3.1-8 for the case's unbraced segment, already in `member.flexure` and `buckling` (ET-3)."""
    bearing: BearingDemand | None = None
    """Bearing point of the case and its Pw, for the web crippling check (M5-1)."""
    stability: dict[str, Any] | None = None
    """How the required moments of a case with compression and bending were obtained (domain/stability.py, M6-1)."""
    Bu: float | None = None
    """Bimoment of the case (kN·m²), for a member that can twist; None when the case has none (M8-7)."""
