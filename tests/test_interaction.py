"""Chapter H (M6): H1, H2 and H3 rebuilt by hand from the reported components, B1 of C1.2.1.1 and the blocking rules."""
import math

import pytest

from cfs_design.codes.aisi_s100_24 import interaction as h
from cfs_design.codes.aisi_s100_24 import stability as c1

from .conftest import execute_payload

POINT = {"x": 0, "N": 50, "load_case": "IOF", "fastened": True, "end_distance": 1000}
READY = {"flexure": {"Cb": 1.0, "twisting_prevented": True}, "tension": {"Anet_Ag": 1.0}, "web_crippling": [POINT]}


def _checks(payload, analysis="second_order", method="DSM", changes=None, **demand):
    data = {**payload, **READY, "method": method, **(changes or {}), "cases": [{"name": "c", **demand}]}
    data["etabs"] = {**payload["etabs"], "analysis": analysis}
    result = execute_payload(data)
    return result, {c["check"]: c for c in result["cases"][0]["checks"]}


# --- formulas --------------------------------------------------------------------------------------------------------

def test_equations_by_hand():
    assert h.h1_1_1(0.2, 0.3, 0.4) == pytest.approx(0.9)
    assert h.h1_1_2(0.2, 0.3, 0.4) == pytest.approx(0.1)
    assert h.h1_2_1(0.2, 0.3, 0.4) == pytest.approx(0.9)
    assert h.h2_1(0.6, 0.8) == pytest.approx(1.0)
    assert h.h3_1(0.5, 0.5) == pytest.approx(0.955)
    assert h.LIMIT_H3 == pytest.approx(1.197)
    assert h.maxt(1000.0, 340.0) == pytest.approx(306000.0)


def test_tau_b_and_b1_by_hand():
    assert c1.tau_b(50, 100) == 1.0
    assert c1.tau_b(75, 100) == pytest.approx(0.75)                       # 4 · 0.75 · 0.25
    assert c1.tau_b(50.0001, 100) == pytest.approx(1.0, abs=1e-6)         # continuous at 0.5
    assert c1.pe1(c1.flexural_stiffness(203000, 1e6, 1.0), 3000) == pytest.approx(math.pi**2 * 0.9 * 203000 * 1e6 / 9e6)
    assert c1.b1(1.0, 20, 100) == pytest.approx(1.25)
    assert c1.b1(0.6, 20, 100) == 1.0                                     # never below 1.0


# --- H1 --------------------------------------------------------------------------------------------------------------

def test_h1_2_adds_the_component_ratios(member_payload, validated_material):
    result, c = _checks(member_payload, Pu=10, Mux=1.5, Muy=0.3)
    total = sum(c[n]["ratio"] for n in ("compression", "flexure_x", "flexure_y"))
    assert c["interaction_H1"]["ratio"] == pytest.approx(total) and c["interaction_H1"]["result"]["governing"] == "Eq. H1.2-1"
    assert c["interaction_H1"]["capacity"] == 1.0 and c["interaction_H1"]["chapter"] == "H1"
    assert result["status"] == "PASS" and result["ratio"] == pytest.approx(total)


def test_h1_can_fail_with_every_component_passing(member_payload, validated_material):
    result, c = _checks(member_payload, Pu=25, Mux=5.0)
    assert c["compression"]["status"] == c["flexure_x"]["status"] == "PASS"
    assert c["interaction_H1"]["status"] == "FAIL" and result["status"] == "FAIL"


def test_biaxial_bending_alone_uses_h1_2(member_payload, validated_material):
    _, c = _checks(member_payload, analysis=None, Mux=1.5, Muy=0.3)
    assert c["interaction_H1"]["ratio"] == pytest.approx(c["flexure_x"]["ratio"] + c["flexure_y"]["ratio"])


