"""Torsion (M8b): ωn,max, G8.1, H4, the project criterion P + M + B and the table of bimoments. Decisions M8-7 to M8-16."""
import math

import pytest

from cfs_design.codes.aisi_s100_24 import torsion as g
from cfs_design.errors import ValidationError
from cfs_design.etabs import load_cases
from cfs_design.execution import execute_template, parse_member
from cfs_design.models import SectionInput
from cfs_design.sections import resolve_section, section_geometry
from cfs_design.sections.catalog import catalog
from cfs_design.sections.geometry import Geometry, Line
from cfs_design.sections.thin_walled import _midline_nodes, _sectorial, gross_properties

from .conftest import execute_payload, write_bimoments, write_combinations, write_forces

Z = {"shape": "Z_LIPPED", "H": 203, "B": 67, "D": 19, "t": 2.0, "R": 4, "lip_angle": 50}
FREE = {"flexure": {"Cb": 1.0, "twisting_prevented": False}, "torsion": {"shear_checked": True}, "tension": {"Anet_Ag": 1.0},
        "web_crippling": []}
ULTIMATE = ("U1", "Última", "Sí", "Última")


def _sharp(*points):
    """Midline of straight lines with sharp corners."""
    return Geometry(points, (), tuple(Line(p, q) for p, q in zip(points, points[1:], strict=False)), ())


# --- ωn,max -----------------------------------------------------------------------------------------------------------

def test_warping_against_yu_2019_example_b_1():
    """Yu 2019, Example B.1 (p. 414): channel without lips, midline 6.865 × 1.4325 in., t = 0.135 in.; sharp corners."""
    a, b, t = 6.865, 1.4325, 0.135
    section = _sectorial(_sharp((b, a / 2), (0, a / 2), (0, -a / 2), (b, -a / 2)), t)
    assert section["wn_max"] == pytest.approx(3.550, abs=1e-3)                    # in², at the tips
    assert section["Cw"] == pytest.approx(1.817, abs=1e-3)                        # in⁶


@pytest.mark.parametrize("h, b, d", [(200.0, 60.0, 18.0), (100.0, 80.0, 25.0), (300.0, 40.0, 10.0)])
def test_warping_of_the_c_against_the_commentary(h, b, d):
    """Commentary Eq. C-G8.1-5 (p. 104): ωn,max = (h/2)(b − m) + d(b + m), m from the web to the shear centre."""
    s = _sectorial(_sharp((b, h / 2 - d), (b, h / 2), (0, h / 2), (0, -h / 2), (b, -h / 2), (b, d - h / 2)), 2.0)
    m = abs(s["xs"])
    assert s["wn_max"] == pytest.approx(h / 2 * (b - m) + d * (b + m), rel=1e-12)


@pytest.mark.parametrize("angle", [50.0, 90.0])
def test_warping_of_the_z_against_the_commentary(angle):
    """Commentary Eq. C-G8.1-9 (p. 104)."""
    h, b, d, q = 200.0, 65.0, 20.0, math.radians(angle)
    lip = (b + d * math.cos(q), h / 2 - d * math.sin(q))
    s = _sectorial(_sharp(lip, (b, h / 2), (0, h / 2), (0, -h / 2), (-b, -h / 2), (-lip[0], -lip[1])), 2.0)
    expected = (h * b * (h + b) + d * (h + 2 * b + d) * (2 * b * math.sin(q) + h * math.cos(q))) / (2 * h + 4 * b + 4 * d)
    assert s["wn_max"] == pytest.approx(expected, rel=1e-12)


@pytest.mark.parametrize("shape, args", [("C_LIPPED", (203.2, 63.5, 15.9, 1.519, 3.2, 90)), ("Z_LIPPED", (203, 67, 19, 2.0, 4, 50)),
                                         ("C_LIPPED", (80, 80, 35, 3.0, 25, 90))])
def test_the_maximum_bounds_a_dense_sampling_of_the_midline(shape, args):
    """The Gauss nodes never pass it and come close: also with corners so large that ω has maxima inside the arcs."""
    geometry, t = section_geometry(shape, *args), args[3]
    s = _sectorial(geometry, t)
    nodes = _midline_nodes(geometry, t, (s["xs"], s["ys"]))
    mean = sum(om * w for *_, w, om in nodes) / sum(w for *_, w, _ in nodes)
    largest = max(abs(om - mean) for *_, om in nodes)
    assert largest <= s["wn_max"] * (1 + 1e-12) and largest == pytest.approx(s["wn_max"], rel=0.02)
    assert sum((om - mean) ** 2 * w for *_, w, om in nodes) == pytest.approx(s["Cw"], rel=1e-10)


