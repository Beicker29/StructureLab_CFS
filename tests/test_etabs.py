"""Load cases from the ETABS workbooks (etabs.py, decisions ET-1 to ET-5): synthetic workbooks written by each test."""
import pytest

from cfs_design.codes.aisi_s100_24 import appendix_2 as a2
from cfs_design.errors import ValidationError
from cfs_design.etabs import load_cases, segment_cb
from cfs_design.execution import execute_template, parse_member

from .conftest import FORCE_UNITS, write_combinations, write_forces

ULTIMATE = ("U1", "Última", "Sí", "Última")


def _load(member_payload, folder, rows, combinations=(ULTIMATE,), **changes):
    write_combinations(folder / "combinations.xlsx", list(combinations))
    write_forces(folder / "forces.xlsx", rows)
    return load_cases(parse_member({**member_payload, **changes}), folder)


def _parabola(case="U1", length=4.0, m_max=10.0, n=17, un="9001"):
    """Simply supported beam under uniform load: M(x) = 4 Mmax x (L − x)/L² at n stations."""
    return [{"un": un, "case": case, "x": length * i / (n - 1), "M3": 4 * m_max * (length * i / (n - 1))
             * (length - length * i / (n - 1)) / length**2} for i in range(n)]


def test_cb_equation_2_3_1_8_by_hand():
    assert a2.cb_moment_gradient(1.0, 1.0, 1.0, 1.0) == pytest.approx(1.0)                 # uniform moment
    assert a2.cb_moment_gradient(1.0, 0.75, 1.0, 0.75) == pytest.approx(12.5 / 11)         # parabola, whole span


def test_axes_and_signs(member_payload, tmp_path):
    """ET-2: Pu = −P, Mux = M3, Muy = ±M2 by the declared orientation, Vuy = V2, Vux = V3."""
    row = {"case": "U1", "x": 0.0, "P": 12.0, "V2": 3.0, "V3": 1.0, "M2": 0.4, "M3": -2.0}
    case = _load(member_payload, tmp_path, [row])[0][0]
    assert (case.Pu, case.Mux, case.Muy, case.Vuy, case.Vux) == (-12.0, -2.0, 0.4, 3.0, 1.0)
    web = {**member_payload["etabs"], "positive_M2_compresses": "web"}
    assert _load(member_payload, tmp_path, [row], etabs=web)[0][0].Muy == -0.4


def test_every_row_is_a_case_and_max_min_are_two(member_payload, tmp_path):
    rows = [{"case": "U1", "x": 0.0, "step": "Max", "M3": 1.0}, {"case": "U1", "x": 0.0, "step": "Min", "M3": -1.0},
            {"case": "U1", "x": 1.0, "step": "Max", "M3": 2.0}, {"case": "U1", "x": 1.0, "step": "Min", "M3": -2.0}]
    cases, summary = _load(member_payload, tmp_path, rows)
    assert [c.name for c in cases] == ["9001 · U1 Max · x = 0.000 m", "9001 · U1 Min · x = 0.000 m",
                                       "9001 · U1 Max · x = 1.000 m", "9001 · U1 Min · x = 1.000 m"]
    assert summary["cases"] == 4


def test_cb_of_the_whole_span_and_of_two_segments(member_payload, tmp_path):
    """ET-3: a parabola over one segment gives 12.5/11; over half the span, Mmax at the end and MA, MB, MC by hand."""
    long = {"Lx": 4000, "Ly": 4000, "Lz": 4000}
    cases, _ = _load(member_payload, tmp_path, _parabola(), lengths=long)
    assert cases[3].Cb_x.Cb == pytest.approx(12.5 / 11, rel=1e-9)
    half = {"Lx": 4000, "Ly": 2000, "Lz": 4000}                     # segments of min(Ly, Lz) = 2 m
    cases, _ = _load(member_payload, tmp_path, _parabola(), lengths=half)
    expected = 12.5 / (2.5 + 3 * 0.4375 + 4 * 0.75 + 3 * 0.9375)
    first, second = cases[2].Cb_x, cases[12].Cb_x
    assert first.Cb == pytest.approx(expected, rel=1e-9) and (first.segment_start_m, first.segment_end_m) == (0.0, 2.0)
    assert second.Cb == pytest.approx(expected, rel=1e-9) and second.segment_start_m == 2.0
    assert cases[2].Cb_y is None                                    # no M2: no moment in the y diagram


def test_declared_cb_rules_and_missing_lengths_give_no_cb(member_payload, tmp_path):
    declared = {"Cb": 1.0, "twisting_prevented": True}
    cases, summary = _load(member_payload, tmp_path, _parabola(), flexure=declared)
    assert all(c.Cb_x is None for c in cases) and summary["Cb"] == "declared in flexure.Cb"
    cases, _ = _load(member_payload, tmp_path, _parabola(), lengths={})
    assert all(c.Cb_x is None for c in cases)


