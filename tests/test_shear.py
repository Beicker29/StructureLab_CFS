"""Section G2 and Appendix 2.3.4 (M5): equations by hand, both directions of shear and their limits."""
import math

import pytest

from cfs_design.codes.aisi_s100_24 import appendix_2 as a2
from cfs_design.codes.aisi_s100_24 import shear as g

from .conftest import execute_payload

PLATE = math.pi**2 * 203_000 / (12 * (1 - 0.3**2))


def _checks(member_payload, demand, **changes):
    result = execute_payload({**member_payload, **changes, "cases": [{"name": "v", **demand}]})
    return result, {c["check"]: c for c in result["cases"][0]["checks"]}


def test_g2_1_by_hand():
    assert g.vy(200, 2, 340) == pytest.approx(81_600)
    assert g.vn(100, 0.5) == 100                                          # 1.2/(1 + 0.1425) > 1: capped at Vy
    assert g.vn(100, 2.0) == pytest.approx(120 / 3.28)
    assert g.vn(100, math.sqrt(0.2 / 0.57)) == pytest.approx(100)         # end of the yielding plateau
    assert g.vcr_flat_web(200, 2, 5.34) == pytest.approx(5.34 * PLATE * 400 / 100**2)


def _kv_of_phi(eps, r, phi):
    """Eq. 2.3.4-2 written apart, as a function of φ."""
    den = eps * eps + 20.57 * eps + 108.6
    c1 = (5.143 * eps * eps + 64.58 * eps + 108.6) / den
    c2 = (2.472 * eps * eps + 41.14 * eps + 217.2) / den
    c = math.cos(phi) ** 2
    return 0.9 / math.sin(2 * phi) * (1 / (r * r * c) + c1 * r * r * c + c2 * (1 + 2 * math.sin(phi) ** 2))


@pytest.mark.parametrize("eps", [0.0, 1.0, 20.0, 1e4])
@pytest.mark.parametrize("r", [0.6, 0.85, 1.2])
def test_phi_of_2_3_4_minimizes_kv(eps, r):
    """Eqs. 2.3.4-3, -6 and -7 give the φ that minimizes Eq. 2.3.4-2: checks the transcription of C3 and C4."""
    minimum = min(_kv_of_phi(eps, r, i * 1e-3) for i in range(10, 1560))
    assert a2.kv_flange_restraint(eps, r) == pytest.approx(minimum, rel=1e-5)


def test_shear_y_by_hand(member_payload, validated_material):
    result, checks = _checks(member_payload, {"Vuy": 10.0})
    shear, web = checks["shear_y"], result["buckling"]["shear"]["web"]
    h, t = result["section"]["elements"]["h"], 1.519
    assert h == pytest.approx(203.2 - 2 * (3.2 + 1.519))
    v_y, v_cr = 0.6 * h * t * 340 / 1000, web["kv"] * PLATE * h * t / (h / t) ** 2 / 1000
    v_n = min(v_y, 1.2 * v_y / (1 + 0.57 * v_y / v_cr))
    assert shear["status"] == "PASS" and shear["capacity"] == pytest.approx(0.90 * v_n, rel=1e-12)
    assert web["Lv_mm"] == pytest.approx(0.85 * h)
    flat = shear["result"]["flat_web_alone"]                              # M5-4: reported for comparison
    assert flat["kv"] == 5.34 < web["kv"] and flat["Vn_kN"] < shear["result"]["Vn_kN"]


def test_shear_x_by_hand(member_payload, validated_material):
    """M5-6: two flanges of flat width b as webs, kv = 5.34, φ = 0.80 of A1.2.6(c)."""
    result, checks = _checks(member_payload, {"Vux": -10.0})
    shear, b, t = checks["shear_x"], result["section"]["elements"]["b"], 1.519
    assert b == pytest.approx(63.5 - 2 * (3.2 + 1.519))
    v_y, v_cr = 0.6 * b * t * 340 / 1000, 5.34 * PLATE * b * t / (b / t) ** 2 / 1000
    v_n = min(v_y, 1.2 * v_y / (1 + 0.57 * v_y / v_cr))
    assert shear["demand"] == 10.0 and shear["capacity"] == pytest.approx(0.80 * 2 * v_n, rel=1e-12)
    assert "A1.2.6(c)" in shear["result"]["basis"]


def test_web_above_200_is_out_of_scope(member_payload, validated_material):
    """B4.1(a), p. 25: h/t ≤ 200 binds the shear of the web, not the shear in the flanges."""
    section = {"shape": "C_LIPPED", "H": 254, "B": 63.5, "D": 15.9, "t": 1.2, "R": 2.4}
    _, checks = _checks(member_payload, {"Vuy": 1.0, "Vux": 1.0}, section=section, web_crippling=[])
    assert checks["shear_y"]["status"] == "OUT_OF_METHOD_SCOPE"
    assert [v["variable"] for v in checks["shear_y"]["errors"][0]["details"]["violations"]] == ["h_t_shear"]
    assert checks["shear_x"]["status"] == "PASS"


def test_z_section_and_single_check(member_payload, validated_material):
    """M5-8: `both` gives one shear check without method; the Z uses its own flange properties."""
    result = execute_payload({**member_payload, "section": {"name": "PHR Z203x67x19-2.0"}, "method": "both",
                              "web_crippling": [], "cases": [{"name": "v", "Vuy": 5.0, "Vux": 1.0}]})
    assert [(c["check"], c["method"], c["status"]) for c in result["cases"][0]["checks"]] == [
        ("shear_x", None, "PASS"), ("shear_y", None, "PASS")]


def test_fsm_source_keeps_the_analytical_shear(member_payload, validated_material):
    """M8-2: the conventional finite strip method cannot predict shear buckling (Commentary 2.2.6, p. 2-15)."""
    _, finite_strip = _checks(member_payload, {"Vuy": 1.0}, buckling={"source": "fsm"}, web_crippling=[])
    _, analytical = _checks(member_payload, {"Vuy": 1.0}, web_crippling=[])
    assert finite_strip["shear_y"] == analytical["shear_y"] and finite_strip["shear_y"]["status"] == "PASS"