def test_catalog_warping_constant_and_geometry_are_the_same_model():
    """By mixes Cw of the catalog with ωn,max of the geometry: both come from the midline with rounded corners (D1, M8-12)."""
    for name in catalog():
        s = resolve_section(SectionInput(name=name))
        d = s.dimensions
        own = gross_properties(section_geometry(s.shape, d["H"], d["B"], d["D"], d["t"], d["R"], d["lip_angle"]), d["t"])
        assert s.properties["Cw"] == pytest.approx(own["Cw"], rel=3e-5) and s.properties["wn_max"] == own["wn_max"]


# --- G8.1, H4 and P + M + B --------------------------------------------------------------------------------------------

def _checks(payload, changes=None, **demand):
    data = {**payload, **FREE, **(changes or {}), "cases": [{"name": "c", **demand}]}
    data["etabs"] = {**payload["etabs"], "analysis": "second_order", **(changes or {}).get("etabs", {})}
    result = execute_payload(data)
    return result, {(c["check"], c["method"]): c for c in result["cases"][0]["checks"]}


def test_first_yield_by_hand():
    assert g.by(345.0, 2.4e9, 6000.0) == pytest.approx(1.38e8) and g.bn(1.0) == 1.0 and g.PHI_B == 0.90


def test_bimoment_strength(member_payload, validated_material):
    result, c = _checks(member_payload, Bu=-0.05)
    check, p = c[("torsion", None)], result["section"]["properties"]
    assert check["capacity"] == pytest.approx(0.9 * 340 * p["Cw"] / p["wn_max"] / 1e9)
    assert check["demand"] == 0.05 and check["ratio"] == pytest.approx(0.05 / check["capacity"])
    assert "warning" not in check["result"] and check["status"] == "PASS"


def test_h4_and_pmb_add_the_ratios_of_their_method(member_payload, validated_material):
    result, c = _checks(member_payload, {"method": "both"}, Pu=10.0, Mux=1.0, Bu=-0.02)
    for method in ("DSM", "EWM"):
        p, m, b = (c[k]["ratio"] for k in (("compression", method), ("flexure_x", method), ("torsion", None)))
        assert c[("interaction_H4", method)]["ratio"] == pytest.approx(m + b)
        assert c[("interaction_H1", method)]["ratio"] == pytest.approx(p + m)
        assert c[("interaction_PMB", method)]["ratio"] == pytest.approx(p + m + b)
        assert "not a provision of AISI S100-24" in c[("interaction_PMB", method)]["result"]["basis"]
    assert result["cases"][0]["forces"]["Bu"] == -0.02


def test_pmb_fails_where_h1_and_h4_pass(member_payload, validated_material):
    """M8-11: the gap the criterion closes; ratios near 0.50, 0.40 and 0.40."""
    _, unit = _checks(member_payload, Pu=1.0, Mux=1.0, Bu=0.01)
    capacity = {k: unit[(k, m)]["capacity"] for k, m in (("compression", "DSM"), ("flexure_x", "DSM"), ("torsion", None))}
    result, c = _checks(member_payload, Pu=0.5 * capacity["compression"], Mux=0.4 * capacity["flexure_x"], Bu=0.4 * capacity["torsion"])
    assert c[("interaction_H1", "DSM")]["status"] == c[("interaction_H4", "DSM")]["status"] == "PASS"
    assert c[("interaction_PMB", "DSM")]["ratio"] == pytest.approx(1.3) and result["status"] == "FAIL"


def test_with_tension_the_bimoment_also_enters_in_the_yielding_of_the_fiber(member_payload, validated_material):
    """M8-17: Eq. H1.1-1 plus B/Ba, which governs where the strength of bending has inelastic reserve; the web of the C compressed."""
    changes = {"buckling": {"source": "fsm"}, "section": {"shape": "C_LIPPED", "H": 100, "B": 50, "D": 15, "t": 3.0, "R": 3},
               "lengths": {"Lx": 500, "Ly": 500, "Lz": 500}}
    result, c = _checks(member_payload, changes, Pu=-20.0, Muy=-0.8, Bu=0.005)
    p, pmb = result["section"]["properties"], c[("interaction_PMB", "DSM")]
    t, m, b = (c[k]["ratio"] for k in (("tension", None), ("flexure_y", "DSM"), ("torsion", None)))
    fiber = 0.8 / (0.9 * p["Sy_tip"] * 340 / 1e6)
    assert {e["equation"]: e["value"] for e in pmb["result"]["expressions"]} == {
        "P + M + B (M8-11)": pytest.approx(t + m + b), "H1.1-1 + B (M8-17)": pytest.approx(fiber + t + b)}
    assert fiber > m and pmb["result"]["governing"] == "H1.1-1 + B (M8-17)" and pmb["ratio"] == pytest.approx(fiber + t + b)


