"""AISI S100-24 Section G2, Shear Strength of Webs Without Holes (pp. 56-58), LRFD. Units: any consistent set (N, MPa, mm).

Not here: G2.2 and G4 (transverse web stiffeners) and G3 (webs with holes), left out of M5 (decision M5-5).
The elastic shear buckling force of the full cross-section (2.3.4) is in appendix_2.py.
"""
import math

from .appendix_2 import MU, E

PHI_V = 0.90
"""G2 (p. 56): resistance factor φv, LRFD, for flexural members meeting the criteria of Section B4."""

PHI_RATIONAL_MEMBER = 0.80
"""A1.2.6(c) (p. 2): resistance factor for members by rational engineering analysis, LRFD. A1.2.7 (p. 2) forbids
exceeding the φ prescribed for a limit state the Specification already provides (here φv = 0.90)."""

KV_UNREINFORCED = 5.34
"""G2.3(a), p. 57: shear buckling coefficient of unreinforced webs."""

H_T_MAX_UNREINFORCED = 200.0
"""B4.1(a), p. 25: h/t ≤ 200 for unreinforced webs designed for shear by Chapter G."""


def vy(h: float, t: float, fy: float) -> float:
    """Eq. G2.1-3, p. 57: Vy = 0.6 h t Fy."""
    return 0.6 * h * t * fy


def lambda_v(v_y: float, v_cr: float) -> float:
    """Eq. G2.1-2, p. 57: λv = √(Vy/Vcr)."""
    return math.sqrt(v_y / v_cr)


def vn(v_y: float, lam_v: float) -> float:
    """Eq. G2.1-1, p. 56: Vn = 1.2 Vy/(1 + 0.57 λv²) ≤ Vy, without transverse web stiffeners."""
    return min(1.2 * v_y / (1 + 0.57 * lam_v**2), v_y)


def vcr_flat_web(h: float, t: float, kv: float) -> float:
    """Eqs. G2.3-1 to G2.3-3, p. 57: Vcr = Aw Fcr, Aw = h t, Fcr = π²E kv/[12(1 − μ²)(h/t)²], flat web alone."""
    return h * t * math.pi**2 * E * kv / (12 * (1 - MU**2) * (h / t) ** 2)
