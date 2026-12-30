"""AISI S100-24 Section C1, Design for System Stability (pp. 30-36): the P-δ amplifier B1, LRFD (α = 1.00).

Units: N, mm, MPa. B2 (Eq. C1.2.1.1-6) needs story data and is outside the scope (M6-1). E is in appendix_2.py.
"""
import math

ALPHA_LRFD = 1.00
"""C1.2.1.1, p. 34: α for LRFD (also C1.1.1.3, p. 32)."""
STIFFNESS_FACTOR = 0.90
"""C1.1.1.3(a), p. 32: factor on every stiffness that contributes to the stability of the system."""
CM_CONSERVATIVE = 1.0
"""C1.2.1.1(b), p. 34: with transverse loading between supports Cm is found by analysis or taken as 1.0 for all cases."""


def tau_b(p: float, p_y: float) -> float:
    """Eqs. C1.1.1.3-1 and -2, p. 32: τb = 1.0 if αP/Py ≤ 0.5; 4(αP/Py)[1 − (αP/Py)] if larger."""
    r = ALPHA_LRFD * p / p_y
    return 1.0 if r <= 0.5 else 4 * r * (1 - r)


def flexural_stiffness(e: float, inertia: float, tau: float) -> float:
    """kf of Eq. C1.2.1.1-5 as modified in C1.2.1.3 (p. 35), which refers to C1.1.1.3 (p. 32): 0.90 τb EI."""
    return STIFFNESS_FACTOR * tau * e * inertia


def pe1(k_f: float, k1_l: float) -> float:
    """Eq. C1.2.1.1-5, p. 34: Pe1 = π²kf/(K1L)²."""
    return math.pi**2 * k_f / k1_l**2


def b1(c_m: float, p: float, p_e1: float) -> float:
    """Eq. C1.2.1.1-3, p. 34: B1 = Cm/(1 − αP/Pe1) ≥ 1.0, for αP < Pe1."""
    return max(c_m / (1 - ALPHA_LRFD * p / p_e1), 1.0)