def test_segment_without_moment_has_no_cb():
    assert segment_cb([0.0, 1.0], [0.0, 0.0], 0.0, 1.0, 1.0) is None


def test_combinations_filter_and_warnings(member_payload, tmp_path):
    """ET-4: only Última / Sí / Última; other StructureLab conditions are skipped with a warning; T is a warning."""
    combinations = (ULTIMATE, ("S1", "Servicio", "Sí", None), ("U2", "Última", "No", "Última"),
                    ("F1", "Última", "Sí", "Incendio"), ("U3", "Última", "Sí", "Última"))
    rows = [{"case": c, "x": 0.0, "M3": 1.0, "T": 0.01} for c in ("U1", "S1", "U2", "F1")]
    cases, summary = _load(member_payload, tmp_path, rows, combinations=combinations)
    assert [c.name for c in cases] == ["9001 · U1 · x = 0.000 m"]
    text = " ".join(summary["warnings"])
    assert "F1" in text and "1 chosen combinations have no rows" in text and "S1" in text and "torsion" in text


@pytest.mark.parametrize("combinations, rows, unique_names, code", [
    ((("U1", "Última", "Sí", "Sísmica"),), [{"case": "U1", "x": 0.0}], ["9001"], "ETABS_COMBINATIONS_INVALID"),
    ((("U1", "Servicio", "Sí", None),), [{"case": "U1", "x": 0.0}], ["9001"], "ETABS_COMBINATIONS_INVALID"),
    ((ULTIMATE,), [{"case": "U1", "x": 0.0}], ["9001", "9002"], "ETABS_ELEMENT_MISSING"),
    ((ULTIMATE,), [{"case": "U2", "x": 0.0}], ["9001"], "ETABS_COMBINATION_MISSING"),
    ((ULTIMATE,), [{"case": "U1", "x": 0.0}, {"case": "U1", "x": 0.0}], ["9001"], "ETABS_TABLE_INVALID"),
])
def test_import_errors(member_payload, tmp_path, combinations, rows, unique_names, code):
    etabs = {**member_payload["etabs"], "unique_names": unique_names}
    with pytest.raises(ValidationError) as info:
        _load(member_payload, tmp_path, rows, combinations=combinations, etabs=etabs)
    assert info.value.code == code


def test_units_other_than_m_kn_are_rejected(member_payload, tmp_path):
    write_combinations(tmp_path / "combinations.xlsx", [ULTIMATE])
    units = tuple("kip-in" if u == "kN-m" else u for u in FORCE_UNITS)
    write_forces(tmp_path / "forces.xlsx", [{"case": "U1", "x": 0.0}], units=units)
    with pytest.raises(ValidationError) as info:
        load_cases(parse_member(member_payload), tmp_path)
    assert info.value.code == "ETABS_TABLE_INVALID" and set(info.value.details["units"]) == {"T", "M2", "M3"}


def test_missing_workbook(member_payload, tmp_path):
    with pytest.raises(ValidationError) as info:
        execute_template(member_payload, tmp_path)
    assert info.value.code == "ETABS_FILE_MISSING"


def test_flexure_uses_the_cb_of_its_segment(member_payload, tmp_path, validated_material):
    """The engine recomputes Mcre with the case's Cb (Mcre is linear in Cb) and reports the segment."""
    write_combinations(tmp_path / "combinations.xlsx", [ULTIMATE])
    write_forces(tmp_path / "forces.xlsx", _parabola(m_max=2.0))
    template = {**member_payload, "lengths": {"Lx": 4000, "Ly": 4000, "Lz": 4000},
                "flexure": {"twisting_prevented": True}, "buckling": {"Lm": 1000}}
    result = execute_template(template, tmp_path)
    check = next(c for c in result["cases"][8]["checks"] if c["check"] == "flexure_x")
    f2 = check["result"]["F2"]
    assert f2["Cb"] == pytest.approx(12.5 / 11) and f2["Cb_segment"]["Mmax"] == pytest.approx(2.0)
    unit = execute_template({**template, "flexure": {"Cb": 1.0, "twisting_prevented": True}}, tmp_path)
    unit_f2 = next(c for c in unit["cases"][8]["checks"] if c["check"] == "flexure_x")["result"]["F2"]
    assert f2["Mcre_kNm"] == pytest.approx(12.5 / 11 * unit_f2["Mcre_kNm"], rel=1e-12)
    assert "Cb_segment" not in unit_f2


