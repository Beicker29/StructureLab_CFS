"""Chapter D (M5): D2 and D3 by hand, the declared net area and the single check for both methods."""
import pytest

from cfs_design import engine

from .conftest import execute_payload


def _check(member_payload, demand=50.0, **changes):
    payload = {**member_payload, **changes, "cases": [{"name": "t", "Pu": -demand}]}
    result = execute_payload(payload)
    checks = [c for c in result["cases"][0]["checks"] if c["check"] == "tension"]
    assert len(checks) == 1
    return result, checks[0]


def test_yielding_governs_without_holes(member_payload, validated_material):
    """Fu = 1.3 Fy (test double): 0.75 · 1.3 = 0.975 > 0.90, so D2 governs with Anet = Ag."""
    result, check = _check(member_payload, tension={"Anet_Ag": 1.0})
    area = result["section"]["properties"]["A"]
    assert check["status"] == "PASS" and check["result"]["governing"] == "D2"
    assert check["capacity"] == pytest.approx(0.90 * area * 340 / 1000, rel=1e-12)
    assert check["ratio"] == pytest.approx(50.0 / check["capacity"])


def test_rupture_governs_with_holes(member_payload, validated_material):
    result, check = _check(member_payload, tension={"Anet_Ag": 0.8})
    area = result["section"]["properties"]["A"]
    assert check["result"]["governing"] == "D3" and "M9-7" in check["result"]["holes"]
    assert check["capacity"] == pytest.approx(0.75 * 0.8 * area * 1.3 * 340 / 1000, rel=1e-12)


def test_missing_net_area_is_incomplete(member_payload, validated_material):
    """M5-3: the net area is never assumed; D2 is still reported."""
    _, check = _check(member_payload)
    assert check["status"] == "INCOMPLETE" and check["capacity"] is None
    assert check["errors"][0]["details"]["missing"] == ["tension.Anet_Ag"]
    assert check["result"]["missing_obligations"] == ["D3"] and "D2" in check["result"]


def test_fail_and_connection_note(member_payload, validated_material):
    _, check = _check(member_payload, demand=500.0, tension={"Anet_Ag": 1.0})
    assert check["status"] == "FAIL" and check["ratio"] > 1
    assert "Chapter J" in check["result"]["connection_strength"]


def test_uses_the_catalog_fu(member_payload):
    """Without the test double, Fu comes from Materiales.xlsx."""
    result, check = _check(member_payload, tension={"Anet_Ag": 0.5})
    fu = engine.get_material(member_payload["material"]).Fu
    assert check["capacity"] == pytest.approx(0.75 * 0.5 * result["section"]["properties"]["A"] * fu / 1000, rel=1e-12)


@pytest.mark.parametrize("method", ["DSM", "EWM", "both"])
def test_one_check_without_method(member_payload, validated_material, method):
    """M5-8: Chapter D is the same for both methods."""
    _, check = _check(member_payload, method=method, tension={"Anet_Ag": 1.0})
    assert check["method"] is None and check["status"] == "PASS"
