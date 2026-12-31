"""AISI S100-24 Sections G5, web crippling of webs without holes (pp. 60-63), and G6, C-section webs with holes (p. 65), LRFD.
Units: N, MPa, mm.

Tables G5-2 (C, p. 62) and G5-3 (Z, p. 63), rows for stiffened or partially stiffened flanges, the ones of the current
scope (DC-9). Not here: the rows for unstiffened flanges, Tables G5-1, G5-4 and G5-5 (built-up, hat, multi-web) and G7
(bearing stiffeners).
"""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Coefficients:
    """One row of Table G5-2 or G5-3: C, CR, CN, Ch, φw (LRFD) and its limit on R/t."""

    C: float
    CR: float
    CN: float
    Ch: float
    phi_w: float
    R_t_max: float


# (fastened to support, load case) -> row. EOF/IOF: end/interior one-flange; ETF/ITF: end/interior two-flange
TABLE_G5_2_C: dict[tuple[bool, str], Coefficients] = {
    (True, "EOF"): Coefficients(4, 0.14, 0.35, 0.02, 0.85, 9),
    (True, "IOF"): Coefficients(13, 0.23, 0.14, 0.01, 0.90, 5),
    (True, "ETF"): Coefficients(7.5, 0.08, 0.12, 0.048, 0.85, 12),
    (True, "ITF"): Coefficients(20, 0.10, 0.08, 0.031, 0.85, 12),
    (False, "EOF"): Coefficients(4, 0.14, 0.35, 0.02, 0.80, 5),
    (False, "IOF"): Coefficients(13, 0.23, 0.14, 0.01, 0.90, 5),
    (False, "ETF"): Coefficients(13, 0.32, 0.05, 0.04, 0.90, 3),
    (False, "ITF"): Coefficients(24, 0.52, 0.15, 0.001, 0.80, 3),
}
"""Table G5-2 (p. 62): single web channel and C-sections, stiffened or partially stiffened flanges."""

TABLE_G5_3_Z: dict[tuple[bool, str], Coefficients] = {
    (True, "EOF"): Coefficients(4, 0.14, 0.35, 0.02, 0.85, 9),
    (True, "IOF"): Coefficients(13, 0.23, 0.14, 0.01, 0.90, 5.5),
    (True, "ETF"): Coefficients(9, 0.05, 0.16, 0.052, 0.85, 12),
    (True, "ITF"): Coefficients(24, 0.07, 0.07, 0.04, 0.80, 12),
    (False, "EOF"): Coefficients(5, 0.09, 0.02, 0.001, 0.85, 5),
    (False, "IOF"): Coefficients(13, 0.23, 0.14, 0.01, 0.90, 5),
    (False, "ETF"): Coefficients(13, 0.32, 0.05, 0.04, 0.90, 3),
    (False, "ITF"): Coefficients(24, 0.52, 0.15, 0.001, 0.80, 3),
}
"""Table G5-3 (p. 63): single web Z-sections, stiffened or partially stiffened flanges."""

H_T_MAX = 200.0
N_T_MAX = 210.0
N_H_MAX = 2.0
"""Texts of Tables G5-2 (p. 62) and G5-3 (p. 63): h/t ≤ 200, N/t ≤ 210, N/h ≤ 2.0, with θ = 90°."""

N_MIN = 19.0
"""G5 (p. 60): minimum bearing length N, 3/4 in. (19 mm)."""

DEPTH_MIN_C_FASTENED_ITF = 4.5 * 25.4
"""Table G5-2 (p. 62), C fastened, ITF: out-to-out depth ≥ 4.5 in. The table prints (110 mm), but 4.5 in. = 114.3 mm; the
larger one is used (M5-7)."""

END_DISTANCE_LIMIT = 1.5
"""G5 (p. 61): end loading if the bearing edge is at most 1.5h from the member end, interior if farther."""

END_DISTANCE_MIN_FASTENED_ITF = 2.5
"""Texts of Tables G5-2 (p. 62) and G5-3 (p. 63): fastened interior two-flange loading needs at least 2.5h."""


G6_DH_H_MAX, G6_H_T_MAX = 0.7, 200.0
"""G6 (a) and (b), p. 65."""

G6_DH_MAX, G6_LH_MAX, G6_DIAMETER_MAX = 2.5 * 25.4, 4.5 * 25.4, 6 * 25.4
"""G6 (g) and (h), p. 65: noncircular holes dh ≤ 2.5 in. and Lh ≤ 4.5 in.; circular holes, diameter ≤ 6 in. The millimetres printed
(114 and 152) round these inches; a limit is met if either of the two values is."""

G6_DH_MIN = 9 / 16 * 25.4
"""G6(i), p. 65: dh > 9/16 in. (14.3 mm)."""

G6_N_MIN = {"EOF": 25.4, "IOF": 76.2}
"""Eqs. G6-1 and G6-2, p. 65: N ≥ 1 in. and N ≥ 3 in. G6 only covers one-flange loading."""


def rc_hole(load_case: str, dh: float, h: float, x: float) -> float:
    """Eqs. G6-1 (EOF) and G6-2 (IOF), p. 65: Rc = 1.01 − 0.325 dh/h + 0.083 x/h ≤ 1 and Rc = 0.90 − 0.047 dh/h + 0.053 x/h ≤ 1; x is
    the nearest distance between the hole and the edge of bearing. Rc multiplies the strength of G5."""
    if load_case == "EOF":
        return min(1.01 - 0.325 * dh / h + 0.083 * x / h, 1.0)
    return min(0.90 - 0.047 * dh / h + 0.053 * x / h, 1.0)


def pn(c: Coefficients, t: float, fy: float, r: float, n: float, h: float) -> float:
    """Eq. G5-1, p. 60, with θ = 90° (Tables G5-2 and G5-3):
    Pn = C t² Fy sin θ (1 − CR √(R/t)) (1 + CN √(N/t)) (1 − Ch √(h/t)), one web."""
    return c.C * t**2 * fy * (1 - c.CR * math.sqrt(r / t)) * (1 + c.CN * math.sqrt(n / t)) * (1 - c.Ch * math.sqrt(h / t))


def alpha_overhang(lo: float, h: float, t: float) -> float:
    """Eq. G5-3, p. 61: α = 1.34 (Lo/h)^0.26/[0.009(h/t) + 0.3] ≥ 1.0 for 0.5 ≤ Lo/h ≤ 1.5 and h/t ≤ 154; α = 1 outside."""
    if not 0.5 <= lo / h <= 1.5 or h / t > 154:
        return 1.0
    return max(1.34 * (lo / h) ** 0.26 / (0.009 * h / t + 0.3), 1.0)