@pytest.mark.parametrize("demand, governing", [
    ({"Pu": -60, "Mux": 1.0, "Muy": 0.2}, "Eq. H1.1-1"),       # tension dominates: yielding of the tension fiber
    ({"Pu": -1, "Mux": 4.0, "Muy": 0.6}, "Eq. H1.1-2"),        # bending dominates: buckling, relieved by the tension
])
def test_h1_1_both_equations(member_payload, validated_material, demand, governing):
    result, c = _checks(member_payload, analysis=None, **demand)
    p, h1 = result["section"]["properties"], c["interaction_H1"]
    t = c["tension"]["ratio"]
    yielding = (demand["Mux"] / p["Sx"] + demand["Muy"] / p["Sy_web"]) * 1e6 / (0.9 * 340)     # lips compressed: web in tension
    expected = {"Eq. H1.1-1": yielding + t, "Eq. H1.1-2": c["flexure_x"]["ratio"] + c["flexure_y"]["ratio"] - t}
    assert {e["equation"]: e["value"] for e in h1["result"]["expressions"]} == pytest.approx(expected)
    assert h1["result"]["governing"] == governing and h1["ratio"] == pytest.approx(max(expected.values()))


def test_component_without_capacity_blocks_h1(member_payload, validated_material):
    """C about y with the web compressed: F4 is outside 2.3.3.2 (D8), so H1 is INCOMPLETE and names the component."""
    _, c = _checks(member_payload, Pu=10, Muy=-0.3)
    error = c["interaction_H1"]["errors"][0]
    assert c["interaction_H1"]["status"] == "INCOMPLETE" and error["details"]["components"] == {"flexure_y": "INCOMPLETE"}


def test_out_of_scope_component_gives_out_of_scope(member_payload, validated_material):
    section = {"shape": "C_LIPPED", "H": 500, "B": 63.5, "D": 15.9, "t": 0.95, "R": 3.2}       # w/t > 500, h/t > 300
    _, c = _checks(member_payload, changes={"section": section}, Pu=1, Mux=0.1)
    assert c["interaction_H1"]["status"] == "OUT_OF_METHOD_SCOPE" and c["interaction_H1"]["capacity"] is None


# --- C1: required moments (M6-1) -------------------------------------------------------------------------------------

def test_p_delta_amplifies_the_moments_with_b1(member_payload, validated_material):
    result, c = _checks(member_payload, analysis="p_delta", Pu=10, Mux=1.5, Muy=0.3)
    p, moments = result["section"]["properties"], c["interaction_H1"]["result"]["required_moments"]
    for axis, length, check, moment in (("x", 3000, "flexure_x", 1.5), ("y", 1000, "flexure_y", 0.3)):
        pe1 = math.pi**2 * 0.9 * 203000 * p[f"I{axis}"] / length**2 / 1000
        assert moments[axis]["B1"] == pytest.approx(1 / (1 - 10 / pe1))
        assert c[check]["demand"] == pytest.approx(moment / (1 - 10 / pe1))          # also in Chapter F
        assert c[check]["result"]["required_moments"][axis]["M_etabs_kNm"] == moment
    assert c["interaction_H1"]["ratio"] == pytest.approx(sum(c[n]["ratio"] for n in ("compression", "flexure_x", "flexure_y")))


def test_second_order_moments_are_not_amplified(member_payload, validated_material):
    _, c = _checks(member_payload, Pu=10, Mux=1.5)
    assert c["flexure_x"]["demand"] == 1.5


def test_missing_analysis_is_incomplete_only_with_compression(member_payload, validated_material):
    result, c = _checks(member_payload, analysis=None, Pu=10, Mux=1.5)
    assert result["status"] == "INCOMPLETE"
    assert c["interaction_H1"]["errors"][0]["details"] == {"missing": ["etabs.analysis"], "decision": "M6-1"}
    _, c = _checks(member_payload, analysis=None, Pu=-10, Mux=1.5)
    assert c["interaction_H1"]["status"] == "PASS"


def test_b1_needs_the_length_in_the_plane_of_bending(member_payload, validated_material):
    _, c = _checks(member_payload, analysis="p_delta", changes={"lengths": {"Ly": 1000, "Lz": 1000}}, Pu=10, Mux=1.5)
    assert c["interaction_H1"]["errors"][0]["details"]["missing"] == ["lengths.Lx"]


@pytest.mark.parametrize("pu", [60.0, 1000.0])                             # over Pe1 about y with Ly = 3 m; over Py
def test_unstable_member_fails(member_payload, validated_material, pu):
    changes = {"lengths": {"Lx": 3000, "Ly": 3000, "Lz": 1000}}
    _, c = _checks(member_payload, analysis="p_delta", changes=changes, Pu=pu, Muy=0.1)
    assert c["interaction_H1"]["status"] == "FAIL" and 1 <= c["interaction_H1"]["ratio"] < 100
    assert "unstable" in c["interaction_H1"]["result"]["note"]


