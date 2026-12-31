"""Local and distortional elastic buckling by the finite strip method (S100-24 Appendix 2, Section 2.2, p. 2-2; M8).

Optional extra `[fsm]`: pyCUFSM (a port of CUFSM) gives the stiffness matrices of the strips and the base vectors of the
constrained method; the eigenvalue problem is solved here with SciPy. The rotational spring of k_phi is added here because
pyCUFSM 0.2.0 fails to assemble springs. Simply supported ends, one half-wave.

Decisions M8-1 to M8-6 (docs/chapter-appendix-2.md):
- Global buckling and shear stay analytical. The conventional method cannot predict shear buckling (Commentary 2.2.6, p. 2-15).
- Local and distortional are the minima of the signature curve below and above the largest dimension of the section
  (Commentary 2.2.1 and 2.2.3, pp. 2-2 and 2-12), with rounded corners as in D1.
- Without a local minimum (thick sections), the local load is a lower bound: the ordinate at the largest dimension.
- Without a distortional minimum, the half-wavelength comes from the pure distortional modes on the sharp-cornered midline
  (constrained method) and the load is read on the complete curve (Commentary, pp. 2-12 to 2-14).

Web holes (M9-8; Commentary 2.2.7, pp. 2-17 to 2-20):
- Local, item `net`: finite strips of the net section, without the strip of the hole, only for half-wavelengths up to the length of the
  hole. Its stress is that of the same load on the net section. The Commentary also restrains the deformations to local buckling, without
  saying how; no restraint is added, which can only give a lower load, and is what the Manual 2013 (Example II-14) and Yu (4.11) do.
- Distortional: the gross section with the reduced web thickness tr (2.3.3.3), only at the half-wavelength of the gross section, and
  not more than without holes (M9-11).

Units: N, mm, MPa. Load factors are the largest compression stress on the midline.
"""
import math
from collections.abc import Callable
from functools import lru_cache, partial
from typing import Any

from ..codes.aisi_s100_24 import appendix_2 as a2
from ..errors import IncompleteDataError, RuleNotImplementedError
from ..models import MemberInput
from ..sections import SectionProperties, section_geometry
from ..sections.geometry import Arc, Geometry, Line, with_web_hole
from .analytical import _blocked, _Member, elastic_buckling

STRIPS = (4, 6, 12, 6, 4)              # strips per flat: lip, flange, web, flange, lip
NET_STRIPS = (4, 6, 6, 1, 6, 6, 4)      # with a web hole: lip, flange, web, hole, web, flange, lip
CORNER_STRIPS = 4
LENGTHS = 45                           # half-wavelengths of the sweep, before refining each minimum
SHORTEST, LONGEST = 0.25, 15.0         # range of the sweep: times the flange width, times the largest dimension
# length_source of each result: `minimum` of the signature curve, `input`, `lower_bound` (local) or `constrained` (distortional)
CASES = ("compression", "flexure_x", "flexure_y_tips_compression", "flexure_y_web_compression")

Points = tuple[tuple[float, float], ...]
Shape = tuple[str, float, float, float, float, float, float]          # shape, H, B, D, t, R, lip_angle
Curve = Callable[[float], float]


