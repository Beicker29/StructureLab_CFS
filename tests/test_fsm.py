"""Finite strip buckling (M8a), buckling/fsm.py.

References: signature curves saved by MATLAB CUFSM and the examples of pyCUFSM (tests/oracles/_cufsm.py says where they come from),
the design values of the AISI Direct Strength Method Design Guide (2006) and the curves of the Commentary, Fig. C-2.2.2-2.
"""
import json
import math
from pathlib import Path

import pytest

from cfs_design.buckling import fsm
from cfs_design.codes.aisi_s100_24 import appendix_2 as a2
from cfs_design.sections.thin_walled import gross_properties

from .conftest import execute_payload
from .test_reporting import _report

IN, KSI = 25.4, 6.894757293168
CURVES = json.loads((Path(__file__).parent / "fixtures" / "fsm" / "cufsm.json").read_text(encoding="utf-8"))
C_9CS = ("C_LIPPED", *(v * IN for v in (9, 2.5, 0.773, 0.059, 0.1875)), 90.0)
Z_8ZS = ("Z_LIPPED", *(v * IN for v in (8, 2.25, 0.91, 0.059, 0.1875)), 50.0)


@pytest.mark.parametrize("source, name", [(s, n) for s in ("matlab", "pycufsm") for n in CURVES[s]])
def test_signature_curve_equals_the_other_programs(source, name):
    """Same nodes, stresses and constants: every point of the curve, with the rotational spring where there is one."""
    c = CURVES[source][name]
    model = fsm._Model(tuple(map(tuple, c["points"])), tuple(c["stress"]), c["t"], c["springs"][0][1] if c["springs"] else 0.0,
                       tuple(node for node, _ in c["springs"]), tuple(c["moduli"]))
    for length, factor in c["curve"]:
        assert model.load_factor(length) == pytest.approx(factor, rel=1e-6), length


# Fcr/Fy with Fy = 55 ksi. Guide: the values of the tests of pyCUFSM (Ex. 3.2.1 and the Z with lips); Commentary: Fig. C-2.2.2-2,
# pp. 2-5 and 2-6. Both are printed with two decimals.
@pytest.mark.parametrize("shape, case, mode, guide, commentary", [
    (C_9CS, "compression", "local", 0.12, 0.12), (C_9CS, "compression", "distortional", 0.27, None),
    (C_9CS, "flexure_x", "local", 0.67, 0.67), (C_9CS, "flexure_x", "distortional", 0.85, 0.85),
    (Z_8ZS, "compression", "local", 0.16, 0.16), (Z_8ZS, "compression", "distortional", 0.29, 0.29),
    (Z_8ZS, "flexure_x", "local", 0.85, 0.85), (Z_8ZS, "flexure_x", "distortional", 0.77, 0.76),
])
def test_published_design_values_from_the_dimensions(member_payload, shape, case, mode, guide, commentary):
    name, h, b, d, t, r, angle = shape
    section = {"shape": name, "H": h, "B": b, "D": d, "t": t, "R": r, "lip_angle": angle}
    out = execute_payload({**member_payload, "section": section, "buckling": {"source": "fsm"}})["buckling"]
    ratio = out[case][mode]["stress_MPa"] / (55 * KSI)
    assert ratio == pytest.approx(guide, abs=0.01)
    if commentary is not None:
        assert ratio == pytest.approx(commentary, abs=0.01)


def test_distortional_buckling_without_minimum_depends_on_the_length_chosen():
    """9CS2.5x059 in compression: the curve has no distortional minimum. At the 28.5 in of the Guide the repo reads its 0.27; the
    constrained method gives 31.0 in and 0.278, 7 % above the 0.26 printed in the Commentary (p. 2-5). Known difference, not adjusted."""
    assert fsm.signature(C_9CS, "compression", 0.0)["distortional"] == []
    length = fsm.distortional_length(C_9CS, "compression", 0.0)
    assert length / IN == pytest.approx(31.0, abs=0.1)
    at_guide, own = (fsm.load_factor(C_9CS, "compression", 0.0, x) / (55 * KSI) for x in (28.5 * IN, length))
    assert at_guide == pytest.approx(0.27, abs=0.005) and own == pytest.approx(0.278, abs=0.001)