def test_flexure_y_of_a_c_needs_the_orientation(member_payload, tmp_path, validated_material):
    """ET-2: without positive_M2_compresses the C's flexure_y is INCOMPLETE; flexure_x is not affected."""
    write_combinations(tmp_path / "combinations.xlsx", [ULTIMATE])
    write_forces(tmp_path / "forces.xlsx", [{"case": "U1", "x": 0.0, "M2": 0.3, "M3": 1.0}])
    etabs = {k: v for k, v in member_payload["etabs"].items() if k != "positive_M2_compresses"}
    template = {**member_payload, "etabs": etabs, "flexure": {"Cb": 1.0, "twisting_prevented": True}}
    checks = {c["check"]: c for c in execute_template(template, tmp_path)["cases"][0]["checks"]}
    assert checks["flexure_y"]["status"] == "INCOMPLETE"
    assert checks["flexure_y"]["errors"][0]["details"]["decision"] == "ET-2"
    assert checks["flexure_x"]["status"] == "PASS"


# --- bearing points (M5-1, M5-2) -------------------------------------------------------------------------------------

def _bearing_rows(step_values):
    """Element of 2 m with a load at 1 m: V2 at 0, both sides of 1.0 and 2.0 m, for each step."""
    places = ((0.0, "9001-1"), (1.0, "9001-1"), (1.0, "9001-2"), (2.0, "9001-2"))
    return [{"case": "U1", "x": x, "element": e, "step": step, "V2": v}
            for step, values in step_values.items() for (x, e), v in zip(places, values, strict=True)]


def _points(*stations):
    return [{"x": x, "N": 50, "load_case": "EOF", "fastened": True, "end_distance": 20} for x in stations]


def test_pw_at_the_ends_and_at_a_jump(member_payload, tmp_path):
    rows = _bearing_rows({None: (-3.0, -2.5, 1.5, 2.0)})
    cases, summary = _load(member_payload, tmp_path, rows, web_crippling=_points(0, 1000, 2000))
    assert [c.bearing.Pw for c in cases] == [3.0, 4.0, 4.0, 2.0]
    assert not summary["warnings"] and "1000" in summary["bearing_points"]


def test_pw_of_an_envelope_is_never_crossed(member_payload, tmp_path):
    """Combination by combination (M6-2): Max takes its own V2 at both sides and Min its own."""
    rows = _bearing_rows({"Max": (-1.0, -0.5, 1.5, 2.0), "Min": (-3.0, -2.5, 0.2, 0.4)})
    cases, _ = _load(member_payload, tmp_path, rows, web_crippling=_points(0, 1000, 2000))
    assert [c.bearing.Pw for c in cases] == pytest.approx([1.0, 2.0, 2.0, 2.0, 3.0, 2.7, 2.7, 0.4])


def test_undeclared_concentrated_forces_are_listed(member_payload, tmp_path):
    rows = _bearing_rows({None: (-3.0, -2.5, 1.5, 2.0)})
    cases, summary = _load(member_payload, tmp_path, rows, web_crippling=_points(0))
    assert [c.bearing is None for c in cases] == [False, True, True, True]
    assert "x = 1.000 m (4.000 kN), x = 2.000 m (2.000 kN)" in " ".join(summary["warnings"])
    _, summary = _load(member_payload, tmp_path, rows, web_crippling=[])
    assert summary["bearing_points"].startswith("declared []") and "x = 0.000 m" in " ".join(summary["warnings"])


def test_an_envelope_without_a_load_is_not_a_jump(member_payload, tmp_path):
    rows = _bearing_rows({"Max": (0.0, 1.0, 1.0, 0.0), "Min": (0.0, -1.0, -1.0, 0.0)})
    warnings = _load(member_payload, tmp_path, rows)[1]["warnings"]
    assert len(warnings) == 1 and "never crossed (M6-2)" in warnings[0]


def test_interior_point_with_a_single_row_has_no_pw(member_payload, tmp_path):
    rows = [{"case": "U1", "x": x, "V2": v} for x, v in ((0.0, -1.0), (1.0, 0.0), (2.0, 1.0))]
    cases, _ = _load(member_payload, tmp_path, rows, web_crippling=_points(1000))
    assert cases[1].bearing is not None and cases[1].bearing.Pw is None


def test_bearing_point_without_station(member_payload, tmp_path):
    with pytest.raises(ValidationError) as info:
        _load(member_payload, tmp_path, _bearing_rows({None: (-3.0, -2.5, 1.5, 2.0)}), web_crippling=_points(500))
    assert info.value.code == "ETABS_STATION_MISSING" and info.value.details["x_mm"] == {"9001": [500.0]}


def test_web_crippling_from_the_template(member_payload, tmp_path, validated_material):
    """Whole path: the check appears only in the rows of the declared station, with the Pw read from V2."""
    write_combinations(tmp_path / "combinations.xlsx", [ULTIMATE])
    write_forces(tmp_path / "forces.xlsx", _bearing_rows({None: (-3.0, -2.5, 1.5, 2.0)}))
    result = execute_template({**member_payload, "web_crippling": _points(0)}, tmp_path)
    found = [[c for c in case["checks"] if c["check"] == "web_crippling"] for case in result["cases"]]
    assert [len(f) for f in found] == [1, 0, 0, 0] and found[0][0]["demand"] == 3.0
    assert result["status"] == "PASS"