def _mesh(geometry: Geometry) -> tuple[Points, tuple[int, ...]]:
    """Nodes along the midline and the node of each fold (middle of the corner, or the vertex if R = 0): lip/flange, flange/web,
    web/flange, flange/lip."""
    points: list[tuple[float, float]] = []
    corners: list[int] = []
    strips = iter(NET_STRIPS if any(isinstance(e, Line) and e.void for e in geometry.midline) else STRIPS)
    previous: Line | Arc | None = None
    for item in geometry.midline:
        if isinstance(item, Line):
            if isinstance(previous, Line) and not (previous.void or item.void):
                corners.append(len(points))
            n = next(strips)
            (x0, y0), (x1, y1) = item.p, item.q
            points += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
            end = item.q
        else:
            corners.append(len(points) + CORNER_STRIPS // 2)
            angles = [item.phi0 + item.sweep * i / CORNER_STRIPS for i in range(CORNER_STRIPS)]
            points += [(item.cx + item.r * math.cos(a), item.cy + item.r * math.sin(a)) for a in angles]
        previous = item
    return (*points, end), tuple(corners)


def _reference(points: Points, t: float, case: str, void: int | None = None) -> tuple[tuple[float, ...], float]:
    """Stress at each node, 1 at the most compressed one, and its resultant: force (N/MPa) or moment (N·mm/MPa).

    Bending about the geometric axes, linear on the distance to the centroid: the Z is restrained against the other axis,
    as in the analytical solutions (D-F2). `void`: the strip of a hole, which has no area."""
    strips = [(0.0 if i == void else math.dist(p, q) * t, p, q) for i, (p, q) in enumerate(zip(points, points[1:], strict=False))]
    area = sum(a for a, _, _ in strips)
    if case == "compression":
        return (1.0,) * len(points), area
    axis = 1 if case == "flexure_x" else 0
    sign = -1.0 if case == "flexure_y_web_compression" else 1.0
    centre = sum(a * (p[axis] + q[axis]) / 2 for a, p, q in strips) / area
    u = [sign * (p[axis] - centre) for p in points]
    extreme = max(u)
    inertia = sum(a * (ui**2 + ui * uj + uj**2) / 3 for (a, _, _), ui, uj in zip(strips, u, u[1:], strict=False))
    return tuple(v / extreme for v in u), inertia / extreme


class _Model:
    """Strips along `points`, with the stress of each node, and rotational springs k (N·mm/mm/rad) at the nodes of `springs`. `void`: a
    strip that does not exist (a hole); `thinner`: strips with another thickness."""

    def __init__(self, points: Points, stress: tuple[float, ...], t: float, k_phi: float = 0.0, springs: tuple[int, ...] = (),
                 moduli: tuple[float, float, float] = (a2.E, a2.MU, a2.G), void: int | None = None,
                 thinner: tuple[range, float] | None = None):
        import numpy as np
        from pycufsm.solve.analysis import analysis

        self.np, self.analysis, self.k_phi, self.springs = np, analysis, k_phi, springs
        e, mu, g = moduli
        n = self.n = len(points)
        self.nodes = np.array([[i, x, y, 1, 1, 1, 1, s] for i, ((x, y), s) in enumerate(zip(points, stress, strict=True))])
        strips = [i for i in range(n - 1) if i != void]
        web, tr = thinner or (range(0), t)
        self.elements = np.array([[j, i, i + 1, tr if i in web else t, 0] for j, i in enumerate(strips)], dtype=float)
        self.props = np.array([[0, e, e, mu, mu, g]])
        self.el_props = analysis.elem_prop(nodes=self.nodes, elements=self.elements)

    def matrices(self, length: float, springs: bool = True) -> tuple[Any, Any]:
        """Elastic and geometric stiffness; DOF order u1 v1 ... un vn w1 θ1 ... wn θn."""
        k, kg = self.analysis.k_kg_global(nodes=self.nodes, elements=self.elements, el_props=self.el_props, props=self.props,
                                          length=length, B_C="S-S", m_a=self.np.array([1.0]))
        if self.k_phi and springs:
            for node in self.springs:                          # ∫ k_phi θ² sin²(πy/L) dy = k_phi θ² L/2
                dof = 2 * self.n + 2 * node + 1
                k[dof, dof] += self.k_phi * length / 2
        return (k + k.T) / 2, (kg + kg.T) / 2

    def load_factor(self, length: float) -> float:
        """Smallest positive eigenvalue of K v = λ Kg v: K is positive definite, so 1/λ is the largest of Kg v = (1/λ) K v."""
        from scipy.linalg import eigh

        k, kg = self.matrices(length)
        top = 4 * self.n - 1
        return 1 / float(eigh(kg, k, eigvals_only=True, subset_by_index=[top, top])[0])


class _Distortional(_Model):
    """Constrained method (cFSM): only the pure distortional modes, on the sharp-cornered midline.

    Global and distortional modes: the warping is linear along each flat, there is no membrane shear nor transverse extension, and
    the plates are in transverse equilibrium. The distortional ones are orthogonal to the four global ones over the area. The base
    is built here because the one of pycufsm 0.2.0 is wrong (`y_dofs` never leaves node 0 and `constr_xz_y` loses the sense of the
    second plate); its stiffness matrices are the only part of it that is used.
    """

    def __init__(self, geometry: Geometry, t: float, case: str, k_phi: float):
        points, folds = _mesh(geometry)
        super().__init__(points, _reference(points, t, case)[0], t, k_phi, folds[1:3])
        self.warping, self.plane = self._base(t)
        self.distortional = self._distortional(t)

    def _base(self, t: float) -> tuple[Any, Any]:
        """Displacements of every node for a unit warping of each vertex; the in-plane ones, for a half-wavelength of π."""
        from scipy.linalg import block_diag, null_space

        np, n = self.np, self.n
        x, y = self.nodes[:, 1], self.nodes[:, 2]
        width = np.hypot(np.diff(x), np.diff(y))
        s = np.concatenate(([0.0], np.cumsum(width)))
        vertices = np.cumsum((0, *STRIPS))
        shape = np.column_stack([np.interp(s, s[vertices], unit) for unit in np.eye(len(vertices))])
        # no membrane shear: the displacement of a strip along itself is -dV/ds·L/π at both of its nodes
        along = np.zeros((2 * n - 2, 2 * n))
        for i, (c, d) in enumerate(zip(np.diff(x) / width, np.diff(y) / width, strict=True)):
            for row, node in ((2 * i, i), (2 * i + 1, i + 1)):
                along[row, node], along[row, n + node] = c, d
        given = np.linalg.lstsq(along, np.repeat(-np.diff(shape, axis=0) / width[:, None], 2, axis=0), rcond=None)[0]
        given = np.vstack((given, np.zeros((n, len(vertices)))))
        # transverse equilibrium of what is left free: with a very long half-wave only the transverse stiffness remains
        free = block_diag(null_space(along), np.eye(n))
        dofs = np.concatenate((np.arange(0, 2 * n, 2), np.arange(2 * n, 4 * n, 2), np.arange(2 * n + 1, 4 * n, 2)))
        k = self.matrices(1e4 * s[-1], springs=False)[0][np.ix_(dofs, dofs)]
        given = given - free @ np.linalg.solve(free.T @ k @ free, free.T @ k @ given)
        warping, plane = np.zeros((4 * n, len(vertices))), np.zeros((4 * n, len(vertices)))
        warping[1:2 * n:2], plane[dofs] = shape, given
        return warping, plane

    def _distortional(self, t: float) -> Any:
        """Combinations of the vertex warpings orthogonal to 1, x, y and the sectorial coordinate, whose pole is free."""
        from scipy.linalg import null_space

        np = self.np
        x, y, shape = self.nodes[:, 1], self.nodes[:, 2], self.warping[1:2 * self.n:2]
        sectorial = np.concatenate(([0.0], np.cumsum(x[:-1] * y[1:] - x[1:] * y[:-1])))
        rigid = np.column_stack((np.ones(self.n), x, y, sectorial))
        rigid /= np.abs(rigid).max(axis=0)
        area = np.zeros((self.n, self.n))
        for i, a in enumerate(t * np.hypot(np.diff(x), np.diff(y))):
            area[i:i + 2, i:i + 2] += a / 6 * np.array([[2, 1], [1, 2]])
        return null_space(rigid.T @ area @ shape)

    def modes(self, length: float) -> Any:
        return (self.warping + self.plane * length / math.pi) @ self.distortional

    def load_factor(self, length: float) -> float:
        from scipy.linalg import eigh

        k, kg = self.matrices(length)
        modes = self.modes(length)
        largest = float(eigh(modes.T @ kg @ modes, modes.T @ k @ modes, eigvals_only=True)[-1])
        return 1 / largest if largest > 0 else math.inf


def _minima(curve: Curve, lengths: list[float]) -> list[tuple[float, float]]:
    """(half-wavelength, load factor) of each minimum of the curve, refined between its neighbours."""
    from scipy.optimize import minimize_scalar

    values = [curve(x) for x in lengths]
    found = []
    for i in range(1, len(lengths) - 1):
        if values[i] < values[i - 1] and values[i] <= values[i + 1]:
            r = minimize_scalar(lambda s: curve(math.exp(s)), method="bounded", options={"xatol": 1e-4},
                                bounds=(math.log(lengths[i - 1]), math.log(lengths[i + 1])))
            found.append((math.exp(float(r.x)), float(r.fun)))
    return found


def _sweep(h: float, b: float) -> list[float]:
    first, last = SHORTEST * b, LONGEST * max(h, b)
    return [first * (last / first) ** (i / (LENGTHS - 1)) for i in range(LENGTHS)]


def _section_model(shape: Shape, case: str, k_phi: float, tr: float | None = None) -> tuple[_Model, float]:
    """Model of the section with its rounded corners, and the resultant of a unit stress. `tr`: reduced thickness of the web, between the
    middles of its corners; the stresses and the resultant are still those of the gross section."""
    name, h, b, d, t, r, angle = shape
    points, folds = _mesh(section_geometry(name, h, b, d, t, r, angle))
    stress, resultant = _reference(points, t, case)
    return _Model(points, stress, t, k_phi, folds[1:3], thinner=None if tr is None else (range(folds[1], folds[2]), tr)), resultant


@lru_cache(maxsize=512)
def signature(shape: Shape, case: str, k_phi: float) -> dict[str, Any]:
    """Minima of the signature curve of a section, split at its largest dimension, and the resultant of a unit stress."""
    model, resultant = _section_model(shape, case, k_phi)
    h, b = shape[1:3]
    limit = max(h, b)
    minima = _minima(model.load_factor, _sweep(h, b))
    return {"resultant": resultant, "limit": limit, "local": [m for m in minima if m[0] <= limit],
            "distortional": [m for m in minima if m[0] > limit]}


@lru_cache(maxsize=2048)
def load_factor(shape: Shape, case: str, k_phi: float, length: float, tr: float | None = None) -> float:
    """Ordinate of the complete signature curve at a half-wavelength (MPa)."""
    return _section_model(shape, case, k_phi, tr)[0].load_factor(length)


@lru_cache(maxsize=512)
def net_local(shape: Shape, case: str, dh: float, lh: float) -> tuple[float, float, float]:
    """Half-wavelength, load factor and resultant of a unit stress of the net section: the lowest ordinate up to the length of the
    hole."""
    name, h, b, d, t, r, angle = shape
    geometry = with_web_hole(section_geometry(name, h, b, d, t, r, angle), t, dh)
    points = _mesh(geometry)[0]
    void = points.index(next(e.p for e in geometry.midline if isinstance(e, Line) and e.void))
    stress, resultant = _reference(points, t, case, void)
    model = _Model(points, stress, t, void=void)
    first = SHORTEST * min(b, lh)
    lengths = [first * (lh / first) ** (i / (LENGTHS // 2)) for i in range(LENGTHS // 2 + 1)]
    length, factor = min([*_minima(model.load_factor, lengths), (lh, model.load_factor(lh))], key=lambda m: m[1])
    return length, factor, resultant


@lru_cache(maxsize=512)
def distortional_length(shape: Shape, case: str, k_phi: float) -> float | None:
    """Half-wavelength of the minimum of the pure distortional modes; None if they have no minimum above the largest dimension."""
    name, h, b, d, t, _, angle = shape
    model = _Distortional(section_geometry(name, h, b, d, t, 0.0, angle), t, case, k_phi)
    limit = max(h, b)
    lengths = [limit * LONGEST ** (i / (LENGTHS // 2)) for i in range(LENGTHS // 2 + 1)]
    minima = _minima(model.load_factor, lengths)
    return min(minima, key=lambda m: m[1])[0] if minima else None


@lru_cache(maxsize=512)
def distortional_occurs(shape: Shape, case: str) -> bool:
    """False if no half-wavelength of the whole sweep gives the pure distortional modes a positive critical load: the stresses of the
    case do no destabilising work in them. A spring only adds stiffness, so k_phi does not count."""
    name, h, b, d, t, _, angle = shape
    model = _Distortional(section_geometry(name, h, b, d, t, 0.0, angle), t, case, 0.0)
    return any(math.isfinite(model.load_factor(length)) for length in _sweep(h, b))


def _shape(section: SectionProperties) -> Shape:
    d = section.dimensions
    return section.shape, d["H"], d["B"], d["D"], d["t"], d["R"], d["lip_angle"]


def _modulus(section: SectionProperties, case: str) -> float:
    """Area or section modulus of the extreme compression fibre, to give the critical load as a stress."""
    p = section.properties
    c_shape = {"flexure_y_tips_compression": "Sy_tip", "flexure_y_web_compression": "Sy_web"}
    key = {"compression": "A", "flexure_x": "Sx"}.get(case) or (c_shape[case] if section.shape == "C_LIPPED" else "Sy")
    return p[key]


def _item(m: _Member, case: str, factor: float, resultant: float) -> dict[str, Any]:
    load = factor * resultant
    return {"value": load / (1e3 if case == "compression" else 1e6), "stress_MPa": load / _modulus(m.section, case),
            "equation": "2.2 (finite strip)"}


def _local(m: _Member, case: str) -> dict[str, Any]:
    """Without k_phi: the restraint is not counted on in local buckling, as in the analytical solution.

    The complete curve is the lowest load of all the modes at each length. If it has no minimum up to the largest dimension of
    the section, any local mode there has a load not less than the ordinate at that dimension, which is taken (conservative)."""
    shape = _shape(m.section)
    s = signature(shape, case, 0.0)
    declared = m.member.buckling.local_half_wavelength
    if s["local"]:
        length, factor = min(s["local"], key=lambda x: x[1])
        source = "minimum"
    elif declared is not None:
        length, factor, source = declared, load_factor(shape, case, 0.0, declared), "input"
    else:                                                        # the curve only descends: its lowest ordinate up to the limit
        length = s["limit"]
        factor, source = load_factor(shape, case, 0.0, length), "lower_bound"
    out = {**_item(m, case, factor, s["resultant"]), "Lcrl_mm": length, "length_source": source}
    if m.holes is not None:
        lh = m.holes.length
        length, factor, resultant = net_local(shape, case, m.holes.dh, lh)
        out["net"] = {**_item(m, case, factor, resultant), "Lcrl_mm": length, "length_source": "hole" if length == lh else "minimum",
                      "equation": "Commentary 2.2.7 (finite strip of the net section)"}
    return out


def _distortional(m: _Member, case: str) -> dict[str, Any]:
    shape = _shape(m.section)
    s = signature(shape, case, m.k_phi)
    declared = m.member.buckling.distortional_half_wavelength
    lcrd: float | None
    if s["distortional"]:
        lcrd = min(s["distortional"], key=lambda x: x[1])[0]
        source = "minimum"
    elif declared is not None:
        lcrd, source = declared, "input"
    else:
        lcrd, source = distortional_length(shape, case, m.k_phi), "constrained"
        if lcrd is None and not distortional_occurs(shape, case):
            return {"occurs": False, "equation": "2.2 (finite strip)", "decision": "M8-10"}
        if lcrd is None:
            raise IncompleteDataError("the finite strip analysis finds no distortional mode",
                                      details={"missing": ["distortional_half_wavelength"], "decision": "M8-3"})
    ld, lm, lm_source = m.ld(lcrd)
    tr, reduced = m.web_thickness(ld)
    if tr == 0:
        raise RuleNotImplementedError("the hole is longer than the distortional half-wavelength (tr = 0, 2.3.3.3): finite strips without a "
                                      "web are not covered; use the analytical solution", details={"decision": "M9-8", **reduced})
    factor = load_factor(shape, case, m.k_phi, ld, tr if reduced else None)
    if reduced:                                                  # not larger than without holes (M9-11)
        full = load_factor(shape, case, m.k_phi, ld)
        reduced |= {f"{name}_MPa": _item(m, case, x, s["resultant"])["stress_MPa"] for name, x in (("reduced_web", factor),
                                                                                                  ("without_holes", full))}
        factor = min(factor, full)
    return {**_item(m, case, factor, s["resultant"]), "Lcrd_mm": lcrd, "length_source": source,
            "Lm_mm": lm, "Lm_source": lm_source, "Ld_mm": ld, **reduced}


def _available() -> None:
    try:
        import pycufsm.solve.analysis  # noqa: F401
        import scipy.linalg  # noqa: F401
    except ImportError as exc:
        raise IncompleteDataError("finite strip buckling needs the optional extra [fsm]: pip install structurelab-cfs[fsm]",
                                  details={"missing": ["fsm"], "import": str(exc)}) from exc


def finite_strip_buckling(member: MemberInput, section: SectionProperties) -> dict[str, Any]:
    """The analytical result with local and distortional buckling of each bending case replaced by finite strip values."""
    _available()
    m = _Member(member, section)
    out = elastic_buckling(member, section)
    out["source"] = "finite strip (S100-24 Appendix 2.2) for local and distortional; analytical (Appendix 2.3) for global and shear"
    out["finite_strip"] = {"program": "pyCUFSM", "ends": "simply supported", "nodes": len(_mesh(section_geometry(*_shape(section)))[0])}
    for case in CASES:
        for mode, compute in (("local", _local), ("distortional", _distortional)):
            out[case][mode] = _blocked(partial(compute, m, case))
    return out