@pytest.mark.parametrize("dimensions, case, mode, unit, printed, tolerance", [
    ((8, 2, 0.625, 0.0566, 0.0849), "flexure_x", "distortional", KSI, 51.5, 0.003),          # Manual 2013, Example II-5
    ((3.625, 1.625, 0.5, 0.0566, 0.0849), "compression", "distortional", KSI, 55.5, 0.003),  # Manual 2013, Example III-3
    ((9, 2.5, 0.773, 0.059, 0.1875), "flexure_x", "local", 112984.8, 85.5, 0.015),           # Manual 2013, II-15: Mcrl, kip·in
    ((8, 3, 0.81, 0.105, 0.1875), "compression", "distortional", 4448.22, 62.07, 0.01),      # Yu 2019: Pcrd, kip (validation-yu-2019)
])
def test_cufsm_values_printed_in_the_manual_and_in_yu(dimensions, case, mode, unit, printed, tolerance):
    signature = fsm.signature(("C_LIPPED", *(v * IN for v in dimensions), 90.0), case, 0.0)
    factor = min(signature[mode], key=lambda m: m[1])[1]
    assert factor * (1 if unit == KSI else signature["resultant"]) / unit == pytest.approx(printed, rel=tolerance)


def test_example_of_the_commentary_without_a_distortional_minimum():
    """Fig. C-2.2.4-1, p. 2-14: 600S137-54 with P = 0.2Py, M1 = 0.2M1y and M2 = 0.2M2y, web in compression. LFl = 1.08 and LFd = 1.45,
    read on the curve at the half-wavelength of the pure distortional modes, whose minimum is drawn at about 11.6 in and 2.33."""
    shape = ("C_LIPPED", *(v * IN for v in (6, 1.375, 0.375, 0.0566, 0.0849)), 90.0)

    def stress(points):
        axial, x, y = (fsm._reference(points, shape[4], case)[0] for case in ("compression", "flexure_x", "flexure_y_web_compression"))
        farthest = max(map(abs, y))                                       # M2y: first yield, at the lips
        return tuple(50 * KSI * 0.2 * (a + b + c / farthest) for a, b, c in zip(axial, x, y, strict=True))

    points, _ = fsm._mesh(fsm.section_geometry(*shape))
    curve = fsm._Model(points, stress(points), shape[4]).load_factor
    (length, factor), = fsm._minima(curve, [IN * 1.5 * 1.09**i for i in range(36)])
    assert factor == pytest.approx(1.08, abs=0.01) and length < shape[1]
    sharp = fsm.section_geometry(*shape[:5], 0.0, 90.0)
    pure = fsm._Distortional(sharp, shape[4], "compression", 0.0)
    pure.nodes[:, 7] = stress(fsm._mesh(sharp)[0])
    (length, factor), = fsm._minima(pure.load_factor, [IN * 5 * 1.08**i for i in range(25)])
    assert length / IN == pytest.approx(11.6, abs=0.3) and factor == pytest.approx(2.33, abs=0.05)
    assert curve(length) == pytest.approx(1.45, abs=0.01)


