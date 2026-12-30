"""Flexure by DSM (M4), AISI S100-24 Chapter F.

No independent oracle yet (DC-10): hand checks of the transcribed 2024 equations, limiting cases,
applicability per bending case (D-F5), statuses and decisions D-F1 to D-F4.
"""
import pytest

from cfs_design import engine
from cfs_design.codes.aisi_s100_24 import flexure as f
from cfs_design.execution import parse_member

from .conftest import execute_payload


@pytest.fixture
def beam(member_payload, validated_material):
    return {**member_payload, "flexure": {"Cb": 1.0, "twisting_prevented": True}, "buckling": {"Lm": 1000},
            "cases": [{"name": "c", "Mux": 3.0}]}


def _check(payload, index=0):
    return execute_payload(payload)["cases"][0]["checks"][index]


# --- equations -------------------------------------------------------------------------------------------------------

def test_mne_f2_2_branches_meet_at_half_mp():
    assert f.mne_dsm(100.0, 400.0) == pytest.approx(100 * (1 - 0.25 * 100 / 400))
    assert f.mne_dsm(100.0, 30.0) == 30.0
    assert f.mne_dsm(100.0, 50.0 + 1e-9) == pytest.approx(f.mne_dsm(100.0, 50.0), rel=1e-9)   # F2.2-1 meets F2.2-2


def test_mnl_f3_2_and_mnd_f4_use_the_2024_coefficients():
    assert f.mnl_dsm(1.2, 100.0, 1.0, 1.0, 1.0, 1e9) == pytest.approx(1.2 * 100 * 1.10 / 1.55)
    assert f.mnl_dsm(1.2, 100.0, 0.0, 0.5, 2.0, 1e9) == pytest.approx(1.2 * 100 / (1 + 0.55 * 0.5 * 4))
    assert f.mnd_dsm(120.0, 1.0, 1.0, 1.0, 1e9) == pytest.approx(120 * 1.07 / 1.60)
    assert f.mnd_dsm(120.0, 0.0, 2.0, 1.0, 1e9) == pytest.approx(120 / (1 + 0.60 * 2))


def test_strain_limit_my3_caps_local_and_distortional():
    m_p, m_y = 120.0, 100.0
    m_y3 = f.my3(m_p, m_y)
    assert m_y3 == pytest.approx(120 - 20 / 9)
    assert f.mnl_dsm(f.ks(m_p, m_y), m_y, 1.0, 1.0, 0.01, m_y3) == m_y3      # ks·M̄ne = Mp > My3
    assert f.mnd_dsm(m_p, 1.0, 1.0, 0.01, m_y3) == m_y3


def test_beta_s_has_a_floor_of_0_4():
    assert f.beta_s(100.0, 200.0) == 1.0
    assert f.beta_s(10.0, 200.0) == 0.4


# --- check -----------------------------------------------------------------------------------------------------------

def test_flexure_x_capacity_is_phi_times_the_smallest_nominal(beam):
    check = _check(beam)
    r = check["result"]
    nominal = {"F2": r["F2"]["Mne_kNm"], "F3": r["F3"]["Mnl_kNm"], "F4": r["F4"]["Mnd_kNm"]}
    assert check["status"] == "PASS" and check["chapter"] == "F" and r["governing"] == min(nominal, key=nominal.get)
    assert check["capacity"] == pytest.approx(0.90 * min(nominal.values()), rel=1e-12)
    assert check["ratio"] == pytest.approx(3.0 / check["capacity"])
    assert set(r["B4_1"]) == {"h_t", "b_t", "d_t", "R_t", "do_bo", "Fy"}                   # D-F5
    assert r["beta_s"] == 1.0 and r["alpha_s"]["local"] == r["alpha_s"]["distortional"] == 1.0   # D-F4


def test_flexure_x_by_hand_from_the_reported_values(beam):
    r = _check(beam)["result"]
    m_y, m_p = r["Sf_mm3"] * 340 / 1e6, r["Zf_mm3"] * 340 / 1e6
    assert r["My_kNm"] == pytest.approx(m_y) and r["Mp_kNm"] == pytest.approx(m_p)
    assert r["F2"]["Mne_kNm"] == pytest.approx(f.mne_dsm(m_p, r["F2"]["Mcre_kNm"]))
    lam_l = (min(r["F2"]["Mne_kNm"], m_y) / r["F3"]["Mcrl_kNm"]) ** 0.5
    assert r["F3"]["Mnl_kNm"] == pytest.approx(
        min(m_p / m_y * min(r["F2"]["Mne_kNm"], m_y) * (1 + 0.10 * lam_l**2) / (1 + 0.55 * lam_l**2), f.my3(m_p, m_y)))
    lam_d = (m_y / r["F4"]["Mcrd_kNm"]) ** 0.5
    assert r["F4"]["Mnd_kNm"] == pytest.approx(min(m_p * (1 + 0.07 * lam_d**2) / (1 + 0.60 * lam_d**2), f.my3(m_p, m_y)))


