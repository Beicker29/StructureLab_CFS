"""AISI S100-24 B4.1 and Table B4.1-1 (pp. 25-26): limits of applicability of DSM and EWM.

D12: the rows are applied per demand (an element enters a row only in the state that row names);
the interaction check (Chapter H) uses the union of the rows of the demands involved. Outside the
limits the check is OUT_OF_METHOD_SCOPE with a reference to B4.2, which is not automated.
Rows always met by the current scope (DC-9: C and Z with a simple lip): edge stiffener type
(simple lip, both methods) and number of intermediate stiffeners (nf = nfe = nw = 0).
A member within the EWM limits is also within the DSM ones, which note c applies to E4 and F4: the EWM check, whose distortional
buckling is that of E4 and F4, only needs the EWM column.
"""
from typing import Any

from ..codes.aisi_s100_24.shear import H_T_MAX_UNREINFORCED
from ..errors import OutOfMethodScopeError, RuleNotImplementedError
from ..sections import SectionProperties
from .effective_width import lip_is_adequate

# (variable, DSM limit, Table B4.1-1 row); variables are keys of section.elements, or Fy
DSM_LIMITS = {
    "w_t": (500.0, "stiffened element in compression"),
    "b_t": (160.0, "edge-stiffened element in compression"),
    "d_t": (60.0, "unstiffened element in compression"),
    "h_t": (300.0, "stiffened element in bending (web)"),
    "h_t_shear": (H_T_MAX_UNREINFORCED, "unreinforced web designed for shear by Chapter G (B4.1(a), p. 25)"),
    "R_t": (20.0, "inside bend radius"),
    "do_bo": (0.7, "simple edge stiffener length/width ratio"),
    "Fy": (655.0, "nominal yield stress (MPa); see A3"),
}

B_T_ADEQUATE, B_T_INADEQUATE = 90.0, 60.0
"""Table B4.1-1, EWM column: b/t ≤ 90 for Is ≥ Ia, b/t ≤ 60 for Is < Ia (Ia at f = Fy, M7-4)."""

# rows by demand and bending case (D12, D-F5): a stress-state row enters only when its element is in that
# state; R/t, do/bo and Fy have no stress qualifier and always apply. Tension has no rows (B4, p. 25: Chapters E to H);
# web crippling has its own limits in the tables of G5 (B4.1, p. 25; domain/web_crippling.py).
ROWS_BY_DEMAND = {
    "compression": ("w_t", "b_t", "d_t", "R_t", "do_bo", "Fy"),
    # web in bending (h/t), compression flange edge-stiffened (b/t), its lip in compression (d/t)
    "flexure_x": ("h_t", "b_t", "d_t", "R_t", "do_bo", "Fy"),
    # C about y, lips compressed: web in tension (no w/t, h/t); flanges partly compressed (b/t); lips compressed (d/t)
    "flexure_y_tips_compression": ("b_t", "d_t", "R_t", "do_bo", "Fy"),
    # C about y, web compressed: web uniformly compressed (w/t); flanges partly compressed (b/t); lips in tension (no d/t)
    "flexure_y_web_compression": ("w_t", "b_t", "R_t", "do_bo", "Fy"),
    # G2 (p. 56): φv for flexural members meeting B4: the rows of flexure_x with the h/t limit of webs in shear (M5-7)
    "shear_y": ("h_t_shear", "b_t", "d_t", "R_t", "do_bo", "Fy"),
    # flanges as webs by rational analysis (M5-6): the flange row and those without stress state
    "shear_x": ("b_t", "R_t", "do_bo", "Fy"),
    # G8.1: warping stresses compress part of the flanges and a lip (b/t, d/t) and vary along the web of the C (h/t); the web of
    # the Z has them uniform, and its w/t ≤ 500 is met with h/t ≤ 300
    "torsion": ("h_t", "b_t", "d_t", "R_t", "do_bo", "Fy"),
}


def rows_for(demands: set[str]) -> tuple[str, ...]:
    """Union of the rows of the demands (D12); a demand without rows yet is not implemented."""
    rows: list[str] = []
    for demand in sorted(demands):
        if demand not in ROWS_BY_DEMAND:
            raise RuleNotImplementedError(f"Table B4.1-1 rows for {demand} are not defined yet", details={"demand": demand})
        rows += [r for r in ROWS_BY_DEMAND[demand] if r not in rows]
    return tuple(rows)


def ewm_limits(lip_adequate: bool) -> dict[str, tuple[float, str]]:
    """EWM column of Table B4.1-1, where it differs from the DSM one; `lip_adequate`: Is ≥ Ia (domain/effective_width.py).
    Note e allows rational analysis for R/t > 10, which is not automated."""
    changes = {"b_t": B_T_ADEQUATE if lip_adequate else B_T_INADEQUATE, "R_t": 10.0, "Fy": 552.0}
    return {**DSM_LIMITS, **{row: (limit, DSM_LIMITS[row][1]) for row, limit in changes.items()}}


def _check(demands: set[str], elements: dict[str, float], fy: float, limits: dict[str, tuple[float, str]],
           method: str) -> dict[str, float]:
    """Raise OutOfMethodScopeError listing every violated row; return the evaluated values otherwise."""
    ratios = {**elements, "h_t_shear": elements["h_t"], "Fy": fy}
    values = {row: ratios[row] for row in rows_for(demands)}
    violations = [{"variable": row, "value": value, "limit": limits[row][0], "row": limits[row][1]}
                  for row, value in values.items() if value > limits[row][0]]
    if violations:
        raise OutOfMethodScopeError(f"member outside Table B4.1-1 for the {method}; B4.2 is not automated",
                                    details={"violations": violations, "reference": "B4.2", "decision": "D12"})
    return values


def check_dsm(demands: set[str], elements: dict[str, float], fy: float) -> dict[str, float]:
    return _check(demands, elements, fy, DSM_LIMITS, "Direct Strength Method")


def check_method(demands: set[str], section: SectionProperties, fy: float, method: str) -> dict[str, Any]:
    """Table B4.1-1 for a check of Chapters E, F or H: the values (`B4_1`) and, by EWM, whether Is ≥ Ia, which sets b/t."""
    if method == "DSM":
        return {"B4_1": check_dsm(demands, section.elements, fy)}
    adequate = lip_is_adequate(section, fy)
    return {"B4_1": _check(demands, section.elements, fy, ewm_limits(adequate), "Effective Width Method"), "lip_adequate": adequate}