@pytest.mark.parametrize("shape", [C_9CS, Z_8ZS])
def test_global_modes_of_the_constrained_base_are_the_classical_ones(shape):
    """The base of the constrained method, checked with the family that has an exact solution: a long column (3 x 3 determinant of
    flexure and torsion, with E/(1 - mu²) because the transverse extension is null). The distortional modes are orthogonal to it."""
    import numpy as np
    from scipy.linalg import eigh

    geometry, t = fsm.section_geometry(*shape[:5], 0.0, shape[6]), shape[4]
    model = fsm._Distortional(geometry, t, "compression", 0.0)
    p = gross_properties(geometry, t)
    length, x, y = 120 * IN, model.nodes[:, 1], model.nodes[:, 2]
    sectorial = np.concatenate(([0.0], np.cumsum(x[:-1] * y[1:] - x[1:] * y[:-1])))
    rigid = np.column_stack((np.ones(model.n), x / 100, y / 100, sectorial / 1e4))[np.cumsum((0, *fsm.STRIPS))]
    modes = (model.warping + model.plane * length / math.pi) @ rigid
    k, kg = model.matrices(length)
    found = 1 / eigh(modes.T @ kg @ modes, modes.T @ k @ modes, eigvals_only=True)[::-1][:3]
    pe, a, xo, yo = math.pi**2 * a2.E / (1 - a2.MU**2) / length**2, p["A"], p["xo"], p["yo"]
    stiffness = [[pe * p["Iy"], pe * p["Ixy"], 0], [pe * p["Ixy"], pe * p["Ix"], 0], [0, 0, a2.G * p["J"] + pe * p["Cw"]]]
    load = [[a, 0, a * yo], [0, a, -a * xo], [a * yo, -a * xo, p["Ix"] + p["Iy"] + a * (xo**2 + yo**2)]]
    assert found == pytest.approx(eigh(stiffness, load, eigvals_only=True), rel=0.012)


def test_uniformly_compressed_plate_limit():
    """A flat strip simply supported on its ends only buckles as a wide column: σ = π²E/[12(1 − μ²)](t/L)² for a very wide plate."""
    t, width, length = 2.0, 4000.0, 100.0
    points = tuple((width * i / 40, 0.0) for i in range(41))
    factor = fsm._Model(points, (1.0,) * 41, t).load_factor(length)
    lower, upper = math.pi**2 * a2.E / 12 * (t / length)**2, math.pi**2 * a2.E / (12 * (1 - a2.MU**2)) * (t / length)**2
    assert lower < factor < upper


def _fsm(member_payload, **buckling):
    return {**member_payload, "flexure": {"Cb": 1.0, "twisting_prevented": True}, "buckling": {"source": "fsm", **buckling}}


def test_global_and_shear_stay_analytical(member_payload):
    """M8-2."""
    numeric = execute_payload(_fsm(member_payload))["buckling"]
    analytical = execute_payload({**_fsm(member_payload), "buckling": {}})["buckling"]
    assert numeric["shear"] == analytical["shear"]
    for case in ("compression", "flexure_x"):
        assert numeric[case]["global"] == analytical[case]["global"]
        assert numeric[case]["local"]["value"] != analytical[case]["local"]["value"]


def test_z_about_y_has_local_and_distortional_and_no_global(member_payload):
    b = execute_payload({**_fsm(member_payload), "section": {"name": "PHR Z203x67x19-2.0"}})["buckling"]["flexure_y_tips_compression"]
    assert b["local"]["value"] > 0 and b["distortional"]["value"] > 0
    assert b["global"]["error"]["details"]["decision"] == "D8"


def test_web_in_compression_has_no_distortional_mode(member_payload):
    """M8-10. Free edges of the flanges and lips in tension: no half-wavelength gives the pure distortional modes a positive load."""
    b = execute_payload({**_fsm(member_payload), "section": {"name": "PHR C203x67x19-2.0"}})["buckling"]["flexure_y_web_compression"]
    assert b["local"]["value"] > 0
    assert b["distortional"] == {"occurs": False, "equation": "2.2 (finite strip)", "decision": "M8-10"}


@pytest.mark.parametrize("case", ["compression", "flexure_x", "flexure_y_tips_compression"])
def test_the_distortional_mode_occurs_in_the_other_cases(case):
    assert fsm.distortional_occurs(C_9CS, case) and not fsm.distortional_occurs(C_9CS, "flexure_y_web_compression")


def test_a_missing_minimum_is_not_an_absent_mode(member_payload, monkeypatch):
    """Without a minimum but with positive loads the mode exists: INCOMPLETE, as decided in M8-3."""
    monkeypatch.setattr(fsm, "distortional_length", lambda *a: None)
    b = execute_payload({**_fsm(member_payload), "section": {"name": "PHR C254x67x18-1.5"}})["buckling"]
    assert b["compression"]["distortional"]["error"]["code"] == "INCOMPLETE_DATA"


