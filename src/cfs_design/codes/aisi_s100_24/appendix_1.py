"""AISI S100-24 Appendix 1, Effective Width of Elements (pp. 1-1 to 1-13), strength determination. Units: N, mm, MPa.

The plate buckling coefficients k are also used by the local buckling of Appendix 2.3.2.
Not here: serviceability, 1.1(b) and its counterparts (M7-3); unstiffened elements with tension at one
edge (Eqs. 1.2.2-4 to -7) and unstiffened C-sections (Eqs. 1.2.2-8 to -11); intermediate stiffeners (1.4; DC-9).
Limits of 1.1.1 and 1.1.3 printed in inches and millimetres: each is met if either of the two values is.
"""
import math

from .appendix_2 import MU, E

K_STIFFENED = 4.0
"""1.1, p. 1-1: stiffened element supported by a web on each longitudinal edge."""

K_UNSTIFFENED = 0.43
"""1.2.1, p. 1-9: uniformly compressed unstiffened element."""

LAMBDA_FULLY_EFFECTIVE = 0.673
"""Eq. 1.1-2, p. 1-1: ρ = 1 for λ ≤ 0.673."""

PSI_B2 = 0.236
"""1.1.2(a)(1), p. 1-4: ψ that separates Eqs. 1.1.2-4 and 1.1.2-5."""

LIP_ANGLE = (40.0, 140.0)
"""Table 1.3-1, p. 1-13: the k of a simple lip edge stiffener is given for 140° ≥ θ ≥ 40°."""

D_W_MAX = 0.8
"""Table 1.3-1, p. 1-13: the k of a simple lip edge stiffener is given for D/w ≤ 0.8."""


# --- 1.1 Uniformly compressed stiffened elements -----------------------------------------------------------------------

def fcrl(k: float, t: float, w: float) -> float:
    """Eq. 1.1-4, p. 1-1: Fcrℓ = k π²E/[12(1 − μ²)] (t/w)²."""
    return k * math.pi**2 * E / (12 * (1 - MU**2)) * (t / w) ** 2


def slenderness(f: float, f_crl: float) -> float:
    """Eq. 1.1-3, p. 1-1: λ = √(f/Fcrℓ)."""
    return math.sqrt(f / f_crl)


def reduction(lam: float) -> float:
    """Eq. 1.1-2, p. 1-1: ρ = 1 for λ ≤ 0.673; ρ = (1 − 0.22/λ)/λ for λ > 0.673."""
    return 1.0 if lam <= LAMBDA_FULLY_EFFECTIVE else (1 - 0.22 / lam) / lam


def effective_width(rho: float, w: float) -> float:
    """Eq. 1.1-1, p. 1-1: b = ρw."""
    return rho * w


# --- 1.1.1 Uniformly compressed stiffened elements with holes ----------------------------------------------------------

CIRCULAR_DH_W_MAX, CIRCULAR_W_T_MAX, CIRCULAR_S_W_MIN, CIRCULAR_S_DH_MIN = 0.50, 70.0, 0.50, 3.0
"""1.1.1(a), p. 1-3, circular holes: 0.50 ≥ dh/w, w/t ≤ 70, distance between centers ≥ 0.50w and ≥ 3dh."""

NONCIRCULAR_S_MIN, NONCIRCULAR_END_MIN = 24 * 25.4, 10 * 25.4
NONCIRCULAR_DH_MAX, NONCIRCULAR_LH_MAX, NONCIRCULAR_DH_WO_MAX = 2.5 * 25.4, 4.5 * 25.4, 0.5
"""1.1.1(a)(1) to (5), p. 1-3, noncircular holes: s ≥ 24 in. (610 mm), clear distance at ends ≥ 10 in. (254 mm), dh ≤ 2.5 in.
(63.5 mm), Lh ≤ 4.5 in. (114 mm), dh/wo ≤ 0.5. The hole divides the element into two unstiffened strips, 1.1(a) with k = 0.43."""


def effective_width_circular_hole(w: float, dh: float, lam: float) -> float:
    """Eqs. 1.1.1-1 and 1.1.1-2, p. 1-3: b = w − dh for λ ≤ 0.673; b = w[1 − 0.22/λ − 0.8dh/w + 0.085dh/(wλ)]/λ for λ > 0.673; in all
    cases b ≤ w − dh. λ of 1.1 with k = 4.0."""
    if lam <= LAMBDA_FULLY_EFFECTIVE:
        return w - dh
    return min(w * (1 - 0.22 / lam - 0.8 * dh / w + 0.085 * dh / (w * lam)) / lam, w - dh)


# --- 1.1.3 C-section webs with holes under stress gradient -------------------------------------------------------------

GRADIENT_DH_H_MAX, GRADIENT_H_T_MAX = 0.7, 200.0
"""1.1.3 (1) and (2), p. 1-6."""

GRADIENT_DH_MAX, GRADIENT_LH_MAX, GRADIENT_DIAMETER_MAX, GRADIENT_DH_MIN = 2.5 * 25.4, 4.5 * 25.4, 6 * 25.4, 9 / 16 * 25.4
"""1.1.3 (6) to (8), p. 1-6: noncircular holes dh ≤ 2.5 in. (63.5 mm) and Lh ≤ 4.5 in. (114 mm); circular, diameter ≤ 6 in. (152 mm);
dh > 9/16 in. (14.3 mm)."""

GRADIENT_DH_H_UNSTIFFENED = 0.38
"""1.1.3(a), p. 1-6: for dh/h < 0.38, b1 and b2 by 1.1.2(a) as if there were no hole; for dh/h ≥ 0.38 the compression portion of the
web is an unstiffened element adjacent to the hole, 1.2.2(a)."""