# --- H2 and H3 -------------------------------------------------------------------------------------------------------

def _mnlo(result, c, check="flexure_x"):
    """Eq. F3.2-1 with M̄ne = My, written out (αs = 1 in local buckling)."""
    r = c[check]["result"]
    lam2 = r["My_kNm"] / r["F3"]["Mcrl_kNm"]
    return min(r["Mp_kNm"] * (1 + 0.10 * lam2) / (1 + 0.55 * r["beta_s"] * lam2), r["My3_kNm"])


def test_h2_web(member_payload, validated_material):
    result, c = _checks(member_payload, Mux=4.0, Vuy=6.0)
    m, v = 4.0 / (0.9 * _mnlo(result, c)), c["shear_y"]["ratio"]
    assert c["interaction_H2_web"]["ratio"] == pytest.approx(math.sqrt(m**2 + v**2))
    assert "interaction_H2_flanges" not in c and "interaction_H1" not in c


def test_h2_flanges_is_a_rational_analysis(member_payload, validated_material):
    result, c = _checks(member_payload, Muy=0.5, Vux=4.0)
    m, v = 0.5 / (0.9 * _mnlo(result, c, "flexure_y")), c["shear_x"]["ratio"]
    assert c["interaction_H2_flanges"]["ratio"] == pytest.approx(math.sqrt(m**2 + v**2))
    assert "M6-3" in c["interaction_H2_flanges"]["result"]["basis"]


def test_h2_does_not_need_the_distortional_check(member_payload, validated_material):
    """Web compressed: flexure_y is INCOMPLETE by F4 (D8), but Maℓo of H2 needs only F3."""
    _, c = _checks(member_payload, Muy=-0.5, Vux=4.0)
    assert c["flexure_y"]["status"] == "INCOMPLETE" and c["interaction_H2_flanges"]["status"] == "PASS"


def test_h3(member_payload, validated_material):
    bearing = {"point": POINT, "Pw": 3.0, "source": "test"}
    result, c = _checks(member_payload, Mux=4.0, bearing=bearing)
    crippling, mnlo = c["web_crippling"], _mnlo(result, c)
    p_n = crippling["capacity"] / crippling["result"]["phi_w"]
    value = (0.91 * 3.0 / p_n + 4.0 / mnlo) / (1.33 * 0.9)
    assert c["interaction_H3"]["ratio"] == pytest.approx(max(value, 4.0 / (0.9 * mnlo)))
    assert p_n == pytest.approx(crippling["result"]["Pn_kN"])


def test_h3_moment_alone_governs_with_a_small_reaction(member_payload, validated_material):
    """With Pw → 0, M/1.33φMnℓo < M/φMnℓo: the separate condition M ≤ Maℓo of H3 rules."""
    _, c = _checks(member_payload, Mux=4.0, bearing={"point": POINT, "Pw": 0.01, "source": "test"})
    assert c["interaction_H3"]["result"]["governing"].startswith("M ≤ Maℓo")


def test_interactions_need_the_chapter_f_condition(member_payload, validated_material):
    _, c = _checks(member_payload, changes={"flexure": {"Cb": 1.0}}, Mux=4.0, Vuy=6.0)
    assert c["interaction_H2_web"]["status"] == "INCOMPLETE"
    assert c["interaction_H2_web"]["errors"][0]["details"]["missing"] == ["flexure.twisting_prevented"]


def test_both_methods_have_their_own_interactions(member_payload, validated_material):
    data = {**member_payload, **READY, "method": "both", "cases": [{"name": "c", "Mux": 4.0, "Vuy": 6.0}]}
    checks = [c for c in execute_payload(data)["cases"][0]["checks"] if c["check"] == "interaction_H2_web"]
    assert {c["method"]: c["status"] for c in checks} == {"DSM": "PASS", "EWM": "PASS"}
    dsm, ewm = (c["result"]["Malo"] for c in checks)
    assert "F3.2-1" in dsm["equation"] and "F3.1-1" in ewm["equation"] and dsm["Malo_kNm"] != ewm["Malo_kNm"]
