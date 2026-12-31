"""Web holes (M9): input, net section, limits, decisions M9-1 to M9-11 and published examples. The equations are in the independent
oracle (tests/oracles/holes.py, compared in test_oracles.py). Decisions in docs/chapter-holes.md."""
import math

import pytest

from cfs_design.buckling import member_buckling
from cfs_design.codes.aisi_s100_24 import shear as g3
from cfs_design.errors import ValidationError
from cfs_design.execution import parse_member
from cfs_design.models import HolesInput
from cfs_design.sections import resolve_section

from .conftest import execute_payload

IN, KIP_IN = 25.4, 4448.2216152605 * 25.4 / 1e6                      # kip-in in kN·m
SLOTTED = {"shape": "slotted", "dh": 38.1, "Lh": 101.6, "s": 609.6, "end_distance": 254}
CIRCULAR = {"shape": "circular", "dh": 50, "s": 700, "end_distance": 254}
RECTANGULAR = {**SLOTTED, "shape": "rectangular", "corner_radius": 5}
POINT = {"x": 0, "N": 80, "load_case": "EOF", "fastened": True, "end_distance": 20, "hole_distance": 100}
Z = {"shape": "Z_LIPPED", "H": 203, "B": 67, "D": 19, "t": 2.0, "R": 4, "lip_angle": 50}
FORCES = {"compression": {"Pu": 5.0}, "tension": {"Pu": -5.0}, "flexure_x": {"Mux": 0.5}, "shear_y": {"Vuy": 1.0}}


@pytest.fixture
def run(member_payload, validated_material):
    """Result of a case with the given forces, on the C of member_payload with `holes`."""
    def _run(forces, holes=SLOTTED, **changes):
        payload = {**member_payload, "flexure": {"Cb": 1.0, "twisting_prevented": True}, "tension": {"Anet_Ag": 1.0},
                   "web_crippling": [], "holes": holes, **changes}
        return execute_payload({**payload, "cases": [{"name": "c", **forces}]})
    return _run


def _check(result, name):
    return next(c for c in result["cases"][0]["checks"] if c["check"] == name)


def _bearing(run, holes=SLOTTED, **point):
    data = {**POINT, **point}
    data = {k: v for k, v in data.items() if v is not None}
    changes = {k: data.pop(k) for k in ("section",) if k in data}
    return _check(run({"Vuy": 1.0, "bearing": {"point": data, "Pw": 1.0, "source": "test"}}, holes, web_crippling=[data], **changes),
                  "web_crippling")


# --- input ---------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("changes, message", [
    ({"shape": "circular", "corner_radius": None}, "only its diameter"), ({"Lh": None}, "needs its length"),
    ({"Lh": 30}, "runs along the member"), ({"corner_radius": 5}, "only for rectangular"), ({"single": True}, "exactly one"),
    ({"s": None}, "exactly one"), ({"s": 100}, "larger than their length")])
def test_inconsistent_holes_are_invalid(member_payload, changes, message):
    with pytest.raises(ValidationError) as error:
        parse_member({**member_payload, "holes": {**SLOTTED, **changes}})
    assert message in str(error.value.to_dict())


def test_hole_distance_needs_the_holes(member_payload):
    with pytest.raises(ValidationError) as error:
        parse_member({**member_payload, "web_crippling": [POINT]})
    assert "needs the block" in str(error.value.to_dict())


# --- net section and averages ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("section", [None, Z])
def test_net_section_is_the_gross_one_without_the_strip_of_the_hole(member_payload, section):
    """By hand: Anet = Ag − dh·t and Ix,net = Ix − t·dh³/12; and a hole of no depth changes nothing."""
    member = parse_member({**member_payload, **({"section": section} if section else {})})
    for dh in (1e-9, 60.0):
        resolved = resolve_section(member.section, HolesInput(shape="circular", dh=dh, single=True))
        gross, net, t = resolved.properties, resolved.net, resolved.dimensions["t"]
        assert net["A"] == pytest.approx(gross["A"] - dh * t, rel=1e-9)
        assert net["Ix"] == pytest.approx(gross["Ix"] - t * dh**3 / 12, rel=1e-9)
        if dh < 1:
            assert net == pytest.approx({k: gross[k] for k in net}, rel=1e-8, abs=1e-3)


def test_single_hole_weighs_as_one_every_half_unbraced_length(run):
    holes = {k: v for k, v in SLOTTED.items() if k != "s"} | {"single": True}
    data = run({"Pu": 5.0}, holes)["buckling"]["holes"]
    assert data["s_mm"] == 500 and "half the shortest unbraced length" in data["s_source"]


# --- decisions --------------------------------------------------------------------------------------------------------------

