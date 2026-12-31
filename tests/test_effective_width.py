"""Effective Width Method (M7), AISI S100-24 Appendix 1, E3.1, F2.1 and F3.1.

No independent oracle yet (DC-10): hand checks of the transcribed equations, limiting cases, equilibrium of the effective section
integrated by strips, statuses and decisions M7-1 to M7-5. The contrast with worked examples is in tests/contrast.
"""
import math

import pytest

from cfs_design.codes.aisi_s100_24 import appendix_1 as a1
from cfs_design.codes.aisi_s100_24 import compression as e
from cfs_design.codes.aisi_s100_24 import flexure as f
from cfs_design.domain import applicability, effective_width
from cfs_design.errors import OutOfMethodScopeError, RuleNotImplementedError
from cfs_design.models import SectionInput
from cfs_design.sections import catalog, resolve_section, section_geometry
from cfs_design.sections.effective import Gap, effective_section

from .conftest import execute_payload

C = {"shape": "C_LIPPED", "H": 203.2, "B": 63.5, "D": 15.9, "t": 1.519, "R": 3.2}
Z = {"shape": "Z_LIPPED", "H": 203.2, "B": 67, "D": 19, "t": 1.5, "R": 4, "lip_angle": 50}
STOCKY = {"shape": "C_LIPPED", "H": 80, "B": 40, "D": 15, "t": 4.0, "R": 4}


def _section(**dims):
    return resolve_section(SectionInput(**dims))


@pytest.fixture
def member(member_payload, validated_material):
    return {**member_payload, "method": "EWM", "flexure": {"Cb": 1.0, "twisting_prevented": True}, "buckling": {"Lm": 1000}}


def _checks(payload, **case):
    return {c["check"]: c for c in execute_payload({**payload, "cases": [{"name": "c", **case}]})["cases"][0]["checks"]}


# --- equations of Appendix 1 -------------------------------------------------------------------------------------------

def test_reduction_is_continuous_at_0_673():
    assert a1.reduction(0.673) == 1.0
    assert a1.reduction(0.673 + 1e-9) == pytest.approx(1.0, abs=3e-4)
    assert a1.reduction(2.0) == pytest.approx((1 - 0.11) / 2)


def test_plate_slenderness_by_hand():
    """λ = 1.052/√k (w/t) √(f/E), the older form of Eqs. 1.1-3 and 1.1-4."""
    lam = a1.slenderness(300.0, a1.fcrl(4.0, 1.5, 150.0))
    assert lam == pytest.approx(1.052 / 2 * 100 * math.sqrt(300 / 203000), rel=1e-3)


def test_web_parts_by_branch():
    assert a1.web_effective_parts(100, 1.0, 3) == (25.0, 50.0)                              # Eqs. 1.1.2-3, -4
    b1, b2 = a1.web_effective_parts(100, 0.2, 3)
    assert b1 == pytest.approx(100 / 3.2) and b1 + b2 == pytest.approx(100)                 # Eq. 1.1.2-5
    b1, b2 = a1.web_effective_parts(100, 1.0, 5)
    assert (b1, b2) == (25.0, 25.0)                                                         # Eqs. 1.1.2-6, -7


def test_edge_stiffened_flange_by_hand():
    s = a1.s_parameter(203000 / 1.28**2)                                                    # S = 1.28²
    assert s == pytest.approx(1.28**2)
    assert a1.adequate_inertia(0.328 * 30, 30, 2) == 0
    assert a1.adequate_inertia(30, 30, 1) == pytest.approx(min(399 * 0.672**3, 120))
    assert a1.adequate_inertia(60, 30, 1) == pytest.approx(235)                             # the cap 115(w/t)/S + 5
    assert a1.lip_inertia(12, 1, 90) == pytest.approx(144) and a1.lip_inertia(12, 1, 30) == pytest.approx(36)
    assert a1.lip_exponent(30, 30) == pytest.approx(1 / 3) and a1.lip_exponent(0.328 * 30, 30) == pytest.approx(0.5)
    assert a1.k_edge_stiffened(0.2, 1, 0.4) == 4.0 and a1.k_edge_stiffened(0.2, 0, 0.4) == 0.43
    assert a1.k_edge_stiffened(0.25, 0.5, 0.4) == pytest.approx(a1.k_edge_stiffened(0.25 + 1e-12, 0.5, 0.4))
    assert a1.k_edge_stiffened(0.8, 1, 0.4) == pytest.approx(0.82 + 0.43)
    assert a1.flange_effective_parts(40, 0.5) == (10.0, 30.0)