def test_the_limit_is_never_1_25(member_payload, validated_material):
    """M8-9, with biaxial bending."""
    _, c = _checks(member_payload, Mux=2.0, Muy=0.3, Bu=0.08)
    h4 = c[("interaction_H4", "DSM")]
    assert h4["capacity"] == 1.0 and 1.0 < h4["demand"] < 1.25 and h4["status"] == "FAIL"


def test_lateral_torsional_buckling_stays_in_h4(member_payload, validated_material):
    """M8-14: the strength of the bending component is that of Chapter F, with F2."""
    lengths = {"Lx": 6000, "Ly": 6000, "Lz": 6000}
    free, c = _checks(member_payload, {"lengths": lengths}, Mux=0.5, Bu=0.01)
    _, held = _checks(member_payload, {"lengths": lengths, "flexure": {"Cb": 1.0, "twisting_prevented": True}}, Mux=0.5)
    check = c[("flexure_x", "DSM")]
    assert check["capacity"] == held[("flexure_x", "DSM")]["capacity"] and check["result"]["F2"]["Mne_kNm"] < check["result"]["My_kNm"]


def test_the_z_carries_the_warning_and_no_bending_about_y(member_payload, validated_material):
    _, c = _checks(member_payload, {"section": Z}, Mux=1.0, Muy=0.1, Bu=0.05)
    assert "G8.1-3" in c[("torsion", None)]["result"]["warning"] and c[("torsion", None)]["status"] == "PASS"
    assert c[("interaction_H4", "DSM")]["status"] == "INCOMPLETE"                  # D8


@pytest.mark.parametrize("changes, demand, missing", [
    ({}, {"Mux": 1.0}, ["etabs.bimoments"]),
    ({"torsion": None}, {"Mux": 1.0, "Bu": 0.0}, ["torsion.shear_checked"]),
    ({"torsion": {"shear_checked": False}}, {"Mux": 1.0, "Bu": 0.02}, ["torsion.shear_checked"]),
])
def test_missing_data_blocks_torsion(member_payload, validated_material, changes, demand, missing):
    result, c = _checks(member_payload, changes, **demand)
    check = c[("torsion", None)]
    assert result["status"] == "INCOMPLETE" and check["capacity"] is None
    assert check["errors"][0]["details"]["missing"] == missing
    if demand.get("Bu") != 0:
        assert c[("interaction_H4", "DSM")]["status"] == "INCOMPLETE"


def test_table_b4_1_1_applies_to_the_bimoment(member_payload, validated_material):
    """do/bo > 0.7."""
    _, c = _checks(member_payload, {"section": {"shape": "C_LIPPED", "H": 150, "B": 30, "D": 25, "t": 1.5, "R": 2}}, Bu=0.001)
    assert c[("torsion", None)]["status"] == "OUT_OF_METHOD_SCOPE"


# --- table of bimoments --------------------------------------------------------------------------------------------------

def _template(member_payload, folder, bimoments, forces=None, **changes):
    write_combinations(folder / "combinations.xlsx", [ULTIMATE, ("S1", "Servicio", "No", "")])
    write_forces(folder / "forces.xlsx", forces or [{"case": "U1", "x": x, "V2": 1.0, "M3": m, "T": 0.01} for x, m in
                                                    ((0.0, 0.0), (0.5, 1.0), (1.0, 0.0))])
    if bimoments is not None:
        write_bimoments(folder / "b.xlsx", bimoments)
    return {**member_payload, **FREE, "etabs": {**member_payload["etabs"], "bimoments": "b.xlsx"}, **changes}


def _load(template, folder):
    return load_cases(parse_member(template), folder)


