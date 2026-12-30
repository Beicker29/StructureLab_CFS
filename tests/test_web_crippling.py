"""Section G5 (M5): Tables G5-2 and G5-3 transcribed again, Eqs. G5-1 to G5-3 by hand, limits and the declaration."""
import math

import pytest

from cfs_design.codes.aisi_s100_24 import web_crippling as wc
from cfs_design.errors import ValidationError

from .conftest import execute_payload

# Second transcription, from the page images: C, CR, CN, Ch, φw LRFD, R/t; order EOF, IOF, ETF, ITF
P62_C = {True: [(4, .14, .35, .02, .85, 9), (13, .23, .14, .01, .90, 5), (7.5, .08, .12, .048, .85, 12), (20, .10, .08, .031, .85, 12)],
         False: [(4, .14, .35, .02, .80, 5), (13, .23, .14, .01, .90, 5), (13, .32, .05, .04, .90, 3), (24, .52, .15, .001, .80, 3)]}
P63_Z = {True: [(4, .14, .35, .02, .85, 9), (13, .23, .14, .01, .90, 5.5), (9, .05, .16, .052, .85, 12), (24, .07, .07, .04, .80, 12)],
         False: [(5, .09, .02, .001, .85, 5), (13, .23, .14, .01, .90, 5), (13, .32, .05, .04, .90, 3), (24, .52, .15, .001, .80, 3)]}
CASES = ("EOF", "IOF", "ETF", "ITF")
SECTION_R3 = {"H": 203.2, "B": 63.5, "D": 15.9, "t": 1.519, "R": 3.2}      # R/t = 2.1: inside every row


def _point(**changes):
    return {"x": 0.0, "N": 50.0, "load_case": "EOF", "fastened": True, "end_distance": 20.0, **changes}


def _run(member_payload, point, pw=1.0, **changes):
    case = {"name": "w", "bearing": {"point": point, "Pw": pw, "source": "test"}}
    result = execute_payload({**member_payload, "web_crippling": [point], **changes, "cases": [case]})
    checks = [c for c in result["cases"][0]["checks"] if c["check"] == "web_crippling"]
    assert len(checks) == 1
    return checks[0]


@pytest.mark.parametrize("table, page", [(wc.TABLE_G5_2_C, P62_C), (wc.TABLE_G5_3_Z, P63_Z)])
def test_tables_against_a_second_transcription(table, page):
    assert len(table) == 8
    for fastened, rows in page.items():
        for case, row in zip(CASES, rows, strict=True):
            c = table[(fastened, case)]
            assert (c.C, c.CR, c.CN, c.Ch, c.phi_w, c.R_t_max) == row


@pytest.mark.parametrize("shape", ["C_LIPPED", "Z_LIPPED"])
@pytest.mark.parametrize("fastened", [True, False])
@pytest.mark.parametrize("index", range(4))
def test_g5_1_by_hand(member_payload, validated_material, shape, fastened, index):
    section = {"shape": shape, **SECTION_R3, **({"lip_angle": 50} if shape == "Z_LIPPED" else {})}
    end_distance = 20.0 if CASES[index].startswith("E") else 1000.0
    check = _run(member_payload, _point(load_case=CASES[index], fastened=fastened, end_distance=end_distance), section=section)
    c, cr, cn, ch, phi, _ = (P62_C if shape == "C_LIPPED" else P63_Z)[fastened][index]
    t, h = 1.519, 203.2 - 2 * (3.2 + 1.519)
    p_n = c * t**2 * 340 * (1 - cr * math.sqrt(3.2 / t)) * (1 + cn * math.sqrt(50 / t)) * (1 - ch * math.sqrt(h / t)) / 1000
    assert check["status"] in ("PASS", "FAIL") and check["method"] is None
    assert check["capacity"] == pytest.approx(phi * p_n, rel=1e-12)       # Lo/h = 0.10 < 0.5: α = 1


def test_overhang_alpha_by_hand():
    assert wc.alpha_overhang(100, 100, 2) == pytest.approx(1.34 / 0.75)            # h/t = 50, Lo/h = 1
    assert wc.alpha_overhang(49, 100, 2) == 1.0 and wc.alpha_overhang(151, 100, 2) == 1.0
    assert wc.alpha_overhang(155, 155, 1) == 1.0                                   # h/t > 154
    assert wc.alpha_overhang(75, 150, 1) == 1.0                                    # 0.68: not below 1.0