def test_demand_above_capacity_fails(beam):
    capacity = _check(beam)["capacity"]
    check = _check({**beam, "cases": [{"name": "c", "Mux": -1.01 * capacity}]})
    assert check["status"] == "FAIL" and check["demand"] == pytest.approx(1.01 * capacity)


def test_muy_sign_names_the_compressed_side_of_the_c(beam):
    """D-F2: Muy > 0 lip tips in compression; Muy < 0 web in compression, whose distortional is outside 2.3.3.2 (D8)."""
    tips = _check({**beam, "cases": [{"name": "c", "Muy": 0.5}]})
    r = tips["result"]
    assert tips["status"] == "PASS" and r["case"] == "flexure_y_tips_compression"
    assert r["alpha_s"]["local"] == 1.0 and r["alpha_s"]["distortional"] == 0.0             # D-F4
    assert set(r["B4_1"]) == {"b_t", "d_t", "R_t", "do_bo", "Fy"}                           # web in tension
    web = _check({**beam, "cases": [{"name": "c", "Muy": -0.5}]})
    assert web["status"] == "INCOMPLETE" and web["demand"] == 0.5 and web["capacity"] is None
    assert web["result"]["case"] == "flexure_y_web_compression" and web["result"]["missing_obligations"] == ["F4"]
    assert set(web["result"]["B4_1"]) == {"w_t", "b_t", "R_t", "do_bo", "Fy"}               # lips in tension


def test_z_about_y_is_incomplete(beam):
    z = {"shape": "Z_LIPPED", "H": 203.2, "B": 63.5, "D": 15.9, "t": 1.519, "R": 3.2, "lip_angle": 50}
    check = _check({**beam, "section": z, "cases": [{"name": "c", "Muy": 0.5}]})
    assert check["status"] == "INCOMPLETE" and check["errors"][0]["details"]["decision"] == "D8"
    assert _check({**beam, "section": z})["status"] == "PASS"


@pytest.mark.parametrize("flexure, code, detail", [
    ({"Cb": 1.0}, "INCOMPLETE_DATA", "D-F1"),
    ({"Cb": 1.0, "twisting_prevented": False}, "RULE_NOT_IMPLEMENTED", "D-F1"),
])
def test_chapter_f_condition_must_be_stated(beam, flexure, code, detail):
    check = _check({**beam, "flexure": flexure})
    assert check["status"] == "INCOMPLETE" and check["capacity"] is None
    assert check["errors"][0]["code"] == code and check["errors"][0]["details"]["decision"] == detail
    assert "Mnd_kNm" in check["result"]["F4"]                                               # the values are still reported


def test_missing_cb_blocks_global_and_local(beam):
    check = _check({**beam, "flexure": {"twisting_prevented": True}})
    assert check["status"] == "INCOMPLETE" and check["result"]["missing_obligations"] == ["F2", "F3"]


def test_inelastic_reserve_switch_is_gone(beam):
    """D-F3: the 2024 DSM always includes the inelastic reserve; the old switch is rejected."""
    from cfs_design.errors import ValidationError
    with pytest.raises(ValidationError):
        parse_member({**beam, "flexure": {"Cb": 1.0, "twisting_prevented": True, "inelastic_reserve": True}})


def test_table_b4_1_rows_follow_the_stress_state(beam):
    """D-F5: h/t ≤ 300 binds the web in bending (Mux) but not the web in tension (Muy > 0) nor in compression."""
    deep = {"shape": "C_LIPPED", "H": 400, "B": 60, "D": 15, "t": 1.0, "R": 2}            # h/t ≈ 394, w/t ≤ 500
    x = _check({**beam, "section": deep})
    assert x["status"] == "OUT_OF_METHOD_SCOPE"
    assert {v["variable"] for v in x["errors"][0]["details"]["violations"]} == {"h_t"}
    assert "h_t" not in _check({**beam, "section": deep, "cases": [{"name": "c", "Muy": 0.1}]})["result"]["B4_1"]
    column = _check({**beam, "section": deep, "cases": [{"name": "c", "Pu": 1.0}]})["result"]
    assert "h_t" not in column["B4_1"] and column["B4_1"]["w_t"] < 500                     # passes B4.1 (here λℓ > 5)


def test_local_slenderness_above_5_is_out_of_method_scope(beam, monkeypatch):
    """With b/t ≤ 160 and Fy ≤ 380 MPa λℓ stays below 5; Mcrℓ is scaled down to reach the limit."""
    real = engine.member_buckling

    def weak(member, section):
        out = real(member, section)
        out["flexure_x"]["local"]["value"] *= 1e-3
        return out

    monkeypatch.setattr(engine, "member_buckling", weak)
    check = _check(beam)
    assert check["status"] == "OUT_OF_METHOD_SCOPE" and check["result"]["F3"]["lambda_l"] > 5
    assert "Mnl_kNm" not in check["result"]["F3"]


def test_ewm_is_incomplete_until_m7(beam):
    checks = execute_payload({**beam, "method": "both"})["cases"][0]["checks"]
    assert [c["status"] for c in checks] == ["PASS", "INCOMPLETE"]
    assert checks[1]["errors"][0]["details"]["milestone"] == "M7"