# --- 1.1.2 Webs and other stiffened elements under stress gradient -----------------------------------------------------

def k_web_compression_tension(psi: float) -> float:
    """1.1.2(a)(1), Eq. 1.1.2-2, p. 1-4: web with f1 in compression and f2 in tension, psi = |f2/f1| (Eq. 1.1.2-1)."""
    return 4 + 2 * (1 + psi) ** 3 + 2 * (1 + psi)


def web_effective_parts(be: float, psi: float, ho_bo: float) -> tuple[float, float]:
    """b1 (next to f1) and b2 (next to the neutral axis) of a web with f1 in compression and f2 in tension, 1.1.2(a)(1), p. 1-4.

    ho/bo ≤ 4: b1 = be/(3 + ψ) (Eq. 1.1.2-3, p. 1-4); b2 = be/2 for ψ > 0.236 (Eq. 1.1.2-4, p. 1-4), b2 = be − b1 for ψ ≤ 0.236
    (Eq. 1.1.2-5, p. 1-4). ho/bo > 4: b1 = be/(3 + ψ) (Eq. 1.1.2-6, p. 1-4), b2 = be/(1 + ψ) − b1 (Eq. 1.1.2-7, p. 1-4).
    The caller limits b1 + b2 to the compression portion of the web."""
    b1 = be / (3 + psi)
    if ho_bo > 4:
        return b1, be / (1 + psi) - b1
    return b1, be / 2 if psi > PSI_B2 else be - b1


def k_stiffened_both_compression(psi: float) -> float:
    """1.1.2(a)(2), Eq. 1.1.2-8, p. 1-4: other stiffened element with f1 and f2 in compression, psi = |f2/f1|."""
    return 4 + 2 * (1 - psi) ** 3 + 2 * (1 - psi)


# --- 1.2.2 Unstiffened elements and edge stiffeners with stress gradient -----------------------------------------------

def k_unstiffened_decreasing_to_free_edge(psi: float) -> float:
    """1.2.2(a)(1), Eq. 1.2.2-2, p. 1-10: unstiffened element, both edges in compression, stress decreasing
    toward the unsupported edge, psi = |f2/f1| (Eq. 1.2.2-1)."""
    return 0.578 / (psi + 0.34)


def k_unstiffened_increasing_to_free_edge(psi: float) -> float:
    """1.2.2(a)(1), Eq. 1.2.2-3, p. 1-10: unstiffened element, both edges in compression, stress increasing
    toward the unsupported edge, psi = |f2/f1|."""
    return 0.57 - 0.21 * psi + 0.07 * psi**2


# --- 1.3 Uniformly compressed elements with a simple lip edge stiffener ------------------------------------------------

def s_parameter(f: float) -> float:
    """Eq. 1.3-7, p. 1-12: S = 1.28 √(E/f), f the stress in the compression flange."""
    return 1.28 * math.sqrt(E / f)


def adequate_inertia(w_t: float, s: float, t: float) -> float:
    """1.3(a), p. 1-12: Ia = 0 for w/t ≤ 0.328S; otherwise Eq. 1.3-8, p. 1-12:
    Ia = 399t⁴[(w/t)/S − 0.328]³ ≤ t⁴[115(w/t)/S + 5]."""
    if w_t <= 0.328 * s:
        return 0.0
    return min(399 * t**4 * (w_t / s - 0.328) ** 3, t**4 * (115 * w_t / s + 5))


def lip_inertia(d: float, t: float, theta_deg: float) -> float:
    """Eq. 1.3-10, p. 1-13: Is = d³t sin²θ/12, without the round corner."""
    return d**3 * t * math.sin(math.radians(theta_deg)) ** 2 / 12


def inertia_ratio(i_s: float, i_a: float) -> float:
    """Eq. 1.3-9, p. 1-12: RI = Is/Ia ≤ 1. With Ia = 0 (w/t ≤ 0.328S) no edge stiffener is needed: RI = 1."""
    return 1.0 if i_s >= i_a else i_s / i_a


def lip_exponent(w_t: float, s: float) -> float:
    """Eq. 1.3-11, p. 1-13: n = 0.582 − (w/t)/(4S) ≥ 1/3."""
    return max(0.582 - w_t / (4 * s), 1 / 3)


def k_edge_stiffened(d_w: float, r_i: float, n: float) -> float:
    """Table 1.3-1, p. 1-13: k = 3.57RIⁿ + 0.43 ≤ 4 for D/w ≤ 0.25; k = (4.82 − 5D/w)RIⁿ + 0.43 ≤ 4 for 0.25 < D/w ≤ 0.8."""
    factor = 3.57 if d_w <= 0.25 else 4.82 - 5 * d_w
    return min(factor * r_i**n + 0.43, 4.0)


def flange_effective_parts(b: float, r_i: float) -> tuple[float, float]:
    """b1 (next to the lip) and b2 (next to the web): b1 = (b/2)RI (Eq. 1.3-4, p. 1-12), b2 = b − b1 (Eq. 1.3-5, p. 1-12);
    for w/t ≤ 0.328S, b = w (Eq. 1.3-1, p. 1-12) and RI = 1, which gives b1 = b2 = w/2 (Eq. 1.3-2, p. 1-12)."""
    b1 = b / 2 * r_i
    return b1, b - b1


def lip_reduced_width(ds_prime: float, r_i: float) -> float:
    """Eq. 1.3-6, p. 1-12: ds = d′s RI; RI = 1 gives ds = d′s (Eq. 1.3-3, p. 1-12)."""
    return ds_prime * r_i