def test_fn_f2_1_branches():
    assert f.fn_ewm(300, 2.78 * 300) == 300
    assert f.fn_ewm(300, 2.78 * 300 - 1e-6) == pytest.approx(300, rel=1e-3)
    assert f.fn_ewm(300, 300) == pytest.approx(10 / 9 * 300 * (1 - 10 / 36))
    assert f.fn_ewm(300, 0.56 * 300 + 1e-6) == pytest.approx(0.56 * 300, rel=1e-2)
    assert f.fn_ewm(300, 100) == 100


# --- effective section -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("dims", [C, Z], ids=["C", "Z"])
def test_removing_nothing_gives_the_gross_section(dims):
    s = _section(**dims)
    p, d = s.properties, s.dimensions
    g = section_geometry(s.shape, *(d[k] for k in ("H", "B", "D", "t", "R", "lip_angle")))
    out = effective_section(g, d["t"], p["A"], p["Ix"], 0.0, [Gap(2, 10.0, 10.0), Gap(1, 5.0, 4.0)])
    assert (out.A, out.Ix, out.yc, out.x_shift) == (p["A"], p["Ix"], 0, 0)


def _strips(section, effective, stress):
    """N and M of `stress(y)` over the effective section, by thin strips of every flat and corner (independent of effective.py)."""
    d, el = section.dimensions, effective["elements"]
    g = section_geometry(section.shape, *(d[k] for k in ("H", "B", "D", "t", "R", "lip_angle")))
    n = m = 0.0
    flats = {0: "lip", 2: "flange", 4: "web"}                                               # parts of the compressed half
    for index, line in enumerate(g.midline):
        for i in range(4000):
            u = (i + 0.5) / 4000
            if index % 2:                                                                   # corner, on its midline
                phi = line.phi0 + u * line.sweep
                y, da = line.cy + line.r * math.sin(phi), line.r * abs(line.sweep) / 4000 * d["t"]
            else:
                length = math.dist(line.p, line.q)
                s, y, da = u * length, line.p[1] + u * (line.q[1] - line.p[1]), length / 4000 * d["t"]
                kind = flats.get(index)
                if kind == "lip" and s < length - el["lip"]["ds_mm"]:
                    continue
                if kind == "flange" and el["flange"]["b1_mm"] < s < length - el["flange"]["b2_mm"]:
                    continue
                if kind == "web" and el["web"]["b1_mm"] < s < el["web"]["b1_mm"] + el["web"]["ineffective_mm"]:
                    continue
            n += stress(y) * da
            m += stress(y) * y * da
    return n, m


@pytest.mark.parametrize("dims", [C, Z], ids=["C", "Z"])
def test_flexure_section_is_in_equilibrium(dims):
    """Stresses linear from Fn at the compression fiber: ΣN = 0 at the converged axis and M = Sec·Fn."""
    fn = 340.0
    s = _section(**dims)
    out = effective_width.flexure_x_section(s, fn)
    top, yc = s.dimensions["H"] / 2, s.dimensions["H"] / 2 - out["ycg_mm"]
    n, m = _strips(s, out, lambda y: fn * (y - yc) / (top - yc))
    assert abs(n) < 2e-3 * fn * out["Ae_mm2"]
    assert m == pytest.approx(out["Sec_mm3"] * fn, rel=3e-3)
    assert yc < 0 and out["Sec_mm3"] < s.properties["Sx"] and out["Set_mm3"] > out["Sec_mm3"]
    web = out["elements"]["web"]
    assert not web["fully_effective"] and web["psi"] < 1