def test_overhang_raises_the_end_strength(member_payload, validated_material):
    h, t = 203.2 - 2 * (3.2 + 1.519), 1.519
    end, over = _run(member_payload, _point()), _run(member_payload, _point(end_distance=h))
    alpha = 1.34 / (0.009 * h / t + 0.3)
    assert alpha < 1 and over["capacity"] == end["capacity"]                       # slender web: no gain
    stocky = {"shape": "C_LIPPED", "H": 120, "B": 50, "D": 15, "t": 2.0, "R": 4.0}
    h = 120 - 2 * 6.0
    end = _run(member_payload, _point(), section=stocky)
    over = _run(member_payload, _point(end_distance=h), section=stocky)
    alpha = 1.34 / (0.009 * h / 2.0 + 0.3)
    assert over["result"]["overhang"]["alpha"] == pytest.approx(alpha) and not over["result"]["overhang"]["capped_by_IOF"]
    assert over["capacity"] == pytest.approx(alpha * end["capacity"], rel=1e-12)


def test_overhang_is_capped_by_the_interior_strength(member_payload, validated_material):
    """p. 60: Pnc not larger than the interior one-flange strength. Long bearing on a stocky web."""
    stocky = {"shape": "C_LIPPED", "H": 80, "B": 40, "D": 12, "t": 3.0, "R": 3.0}
    h = 80 - 2 * 6.0
    point = _point(N=130.0, end_distance=1.4 * h)
    check = _run(member_payload, point, section=stocky)
    overhang = check["result"]["overhang"]
    p_iof = 13 * 9 * 340 * (1 - .23) * (1 + .14 * math.sqrt(130 / 3)) * (1 - .01 * math.sqrt(h / 3)) / 1000
    assert overhang["Pn_IOF_kN"] == pytest.approx(p_iof, rel=1e-12)
    assert overhang["capped_by_IOF"] and overhang["alpha"] * check["result"]["Pn_kN"] > p_iof
    assert check["capacity"] == pytest.approx(0.85 * p_iof, rel=1e-12)


@pytest.mark.parametrize("changes, section, variable", [
    ({"N": 15.0}, {}, "N_mm"),
    ({"N": 330.0}, {}, "N_t"),
    ({"N": 250.0}, {"H": 120, "t": 2.0}, "N_h"),
    ({"load_case": "ETF", "fastened": False}, {"R": 5.0}, "R_t"),
    ({"load_case": "ITF", "end_distance": 400.0}, {}, "end_distance_h"),
    ({"load_case": "ITF", "end_distance": 1000.0}, {"H": 112.0}, "depth_mm"),       # between 110 and 114.3 mm (M5-7)
    ({}, {"H": 254, "t": 1.2, "R": 2.4}, "h_t"),
])
def test_limits_are_out_of_scope(member_payload, validated_material, changes, section, variable):
    check = _run(member_payload, _point(**changes), section={"shape": "C_LIPPED", **SECTION_R3, **section})
    assert check["status"] == "OUT_OF_METHOD_SCOPE" and check["capacity"] is None
    assert variable in [v["variable"] for v in check["errors"][0]["details"]["violations"]]


@pytest.mark.parametrize("load_case, end_distance", [("EOF", 400.0), ("IOF", 100.0)])
def test_load_case_must_agree_with_the_end_distance(member_payload, validated_material, load_case, end_distance):
    with pytest.raises(ValidationError, match="contradicts end_distance"):
        _run(member_payload, _point(load_case=load_case, end_distance=end_distance))


def test_declaration(member_payload, validated_material):
    """M5-2: not declared → INCOMPLETE where V2 ≠ 0; [] → not checked."""
    def names(**changes):
        case = {"name": "v", "Vuy": 1.0}
        return {c["check"]: c for c in execute_payload({**member_payload, **changes, "cases": [case]})["cases"][0]["checks"]}

    missing = names()["web_crippling"]
    assert missing["status"] == "INCOMPLETE" and missing["errors"][0]["details"]["missing"] == ["web_crippling"]
    assert "web_crippling" not in names(web_crippling=[])


def test_unknown_pw_is_incomplete(member_payload, validated_material):
    assert _run(member_payload, _point(), pw=None)["status"] == "INCOMPLETE"


def test_repeated_station_is_rejected(member_payload):
    with pytest.raises(ValidationError):
        execute_payload({**member_payload, "web_crippling": [_point(), _point()]})