def test_m9_9_shear_takes_the_lesser_kv_of_the_row(run):
    single = {k: v for k, v in SLOTTED.items() if k != "s"} | {"single": True}
    row, one = (_check(run({"Vuy": 1.0}, holes), "shear_y")["result"]["hole"] for holes in (SLOTTED, single))
    far = g3.kv_hole(row["dh_mm"], 193.762, math.inf, 63.5)
    assert row["kv_first_hole"] == one["kv"] == one["kv_first_hole"] > row["kv"] == pytest.approx(far, rel=1e-9)
    assert row["Vn_kN"] < one["Vn_kN"]


def test_shear_is_the_lesser_of_the_web_and_the_hole(run):
    result = _check(run({"Vuy": 1.0}), "shear_y")
    r = result["result"]
    assert result["capacity"] == pytest.approx(0.90 * r["hole"]["Vn_kN"]) and r["hole"]["Vn_kN"] < r["Vn_kN"]


def test_m9_10_amplifier_uses_the_average_inertia(run, member_payload):
    etabs = {**member_payload["etabs"], "analysis": "p_delta"}
    forces = {"Pu": 5.0, "Mux": 0.5}
    hole, full = (_check(run(forces, h, etabs=etabs), "flexure_x")["result"]["required_moments"]["x"]["Pe1_kN"] for h in (SLOTTED, None))
    result = run(forces, etabs=etabs)
    ratio = result["buckling"]["holes"]["average"]["Ix"] / result["section"]["properties"]["Ix"]
    assert hole / full == pytest.approx(ratio) and ratio < 1


@pytest.mark.parametrize("declared, governs", [(1.0, "hole"), (0.5, "declared")])
def test_m9_7_rupture_takes_the_smaller_net_area(run, declared, governs):
    result = run({"Pu": -5.0}, tension={"Anet_Ag": declared})
    d3 = _check(result, "tension")["result"]["D3"]
    areas = {"hole": result["section"]["net"]["A"], "declared": declared * result["section"]["properties"]["A"]}
    assert d3["Anet_mm2"] == pytest.approx(areas[governs]) == pytest.approx(min(areas.values()))


@pytest.mark.parametrize("source, lm, capped", [("analytical", 100, True), ("analytical", None, False),
                                                ("fsm", 110, False), ("fsm", None, False)])
def test_m9_11_fcrd_is_not_larger_than_without_holes(run, source, lm, capped):
    """The literal Eq. 2.3.3.3-1 reduces also the geometric stiffness of the web, and with a short Lm Fcrd would rise. On the curve of the
    finite strips a thinner web gives less in these cases."""
    buckling = {"source": source, **({"Lm": lm} if lm else {})}
    item, full = (run({"Pu": 5.0}, h, buckling=buckling)["buckling"]["compression"]["distortional"] for h in (SLOTTED, None))
    assert item["without_holes_MPa"] == pytest.approx(full["stress_MPa"])
    assert (item["reduced_web_MPa"] > full["stress_MPa"]) is capped
    assert item["stress_MPa"] == pytest.approx(full["stress_MPa"] if capped else item["reduced_web_MPa"])
    assert item["value"] <= full["value"] * (1 + 1e-12)


def test_moment_strength_of_h2_is_that_of_f3_when_the_member_does_not_buckle(run):
    result = run({"Mux": 0.5, "Vuy": 1.0}, lengths={"Lx": 200, "Ly": 200, "Lz": 200})
    f3, malo = _check(result, "flexure_x")["result"]["F3"], _check(result, "interaction_H2_web")["result"]["Malo"]
    assert f3["Mne_bar_kNm"] == pytest.approx(malo["My_kNm"]) and malo["Mnlo_kNm"] == pytest.approx(f3["Mnl_kNm"])
    assert malo["Mnlo_kNm"] <= malo["Mnl_gross_kNm"]


@pytest.mark.parametrize("dh, changes", [(38.1, False), (90.0, True)])
def test_m9_4_a_small_hole_does_not_change_the_effective_web_in_bending(run, dh, changes):
    """1.1.3(a), p. 1-6: dh/h < 0.38 as if there were no hole; circular holes, whose limits allow both."""
    holes = {"shape": "circular", "dh": dh, "s": 700, "end_distance": 254}
    lengths = {"Lx": 200, "Ly": 200, "Lz": 200}
    hole, full = (_check(run({"Mux": 0.5}, h, method="EWM", lengths=lengths), "flexure_x")["result"]["F3"] for h in (holes, None))
    assert (hole["Mnl_kNm"] < full["Mnl_kNm"] * 0.999) is changes


# --- what is not covered -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name, status, message, changes", [
    ("shear_y", "INCOMPLETE", "web_at_hole", {"section": Z}),
    ("flexure_x", "INCOMPLETE", "not Z-sections", {"section": Z, "method": "EWM"}),
    ("shear_y", "INCOMPLETE", "web_at_hole", {"holes": {**SLOTTED, "end_distance": None}}),
    ("shear_y", "INCOMPLETE", "corner radius", {"holes": {**RECTANGULAR, "corner_radius": None}}),
    ("compression", "INCOMPLETE", "first hole is needed", {"holes": {**SLOTTED, "end_distance": None}, "method": "EWM"}),
    ("flexure_x", "INCOMPLETE", "tr = 0", {"buckling": {"source": "fsm", "Lm": 100}})])
