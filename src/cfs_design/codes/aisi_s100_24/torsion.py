"""AISI S100-24 Section G8, Torsion Strength (pp. 67-68), LRFD. Units: any consistent set (MPa, mm², mm⁶ give N·mm²).

Only first yield, Eq. G8.1-1 (M8-8). Not here: the alternative with inelastic reserve and buckling (Eqs. G8.1-3 to G8.1-6, p. 68),
which the Specification permits and does not require. G8.2, torsion shear strength, is "(Reserved)" (p. 68).
"""

PHI_B = 0.90
"""G8.1, p. 67: φb of the bimoment strength, LRFD."""


def by(fy: float, cw: float, wn_max: float) -> float:
    """Eq. G8.1-2, p. 67: By = Fy Cw/ωn,max, first yield bimoment; ωn,max is the maximum magnitude of the normalized unit
    warping, taken as positive (p. 68)."""
    return fy * cw / wn_max


def bn(b_y: float) -> float:
    """Eq. G8.1-1, p. 67: Bn = By."""
    return b_y
