"""Engine: demand to chapter, per-method checks, status precedence, blocking by section or material."""
import dataclasses

import pytest

from cfs_design import engine
from cfs_design.engine import DEMAND_CHAPTERS, demanded_checks
from cfs_design.models import CaseDemand, Status

from .conftest import execute_payload

BEARING = {"point": {"x": 0, "N": 50, "load_case": "EOF", "fastened": True, "end_distance": 20}, "Pw": 2.0, "source": "test"}


@pytest.mark.parametrize("demand, expected", [
    ({"Pu": 10}, ["compression"]),
    ({"Pu": -10}, ["tension"]),
    ({"Mux": 1}, ["flexure_x"]),
    ({"Mux": 1, "Muy": 1}, ["flexure_x", "flexure_y", "interaction_H1"]),
    ({"Pu": 10, "Mux": 1}, ["compression", "flexure_x", "interaction_H1"]),
    ({"Pu": -10, "Muy": -1}, ["tension", "flexure_y", "interaction_H1"]),
    ({"Mux": 1, "Vuy": 2}, ["flexure_x", "shear_y", "interaction_H2_web"]),
    ({"Mux": 1, "bearing": BEARING}, ["flexure_x", "web_crippling", "interaction_H3"]),
    ({"Mux": 1, "Bu": 2}, ["flexure_x", "torsion", "interaction_H4"]),
    ({"Pu": 10, "Bu": -2}, ["compression", "torsion", "interaction_PMB"]),
    ({"Pu": -10, "Mux": 1, "Bu": 2}, ["tension", "flexure_x", "torsion", "interaction_H1", "interaction_H4", "interaction_PMB"]),
    ({"Mux": 1, "Bu": 0}, ["flexure_x"]),
    ({"Muy": 1, "Vux": 2}, ["flexure_y", "shear_x", "interaction_H2_flanges"]),
    ({"Mux": 1, "Vux": 2}, ["flexure_x", "shear_x"]),
    ({"Vux": 3}, ["shear_x"]),
])
def test_demanded_checks(demand, expected):
    assert [name for name, _ in demanded_checks(CaseDemand(name="c", **demand))] == expected


@pytest.mark.parametrize("demand, expected", [
    ({"Pu": 10}, ["compression", "torsion", "interaction_PMB"]),                    # its bimoment is missing
    ({"Pu": 10, "Mux": 1, "Bu": 0}, ["compression", "flexure_x", "torsion", "interaction_H1"]),   # stated as null: only G8
    ({"Vuy": 3, "Bu": 0}, ["shear_y", "torsion"]),
])
def test_a_member_that_can_twist_always_has_the_torsion_check(demand, expected):
    """M8-15, M8-16: where B = 0 the shear of the torsion can be the largest."""
    assert [name for name, _ in demanded_checks(CaseDemand(name="c", **demand), can_twist=True)] == expected


def test_every_check_has_its_chapter_and_a_capacity(member_payload, validated_material):
    """No chapter of the scope is left without a calculation (M3 to M8b)."""
    payload = {**member_payload, "cases": [
        {"name": "a", "Pu": 18.0, "Mux": 2.1, "Vuy": 1.0, "bearing": BEARING, "Bu": 0.01},
        {"name": "b", "Pu": -5.0, "Muy": 0.4, "Vux": 1.0, "Vuy": 1.0, "bearing": BEARING, "Bu": 0.01},
    ], "web_crippling": [BEARING["point"]], "tension": {"Anet_Ag": 1.0}, "torsion": {"shear_checked": True},
        "flexure": {"Cb": 1.0, "twisting_prevented": False}, "etabs": {**member_payload["etabs"], "analysis": "second_order"}}
    result = execute_payload(payload)
    seen = set()
    for check in (c for case in result["cases"] for c in case["checks"]):
        assert check["chapter"] == DEMAND_CHAPTERS[check["check"]] and check["capacity"] is not None, check
        seen.add(check["check"])
    assert seen == set(DEMAND_CHAPTERS)


def test_unvalidated_material_blocks_every_check(member_payload, monkeypatch):
    """A material without Fu cannot be validated against A3.1.1: no capacity (D15)."""
    real = engine.get_material
    monkeypatch.setattr(engine, "get_material", lambda name: dataclasses.replace(real(name), Fu=None))
    result = execute_payload(member_payload)
    assert result["status"] == "INCOMPLETE" and result["section"] is not None and result["buckling"] is not None
    assert result["errors"][0]["details"]["decision"] == "D15"
    assert all(c["capacity"] is None for case in result["cases"] for c in case["checks"])


@pytest.mark.parametrize("statuses, expected", [
    (["PASS", "FAIL"], "FAIL"),
    (["FAIL", "OUT_OF_METHOD_SCOPE"], "OUT_OF_METHOD_SCOPE"),
    (["OUT_OF_METHOD_SCOPE", "INCOMPLETE", "PASS"], "INCOMPLETE"),
    (["NOT_APPLICABLE", "PASS"], "PASS"),
    (["NOT_APPLICABLE"], "NOT_APPLICABLE"),
])
def test_status_precedence(statuses, expected):
    assert engine._aggregate([Status(s) for s in statuses]) == Status(expected)


def test_demands_are_reported_as_magnitudes(member_payload):
    result = execute_payload({**member_payload, "cases": [{"name": "t", "Pu": -12.5}]})
    check = result["cases"][0]["checks"][0]
    assert check["check"] == "tension" and check["demand"] == 12.5


def test_result_carries_the_material(member_payload):
    result = execute_payload(member_payload)
    assert result["material"]["Fy_MPa"] == 340 and result["material"]["Fu_MPa"] == engine.get_material(result["material"]["name"]).Fu
