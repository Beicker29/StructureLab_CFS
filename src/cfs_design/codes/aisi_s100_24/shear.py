"""AISI S100-24 Sections G2, webs without holes (pp. 56-58), and G3, C-section webs with holes (pp. 58-59), LRFD. Units: any
consistent set (N, MPa, mm).

Not here: G2.2 and G4 (transverse web stiffeners), left out of M5 (decision M5-5), nor what G3 says of stiffened webs.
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


DH_H_MAX, LH_A_MAX, LH_DH_MIN, LH_DH_MAX = 0.8, 0.9, 1.0, 3.0
"""G3 (a), (c) and (d), p. 58: dh/h ≤ 0.8, Lh/a ≤ 0.9, 1.0 ≤ Lh/dh ≤ 3.0."""

HOLE_CLEAR_MIN = 457.0
"""G3(f), p. 58, and G6(d), p. 65: clear distance between holes ≥ 18 in. (457 mm), also 1.1.3(4), p. 1-6."""

HOLE_RADIUS_T_MIN = 2.0
"""G3(h), p. 58, and G6(f), p. 65: corner radii of non-circular holes ≥ 2t, also 1.1.3(5), p. 1-6."""


def vy(h: float, t: float, fy: float) -> float:
    """Eq. G2.1-3, p. 57: Vy = 0.6 h t Fy."""
    return 0.6 * h * t * fy


def lambda_v(v_y: float, v_cr: float) -> float:
    """Eq. G2.1-2, p. 57: λv = √(Vy/Vcr)."""
    return math.sqrt(v_y / v_cr)


def vn(v_y: float, lam_v: float) -> float:
    """Eq. G2.1-1, p. 56: Vn = 1.2 Vy/(1 + 0.57 λv²) ≤ Vy, without transverse web stiffeners."""
    return min(1.2 * v_y / (1 + 0.57 * lam_v**2), v_y)


def equivalent_hole(dh: float, lh: float, ah: float) -> tuple[float, float]:
    """Eqs. G3-9 and G3-10, p. 59: dh-eq = [0.003(Lh/dh) + 0.822] dh and Lh-eq = 0.865 Ah/dh-eq, Ah the area of the hole. In circular and
    slotted holes they replace dh and Lh in Eqs. G3-2 to G3-8."""
    dh_eq = (0.003 * (lh / dh) + 0.822) * dh
    return dh_eq, 0.865 * ah / dh_eq


def vyh_ratio(dh: float, lh: float, h: float) -> float:
    """Eqs. G3-1 to G3-5, pp. 58-59: Vyh/Vy = 1 for dh/h ≤ 0.10; 1 + a0(dh/h − 0.1) + a1(dh/h − 0.1)² + a2(dh/h − 0.1)³ up to 0.80."""
    u, r = dh / h - 0.1, lh / dh
    if u <= 0:
        return 1.0
    a0 = -0.173 - 0.925 * r + 0.0524 * r**2
    a1 = -3.41 + 1.99 * r - 0.0995 * r**2
    a2 = 2.68 - 1.08 * r + 0.0466 * r**2
    return 1 + a0 * u + a1 * u**2 + a2 * u**3


def alpha_vh(dh: float, lh: float, h: float) -> float:
    """Eqs. G3-6 and G3-7, p. 59: αvh = Vcrh/Vcr = [1 − 0.4(Lh − dh)/h]²."""
    return (1 - 0.4 * (lh - dh) / h) ** 2


def kv_hole(dh: float, h: float, a: float, bf: float) -> float:
    """Eq. G3-8, p. 59: kv = 4.86 + 6.15(h/a) − 3.63(dh/h) − 19.6(dh/a) + 13.9 dh²/(a h) + 0.57(bf/h); bf the overall flange width, a (in
    webs without transverse stiffeners) twice the distance from the end of the section to the center of the hole (p. 58)."""
    return 4.86 + 6.15 * (h / a) - 3.63 * (dh / h) - 19.6 * (dh / a) + 13.9 * dh**2 / (a * h) + 0.57 * (bf / h)


def vcr_flat_web(h: float, t: float, kv: float) -> float:
    """Eqs. G2.3-1 to G2.3-3, p. 57: Vcr = Aw Fcr, Aw = h t, Fcr = π²E kv/[12(1 − μ²)(h/t)²], flat web alone."""
    return h * t * math.pi**2 * E * kv / (12 * (1 - MU**2) * (h / t) ** 2)
