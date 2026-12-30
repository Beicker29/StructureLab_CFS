"""Properties of the effective section: the gross section without its ineffective strips (AISI S100-24 E3.1, p. 45; F3.1, p. 51).

The corners are always effective: Appendix 1 only reduces flat widths. The starting point is the gross A and Ix of the section
(catalog or geometry, DC-7), so that a fully effective section gives exactly the gross properties. Axes of geometry.py (D2),
with y = 0 at mid-depth, where the gross centroid of the C and of the Z is.
"""
import math
from dataclasses import dataclass

from .geometry import Geometry, Line, Point

# flat segments of the C and the Z, in the order of geometry.py
LIP_TOP, FLANGE_TOP, WEB, FLANGE_BOTTOM, LIP_BOTTOM = range(5)


@dataclass(frozen=True)
class Gap:
    """Ineffective strip of a flat segment, from `start` to `end`, distances along the flat from its first end."""

    segment: int
    start: float
    end: float


@dataclass(frozen=True)
class EffectiveSection:
    A: float
    x_shift: float
    """x of the effective centroid minus x of the gross centroid."""
    yc: float
    """y of the effective centroid, from mid-depth."""
    Ix: float
    """About the horizontal axis through the effective centroid."""


def flat_ends(geometry: Geometry, segment: int) -> tuple[Point, Point]:
    """Ends of the flat portion of a segment, on the midline."""
    line = [e for e in geometry.midline if isinstance(e, Line)][segment]
    return line.p, line.q


def effective_section(geometry: Geometry, t: float, area: float, ix: float, x_gross: float, gaps: list[Gap]) -> EffectiveSection:
    """`area`, `ix`, `x_gross`: gross area, Ix and x of the centroid in the axes of `geometry`. Each strip is a rectangle g × t."""
    a = sx = sy = i = 0.0
    for gap in gaps:
        g = gap.end - gap.start
        if g <= 0:
            continue
        p, q = flat_ends(geometry, gap.segment)
        length = math.dist(p, q)
        ux, uy = (q[0] - p[0]) / length, (q[1] - p[1]) / length
        middle = (gap.start + gap.end) / 2
        x, y = p[0] + middle * ux, p[1] + middle * uy
        a += g * t
        sx += g * t * (x - x_gross)
        sy += g * t * y
        i += g * t * (y**2 + (g * uy) ** 2 / 12 + (t * ux) ** 2 / 12)
    ae = area - a
    yc = -sy / ae
    return EffectiveSection(ae, -sx / ae, yc, ix - i - ae * yc**2)
