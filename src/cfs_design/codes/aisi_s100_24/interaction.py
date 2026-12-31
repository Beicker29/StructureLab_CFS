"""AISI S100-24 Chapter H, Members Under Combined Forces (pp. 69-74), LRFD: H1 to H4.

Every function returns the left-hand side of its equation. Moments and forces enter as magnitudes, in consistent units.
Not here: H2-2 (shear stiffeners, p. 71), H3-2 (multiple webs) and H3-3 (nested Z) (p. 72). The limit of 1.25 that H4 permits
(p. 74) is not used (M8-9).
"""
import math

PHI_B = 0.90
"""H1.1, p. 69: φb of Eq. H1.1-3b."""
PHI_H3 = 0.90
"""H3(a), p. 71: φ of Eq. H3-1b, LRFD."""
LIMIT_H1 = 1.0
LIMIT_H2 = 1.0
LIMIT_H3 = 1.33 * PHI_H3
"""Right-hand side of Eq. H3-1b, p. 71: 1.33φ."""
LIMIT_H4 = 1.0


def maxt(s_ft: float, fy: float) -> float:
    """Eq. H1.1-3b, p. 69: Maxt, Mayt = φb Sft Fy, Sft the gross modulus of the extreme tension fiber."""
    return PHI_B * s_ft * fy


def h1_1_1(mx_ratio: float, my_ratio: float, t_ratio: float) -> float:
    """Eq. H1.1-1, p. 69: Mx/Maxt + My/Mayt + T/Ta ≤ 1.0."""
    return mx_ratio + my_ratio + t_ratio


def h1_1_2(mx_ratio: float, my_ratio: float, t_ratio: float) -> float:
    """Eq. H1.1-2, p. 69: Mx/Max + My/May − T/Ta ≤ 1.0."""
    return mx_ratio + my_ratio - t_ratio


def h1_2_1(p_ratio: float, mx_ratio: float, my_ratio: float) -> float:
    """Eq. H1.2-1, p. 70: P/Pa + Mx/Max + My/May ≤ 1.0."""
    return p_ratio + mx_ratio + my_ratio


def h2_1(m_ratio: float, v_ratio: float) -> float:
    """Eq. H2-1, p. 70: √[(M/Maℓo)² + (V/Va)²] ≤ 1.0, beams without shear stiffeners."""
    return math.hypot(m_ratio, v_ratio)


def h3_1(p_over_pn: float, m_over_mnlo: float) -> float:
    """Eq. H3-1b, p. 71: 0.91(P/Pn) + (M/Mnℓo) ≤ 1.33φ, shapes with a single unreinforced web; Pn and Mnℓo are nominal."""
    return 0.91 * p_over_pn + m_over_mnlo


def h4_1(mx_ratio: float, my_ratio: float, b_ratio: float) -> float:
    """Eq. H4-1, p. 73: Mx/Max + My/May + B/Ba ≤ 1.0. With this limit each ratio is also below unity, as H4 requires."""
    return mx_ratio + my_ratio + b_ratio