def test_flexure_with_the_web_in_compression_is_limited_by_global_and_local(member_payload, validated_material):
    """M8-10: F4 sets no limit with finite strips; the analytical solution stays INCOMPLETE (D8)."""
    cases = {"cases": [{"name": "c", "Muy": -0.2}]}
    check = execute_payload({**_fsm(member_payload), **cases})["cases"][0]["checks"][0]
    r = check["result"]
    assert check["status"] == "PASS" and r["F4"] == {"occurs": False, "equation": "2.2 (finite strip)", "decision": "M8-10"}
    assert check["capacity"] == pytest.approx(0.90 * min(r["F2"]["Mne_kNm"], r["F3"]["Mnl_kNm"]))
    analytical = execute_payload({**_fsm(member_payload), **cases, "buckling": {}})["cases"][0]["checks"][0]
    assert analytical["status"] == "INCOMPLETE" and analytical["result"]["missing_obligations"] == ["F4"]


def test_thick_section_takes_a_lower_bound_for_local_buckling():
    shape = ("C_LIPPED", 100.0, 50.0, 15.0, 3.0, 5.0, 90.0)
    assert fsm.signature(shape, "flexure_x", 0.0)["local"] == []
    bound = fsm.load_factor(shape, "flexure_x", 0.0, 100.0)
    assert all(fsm.load_factor(shape, "flexure_x", 0.0, length) >= bound for length in (15.0, 30.0, 50.0, 75.0, 90.0))


def test_rotational_stiffness_raises_only_distortional_and_ignores_lm(member_payload):
    """M8-6 and A2-1: with k_phi, Lm = Lcrd."""
    free = execute_payload(_fsm(member_payload))["buckling"]["flexure_x"]
    held = execute_payload(_fsm(member_payload, k_phi=1500.0, Lm=100.0))["buckling"]["flexure_x"]
    assert held["distortional"]["value"] > free["distortional"]["value"] and held["local"] == free["local"]
    assert held["distortional"]["Ld_mm"] == held["distortional"]["Lcrd_mm"] and "A2-1" in held["distortional"]["Lm_source"]


def test_short_lm_reads_the_curve_at_lm(member_payload):
    free = execute_payload(_fsm(member_payload))["buckling"]["flexure_x"]["distortional"]
    braced = execute_payload(_fsm(member_payload, Lm=0.8 * free["Lcrd_mm"]))["buckling"]["flexure_x"]["distortional"]
    assert braced["Ld_mm"] == pytest.approx(0.8 * free["Lcrd_mm"]) and braced["value"] > free["value"]


def test_declared_half_wavelength_only_where_the_curve_has_no_minimum(member_payload):
    """M8-3: a declared length never replaces a minimum, which would raise the load."""
    payload = {**_fsm(member_payload, distortional_half_wavelength=900.0), "section": {"name": "PHR C254x67x18-1.5"}}
    b = execute_payload(payload)["buckling"]
    assert b["flexure_x"]["distortional"]["length_source"] == "minimum"
    assert (b["compression"]["distortional"]["length_source"], b["compression"]["distortional"]["Lcrd_mm"]) == ("input", 900.0)


@pytest.mark.parametrize("changes", [{}, {"section": {"name": "PHR Z203x67x19-2.0"}}], ids=["C", "Z"])
def test_design_and_report_with_finite_strips(member_payload, tmp_path, validated_material, changes):
    """The substitutions of the report are checked in test_reporting.py."""
    blocks, result = _report(member_payload, tmp_path, [{"x": 0.0, "P": -5.0, "M3": 0.5}], buckling={"source": "fsm"}, **changes)
    checks = {c["check"]: c["status"] for c in result["cases"][0]["checks"]}
    assert checks["compression"] == checks["flexure_x"] == "PASS"
    text = json.dumps(blocks, ensure_ascii=False)
    assert "franjas finitas" in text and "mínimo de la curva de pandeo" in text
