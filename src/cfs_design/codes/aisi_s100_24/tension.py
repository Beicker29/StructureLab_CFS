"""AISI S100-24 Chapter D, Members in Tension (p. 42), LRFD. Units: any consistent set (N, MPa, mm²).

D1 also limits the nominal strength by the connection strength of Chapter J, which this repository does not cover.
"""

PHI_T_YIELDING = 0.90
"""D2 (p. 42): resistance factor φt for yielding of the gross section, LRFD."""

PHI_T_RUPTURE = 0.75
"""D3 (p. 42): resistance factor φt for rupture of the net section, LRFD."""


def tn_yielding(ag: float, fy: float) -> float:
    """Eq. D2-1, p. 42: Tn = Ag Fy."""
    return ag * fy


def tn_rupture(a_net: float, fu: float) -> float:
    """Eq. D3-1, p. 42: Tn = Anet Fu."""
    return a_net * fu