def test_cases_without_a_rule_or_data_are_blocked(run, name, status, message, changes):
    check = _check(run(FORCES[name], **changes), name)
    assert check["status"] == status and check["capacity"] is None and message in str(check["errors"])


@pytest.mark.parametrize("name, variable, changes", [
    ("shear_y", "dh_h", {"holes": {**CIRCULAR, "dh": 160}}), ("shear_y", "Lh_dh", {"holes": {**SLOTTED, "Lh": 120}}),
    ("shear_y", "hole_clear_mm", {"holes": {**SLOTTED, "s": 550}}),
    ("shear_y", "hole_radius_t", {"holes": {**RECTANGULAR, "corner_radius": 3}}),
    ("shear_y", "Lh_a", {"holes": {**SLOTTED, "end_distance": 1}}),
    ("compression", "w_t", {"holes": CIRCULAR, "method": "EWM"}),
    ("compression", "hole_s_mm", {"holes": {**SLOTTED, "s": 600}, "method": "EWM"}),
    ("compression", "hole_end_mm", {"holes": {**SLOTTED, "end_distance": 250}, "method": "EWM"}),
    ("compression", "dh_mm", {"holes": {**SLOTTED, "dh": 64}, "method": "EWM"}),
    ("flexure_x", "Lh_mm", {"holes": {**SLOTTED, "Lh": 115}, "method": "EWM"}),
    ("flexure_x", "dh_mm", {"holes": {**CIRCULAR, "dh": 14}, "method": "EWM"})])
def test_a_hole_outside_the_limits_is_out_of_scope_with_its_variable(run, name, variable, changes):
    """G3 (p. 58), 1.1.1 (p. 1-3) and 1.1.3 (p. 1-6)."""
    check = _check(run(FORCES[name], **changes), name)
    assert check["status"] == "OUT_OF_METHOD_SCOPE", check["errors"]
    assert variable in [v["variable"] for e in check["errors"] for v in e["details"]["violations"]]


@pytest.mark.parametrize("point, status, message", [
    ({"hole_distance": None}, "INCOMPLETE", "hole_distance"), ({"hole_distance": -1}, "INCOMPLETE", "bearing stiffener"),
    ({"load_case": "ETF", "end_distance": 0}, "INCOMPLETE", "one-flange"), ({"section": Z}, "INCOMPLETE", "not Z-sections"),
    ({"N": 25}, "OUT_OF_METHOD_SCOPE", "N_mm"), ({"hole_distance": 0}, "PASS", "")])
def test_web_crippling_next_to_a_hole(run, point, status, message):
    """G6 (p. 65). A hole that touches the edge of the bearing, x = 0, is still covered."""
    check = _bearing(run, **point)
    assert check["status"] == status and message in str(check["errors"])


# --- published examples with finite strips -------------------------------------------------------------------------------------

@pytest.mark.parametrize("dims, mcrl, mcrl_net, mcrd, lcrd, tr", [
    ((5.5, 1.625, 0.5, 0.0346, 0.0764), 17.6, 9.60, 20.5, 16.6, 0.0311),      # Manual AISI 2013, Example II-14
    ((6.0, 1.625, 0.5, 0.0451, 0.0712), 1.45 * 25.648, 19.9, 1.46 * 25.648, None, 0.04016)])      # Yu 2019, Example 4.11
def test_finite_strips_of_the_published_examples_with_punchouts(member_payload, dims, mcrl, mcrl_net, mcrd, lcrd, tr):
    """C with 1.5 x 4.5 in punchouts at 24 in, moments in kip-in. Both programs model the net section without any restraint, as here.
    Mcrd of the Manual comes with its own half-wavelength, chosen on another curve."""
    h, b, d, t, r = (v * IN for v in dims)
    member = parse_member({**member_payload, "section": {"shape": "C_LIPPED", "H": h, "B": b, "D": d, "t": t, "R": r},
                           "buckling": {"source": "fsm"},
                           "holes": {"shape": "slotted", "dh": 1.5 * IN, "Lh": 4.5 * IN, "s": 24 * IN, "end_distance": 300}})
    bending = member_buckling(member, resolve_section(member.section, member.holes))["flexure_x"]
    local, distortional = bending["local"], bending["distortional"]
    assert local["value"] / KIP_IN == pytest.approx(mcrl, rel=0.01)
    assert local["net"]["value"] / KIP_IN == pytest.approx(mcrl_net, rel=0.01)
    assert distortional["value"] / KIP_IN == pytest.approx(mcrd, rel=0.02)
    assert distortional["tr_mm"] / IN == pytest.approx(tr, rel=0.01)
    if lcrd is not None:
        assert distortional["Lcrd_mm"] / IN == pytest.approx(lcrd, rel=0.06)