def test_compression_area_by_hand():
    s = _section(**C)
    out = effective_width.compression_section(s, 200.0)
    el, t = out["elements"], 1.519
    lost = (el["web"]["w_mm"] - el["web"]["b_mm"]) + 2 * (el["flange"]["w_mm"] - el["flange"]["b_mm"]) \
        + 2 * (el["lip"]["w_mm"] - el["lip"]["ds_mm"])
    assert out["Ae_mm2"] == pytest.approx(s.properties["A"] - lost * t, rel=1e-12)
    assert el["web"]["k"] == 4.0 and el["lip"]["k"] == 0.43 and out["centroid_shift_mm"] > 0   # the web loses most (M7-5)
    assert effective_width.compression_section(_section(**Z), 200.0)["centroid_shift_mm"] == pytest.approx(0, abs=1e-9)


def test_stocky_section_is_fully_effective():
    s = _section(**STOCKY)
    assert effective_width.compression_section(s, 340.0)["Ae_mm2"] == pytest.approx(s.properties["A"], rel=1e-12)
    bending = effective_width.flexure_x_section(s, 340.0)
    assert bending["Sec_mm3"] == pytest.approx(s.properties["Sx"], rel=1e-12) and bending["Sec_Sx"] == pytest.approx(1)


def test_every_catalog_section_converges_and_weakens_with_stress():
    for name, entry in catalog.catalog().items():
        if entry.t_design is None:
            continue
        s = _section(name=name)
        low, high = (effective_width.flexure_x_section(s, fn) for fn in (150.0, 379.0))
        assert high["Sec_mm3"] <= low["Sec_mm3"] <= s.properties["Sx"] * (1 + 1e-5), name     # catalog Sx is rounded
        assert high["iterations"] < 100, name
        a_low, a_high = (effective_width.compression_section(s, fn)["Ae_mm2"] for fn in (150.0, 379.0))
        assert a_high <= a_low <= s.properties["A"] * (1 + 1e-12), name


# --- checks ------------------------------------------------------------------------------------------------------------

def test_compression_capacity(member):
    check = _checks(member, Pu=10.0)["compression"]
    r = check["result"]
    fn, ae = r["E2"]["Fn_MPa"], r["E3"]["effective"]["Ae_mm2"]
    assert r["E3"]["Pnl_kN"] == pytest.approx(ae * fn / 1e3) == pytest.approx(e.pnl_ewm(ae, fn, 1e9) / 1e3)
    assert check["status"] == "PASS" and check["method"] == "EWM"
    assert check["capacity"] == pytest.approx(0.85 * min(r["E2"]["Pne_kN"], r["E3"]["Pnl_kN"], r["E4"]["Pnd_kN"]))


@pytest.mark.parametrize("section", [C, Z], ids=["C", "Z"])
def test_flexure_capacity(member, section):
    check = _checks({**member, "section": section}, Mux=2.0)["flexure_x"]
    r = check["result"]
    fn, eff = r["F2"]["Fn_MPa"], r["F3"]["effective"]
    assert r["F2"]["Mne_kNm"] == pytest.approx(r["Sf_mm3"] * fn / 1e6)
    assert r["F3"]["Mnl_kNm"] == pytest.approx(eff["Sec_mm3"] * fn / 1e6)
    assert check["capacity"] == pytest.approx(0.90 * min(r["F2"]["Mne_kNm"], r["F3"]["Mnl_kNm"], r["F4"]["Mnd_kNm"]))
    assert check["status"] == "PASS"


def test_e2_and_distortional_do_not_depend_on_the_method(member):
    both = execute_payload({**member, "method": "both", "cases": [{"name": "c", "Pu": 10.0, "Mux": 2.0}]})["cases"][0]["checks"]
    for name, same in (("compression", ("E2", "E4")), ("flexure_x", ("F4",))):
        dsm, ewm = (next(c for c in both if c["check"] == name and c["method"] == m)["result"] for m in ("DSM", "EWM"))
        assert all(dsm[key] == ewm[key] for key in same)


def test_braced_moment_uses_fy(member):
    h2 = _checks(member, Mux=2.0, Vuy=3.0)["interaction_H2_web"]
    m = h2["result"]["Malo"]
    assert h2["status"] == "PASS" and m["effective"]["f_MPa"] == m["Fy_MPa"] == 340
    assert m["Malo_kNm"] == pytest.approx(0.9 * m["effective"]["Sec_mm3"] * 340 / 1e6)