def test_each_bimoment_joins_only_its_row(member_payload, tmp_path):
    forces = [{"case": "U1", "x": x, "step": step, "M3": 1.0} for x in (0.0, 1.0) for step in ("Max", "Min")]
    rows = [("9001", "U1", "Max", 0.0, 0.01), (9001, "U1", "Min", 0.0, -0.02), ("9001", "U1", "Min", 1.0004, 0), ("77", "U1", "Max", 5, 9)]
    cases, summary = _load(_template(member_payload, tmp_path, rows, forces), tmp_path)
    assert [c.Bu for c in cases] == [0.01, -0.02, None, 0.0]
    assert any("1 of 4 ETABS rows have no bimoment" in w for w in summary["warnings"]) and summary["bimoments"] == "b.xlsx"


def test_the_two_rows_of_a_station_share_the_bimoment(member_payload, tmp_path):
    forces = [{"case": "U1", "x": 0.5, "element": e, "M3": 1.0} for e in ("a-1", "a-2")]
    cases, _ = _load(_template(member_payload, tmp_path, [("9001", "U1", None, 0.5, 0.03)], forces), tmp_path)
    assert [c.Bu for c in cases] == [0.03, 0.03]


def test_a_blank_is_not_zero_and_the_member_stays_incomplete(member_payload, tmp_path, validated_material):
    """M8-13."""
    rows = [("9001", "U1", None, 0.0, 0), ("9001", "U1", None, 0.5, None), ("9001", "U1", None, 1.0, 0)]
    result = execute_template(_template(member_payload, tmp_path, rows), tmp_path)
    assert [c["status"] for c in result["cases"]] == ["PASS", "INCOMPLETE", "PASS"] and result["status"] == "INCOMPLETE"
    rows[1] = ("9001", "U1", None, 0.5, 0.02)
    assert execute_template(_template(member_payload, tmp_path, rows), tmp_path)["status"] == "PASS"


@pytest.mark.parametrize("rows, code", [
    ([("9001", "U1", None, 0.0, 0.1), ("9001", "U1", None, 0.0, 0.2)], "BIMOMENT_TABLE_INVALID"),       # repeated
    ([("9001", "U1", None, 0.0, "abc")], "BIMOMENT_TABLE_INVALID"),
    ([("9001", "U1", None, 0.0, "nan")], "BIMOMENT_TABLE_INVALID"),
    ([("9001", "U1", None, None, 0.1)], "BIMOMENT_TABLE_INVALID"),
    ([("9001", "U1", None, 0.25, 0.1)], "BIMOMENT_ROW_UNMATCHED"),                                       # no such station
    ([("9001", "U1", "Max", 0.0, 0.1)], "BIMOMENT_ROW_UNMATCHED"),                                       # no such step
])
def test_invalid_rows_are_rejected(member_payload, tmp_path, rows, code):
    with pytest.raises(ValidationError) as error:
        _load(_template(member_payload, tmp_path, rows), tmp_path)
    assert error.value.code == code


def test_sheet_and_columns_are_required(member_payload, tmp_path):
    template = _template(member_payload, tmp_path, None)
    for options in ({"sheet": "Hoja1"}, {"headers": ("Unique Name", "Output Case", "Step Type", "Station (m)", "B (kN·cm²)")}):
        write_bimoments(tmp_path / "b.xlsx", [], **options)
        with pytest.raises(ValidationError) as error:
            _load(template, tmp_path)
        assert error.value.code == "BIMOMENT_TABLE_INVALID"


def test_combinations_that_are_not_evaluated_are_named(member_payload, tmp_path):
    rows = [*(("9001", "U1", None, x, 0) for x in (0.0, 0.5, 1.0)), ("9001", "S1", None, 0.0, 0.1)]
    _, summary = _load(_template(member_payload, tmp_path, rows), tmp_path)
    assert any("not evaluated: S1" in w for w in summary["warnings"])


def test_bimoments_contradict_a_member_that_cannot_twist(member_payload, tmp_path):
    """M8-15."""
    template = _template(member_payload, tmp_path, [], flexure={"twisting_prevented": True})
    with pytest.raises(ValidationError, match="invalid member input"):
        parse_member(template)


@pytest.mark.parametrize("prevented, text", [(True, "does not state that the member can twist"), (False, "checked separately")])
def test_the_torque_of_etabs_is_warned(member_payload, tmp_path, prevented, text):
    template = _template(member_payload, tmp_path, None, flexure={"twisting_prevented": prevented}, etabs=member_payload["etabs"])
    _, summary = _load(template, tmp_path)
    assert any("3 ETABS rows carry torsion T" in w and text in w for w in summary["warnings"])