@pytest.mark.parametrize("muy", [0.1, -0.1])
def test_bending_about_y_is_not_covered(member, muy):
    """M7-1: INCOMPLETE by EWM, for the check and for its interactions; DSM still gives the lips-in-compression case."""
    checks = _checks(member, Mux=1.0, Muy=muy, Vux=0.1)
    for name in ("flexure_y", "interaction_H1", "interaction_H2_flanges"):
        assert checks[name]["status"] == "INCOMPLETE" and checks[name]["capacity"] is None
    assert checks["flexure_y"]["errors"][0]["details"]["decision"] == "M7-1" and checks["flexure_x"]["status"] == "PASS"


def test_missing_cb_blocks_the_ewm(member):
    check = _checks({**member, "flexure": {"twisting_prevented": True}}, Mux=1.0)["flexure_x"]
    assert check["status"] == "INCOMPLETE" and check["result"]["missing_obligations"] == ["F2", "F3"]


# --- limits ------------------------------------------------------------------------------------------------------------

def test_ewm_column_of_table_b4_1():
    assert applicability.ewm_limits(True)["b_t"][0] == 90 and applicability.ewm_limits(False)["b_t"][0] == 60
    assert (applicability.ewm_limits(True)["R_t"][0], applicability.ewm_limits(True)["Fy"][0]) == (10, 552)
    assert all(applicability.ewm_limits(True)[k][0] <= limit for k, (limit, _) in applicability.DSM_LIMITS.items())


def test_b_t_limit_depends_on_the_lip(member):
    """b/t ≈ 73: outside with a weak lip (60), inside with an adequate one (90); DSM allows 160."""
    weak = {**C, "B": 120, "D": 16}
    checks = execute_payload({**member, "method": "both", "section": weak, "cases": [{"name": "c", "Mux": 0.5}]})["cases"][0]["checks"]
    dsm, ewm = checks
    assert dsm["status"] == "PASS" and ewm["status"] == "OUT_OF_METHOD_SCOPE"
    assert ewm["errors"][0]["details"]["violations"][0]["variable"] == "b_t"
    assert ewm["errors"][0]["details"]["violations"][0]["limit"] == 60
    adequate = _checks({**member, "section": {**C, "B": 120, "D": 35}}, Mux=0.5)["flexure_x"]
    assert adequate["result"]["lip_adequate"] and adequate["status"] == "PASS"


def test_bend_radius_over_10_t(member):
    check = _checks({**member, "section": {**C, "R": 17, "D": 25}}, Pu=1.0)["compression"]
    assert check["status"] == "OUT_OF_METHOD_SCOPE" and check["errors"][0]["details"]["violations"][0]["variable"] == "R_t"


def test_table_1_3_1_limits():
    with pytest.raises(OutOfMethodScopeError) as error:
        effective_width.compression_section(_section(**{**Z, "lip_angle": 35}), 200)
    assert error.value.details["violations"] == [{"variable": "theta", "value": 35.0, "minimum": 40.0}]
    with pytest.raises(OutOfMethodScopeError) as error:
        effective_width.flexure_x_section(_section(**{**C, "D": 48}), 200)
    assert error.value.details["violations"][0]["variable"] == "D_w"


@pytest.mark.parametrize("dims", [{**STOCKY, "D": 20}, {**STOCKY, "shape": "Z_LIPPED", "lip_angle": 35}])
def test_table_1_3_1_does_not_limit_a_flange_that_needs_no_stiffener(dims):
    """OR-1: for w/t ≤ 0.328S (1.3, p. 1-12) b = w, without the k of Table 1.3-1."""
    s = _section(**dims)
    assert s.dimensions["D"] / s.elements["b"] > 0.8 or s.dimensions["lip_angle"] < 40
    out = effective_width.compression_section(s, 230)
    assert out["elements"]["flange"]["stiffener_needed"] is False and out["Ae_mm2"] == pytest.approx(s.properties["A"])
    assert effective_width.flexure_x_section(s, 230)["Sec_mm3"] == pytest.approx(s.properties["Sx"])


def test_lip_reaching_the_tension_side_is_not_implemented():
    with pytest.raises(RuleNotImplementedError):
        effective_width.flexure_x_section(_section(shape="C_LIPPED", H=80, B=70, D=45, t=1.5, R=3), 200)
