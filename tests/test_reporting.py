"""The calculation report (M6-5): every substitution gives the value of the result, the content agreed with the user, text and PDF."""
import ast
import math
import re

import pytest

from cfs_design.execution import execute_template, parse_member
from cfs_design.reporting import pdf_bytes, render_text, report_blocks
from cfs_design.reporting.glossary import num, reason, translate

from .conftest import ROOT, write_bimoments, write_combinations, write_forces

LENGTHS = {"Lx": 3000, "Ly": 1000, "Lz": 1000}
Z = {"shape": "Z_LIPPED", "H": 203, "B": 67, "D": 19, "t": 2.0, "R": 4, "lip_angle": 50}
POINT = {"x": 0, "N": 50, "load_case": "EOF", "fastened": True, "end_distance": 20}
VERIFIED_IN_THE_PDF = {"2.1-1": "2-1", "2.1-2": "2-1", "2.3.1.1-1": "2-5", "2.3.1.2-1": "2-7",
                       "2.3.2.1-1": "2-10", "2.3.2.2-1": "2-10", "2.3.3.1-1": "2-13", "2.3.3.2-1": "2-14"}


def _report(member_payload, folder, rows, combinations=("U1",), **changes):
    write_combinations(folder / "combinations.xlsx", [(c, "Última", "Sí", "Última") for c in combinations])
    write_forces(folder / "forces.xlsx", [{"case": "U1", **r} for r in rows])
    template = {**member_payload, "lengths": LENGTHS, "flexure": {"twisting_prevented": True}, "tension": {"Anet_Ag": 0.9},
                "web_crippling": [], **changes}
    if template["etabs"].get("bimoments"):
        write_bimoments(folder / "bimoments.xlsx", [("9001", "U1", None, r["x"], r["B"]) for r in rows if "B" in r])
    result = execute_template(template, folder)
    return report_blocks(parse_member(template), result, "m.json"), result


def _value(text: str) -> float:
    """The number a substitution gives when somebody types it in a calculator."""
    for symbol, code in (("mín", "min"), ("máx", "max"), ("√", "sqrt"), ("π", "pi"), ("²", "**2"), ("⁶", "**6"), ("⁹", "**9"), ("^", "**"),
                         ("·", "*"), ("−", "-"), ("sen", "sin"), ("°", "*pi/180")):
        text = text.replace(symbol, code)
    assert re.fullmatch(r"[\d\s.,()*/+\-e]*(?:(?:min|max|sqrt|sin|pi)[\d\s.,()*/+\-e]*)*", text), text
    return eval(text, {"__builtins__": {}}, {"min": min, "max": max, "sqrt": math.sqrt, "sin": math.sin, "pi": math.pi})


def _steps(blocks):
    return [s for b in blocks if b["kind"] == "table" for s in b.get("steps", [])]


def _text(blocks):
    return render_text(blocks)


def _etabs(member_payload, **changes):
    return {**member_payload["etabs"], **changes}


SCENARIOS = {
    "tension_and_biaxial": ([{"x": 0.0, "P": 9.0, "V2": 2.0, "V3": 0.5, "M2": 0.1, "M3": 1.0}], {}),
    "tension_web_compressed": ([{"x": 0.0, "V3": 0.5, "M2": -0.1, "M3": 1.0}], {}),
    "compression_second_order": ([{"x": 0.0, "P": -9.0, "M2": 0.1, "M3": 1.0}], {"analysis": "second_order"}),
    "compression_p_delta": ([{"x": 0.0, "P": -9.0, "V2": 1.0, "M2": 0.1, "M3": 1.0}], {"analysis": "p_delta"}),
    "slender_column": ([{"x": 0.0, "P": -5.0}], {"lengths": {"Lx": 6000, "Ly": 6000, "Lz": 6000}}),
    "slender_beam": ([{"x": 0.0, "M3": 1.0}], {"lengths": {"Lx": 6000, "Ly": 6000, "Lz": 6000}}),
    "declared_cb_and_k_phi": ([{"x": 0.0, "M3": 1.0}], {"flexure": {"Cb": 1.0, "twisting_prevented": True},
                                                        "buckling": {"Lm": 300, "k_phi": 100}}),
    "z": ([{"x": 0.0, "P": -9.0, "V2": 1.0, "M3": 1.0}], {"section": Z, "analysis": "second_order"}),
    "bearing": ([{"x": 0.0, "V2": 2.0, "M3": 0.5}], {"web_crippling": [POINT]}),
    "bearing_overhang": ([{"x": 0.0, "V2": 2.0, "M3": 0.5}], {"web_crippling": [{**POINT, "end_distance": 150}],
                                                              "section": {"shape": "C_LIPPED", "H": 150, "B": 63.5, "D": 15.9, "t": 1.9,
                                                                          "R": 3}}),
}

SCENARIOS |= {
    "ewm": ([{"x": 0.0, "P": -9.0, "V2": 1.0, "M3": 1.0}], {
        "analysis": "second_order", "method": "EWM", "web_crippling": [POINT],
        "section": {"shape": "C_LIPPED", "H": 203.2, "B": 63.5, "D": 12, "t": 1.519, "R": 3.2}}),
    "undeclared_analysis": ([{"x": 0.0, "P": -5.0, "M3": 0.5}], {}),
    "finite_strip": ([{"x": 0.0, "P": -5.0, "M2": 0.1, "M3": 0.5}], {"analysis": "second_order", "buckling": {"source": "fsm"}}),
    "finite_strip_web_compressed": ([{"x": 0.0, "P": -5.0, "M2": -0.1}], {"analysis": "second_order", "buckling": {"source": "fsm"}}),
    "finite_strip_z": (SCENARIOS["z"][0], {**SCENARIOS["z"][1], "buckling": {"source": "fsm", "Lm": 300}}),
    "ewm_z": (SCENARIOS["z"][0], {**SCENARIOS["z"][1], "method": "EWM"}),
    "ewm_long": ([{"x": 0.0, "P": -3.0, "M3": 0.3}], {"analysis": "second_order", "method": "EWM",
                                                      "lengths": {"Lx": 6000, "Ly": 6000, "Lz": 6000}}),
    "ewm_stocky": ([{"x": 0.0, "P": -9.0, "V2": 1.0, "M3": 1.0}], {
        "analysis": "second_order", "method": "EWM", "lengths": {"Lx": 300, "Ly": 300, "Lz": 300},
        "section": {"shape": "C_LIPPED", "H": 150, "B": 35, "D": 15, "t": 3.0, "R": 3}}),
    "ewm_long_lip": ([{"x": 0.0, "P": -9.0, "M3": 1.0}], {
        "analysis": "second_order", "method": "EWM", "lengths": {"Lx": 3000, "Ly": 2000, "Lz": 2000},
        "section": {"shape": "C_LIPPED", "H": 203.2, "B": 63.5, "D": 25, "t": 1.519, "R": 3.2}}),
}

TWIST = {"flexure": {"twisting_prevented": False}, "torsion": {"shear_checked": True}, "bimoments": "bimoments.xlsx"}
SCENARIOS |= {
    "torsion": ([{"x": 0.0, "M2": 0.1, "M3": 1.0, "B": 0.02, "T": 0.01}], TWIST),
    "torsion_compression": ([{"x": 0.0, "P": -9.0, "V2": 1.0, "M3": 1.0, "B": -0.02}], {**TWIST, "analysis": "p_delta", "method": "both"}),
    "torsion_tension_z": ([{"x": 0.0, "P": 9.0, "M3": 1.0, "B": 0.02}], {**TWIST, "section": Z}),
}


SLOTTED = {"shape": "slotted", "dh": 38.1, "Lh": 101.6, "s": 609.6, "end_distance": 254}
CIRCULAR = {"shape": "circular", "dh": 63.5, "single": True, "end_distance": 300}
HOLED_POINT = {**POINT, "hole_distance": 100}
SECOND_ORDER = {"analysis": "second_order"}
STOCKY = {"section": {"shape": "C_LIPPED", "H": 100, "B": 50, "D": 18, "t": 3.2, "R": 3}, "lengths": {"Lx": 500, "Ly": 500, "Lz": 500}}
SCENARIOS |= {
    "holes": ([{"x": 0.0, "P": -9.0, "V2": 1.0, "M2": 0.1, "M3": 1.0}], {
        "analysis": "p_delta", "holes": SLOTTED, "method": "both", "web_crippling": [HOLED_POINT]}),
    "holes_tension": ([{"x": 0.0, "P": 9.0, "V2": 1.0, "M3": 1.0}], {"holes": CIRCULAR, "web_crippling": [
        {**HOLED_POINT, "N": 80, "load_case": "IOF", "end_distance": 400}]}),
    "holes_circular_ewm": ([{"x": 0.0, "P": -9.0, "M3": 1.0}], {
        **SECOND_ORDER, **STOCKY, "holes": {**CIRCULAR, "dh": 30}, "method": "EWM"}),
    "holes_circular_slender_ewm": ([{"x": 0.0, "P": -5.0}], {
        **SECOND_ORDER, "section": {"shape": "C_LIPPED", "H": 100, "B": 50, "D": 15, "t": 1.4, "R": 3}, "holes": {**CIRCULAR, "dh": 40},
        "method": "EWM"}),
    "holes_strip_ewm": ([{"x": 0.0, "V2": 1.0, "M3": 0.5}], {
        "section": {"shape": "C_LIPPED", "H": 150, "B": 50, "D": 15, "t": 1.2, "R": 3}, "holes": {**SLOTTED, "dh": 60},
        "method": "EWM"}),
    "holes_rectangular": ([{"x": 0.0, "P": -9.0, "V2": 1.0, "M3": 1.0}], {**SECOND_ORDER, "holes": {
        "shape": "rectangular", "dh": 60, "Lh": 100, "corner_radius": 5, "s": 700, "end_distance": 260}}),
    "holes_z": (SCENARIOS["z"][0], {**SCENARIOS["z"][1], "holes": SLOTTED}),
    "holes_longer_than_the_half_wave": ([{"x": 0.0, "P": -5.0, "M3": 0.5}], {
        **SECOND_ORDER, "holes": SLOTTED, "buckling": {"Lm": 100}}),
    "holes_finite_strip": ([{"x": 0.0, "P": -5.0, "M2": 0.1, "M3": 0.5}], {
        **SECOND_ORDER, "holes": SLOTTED, "buckling": {"source": "fsm"}}),
    "holes_torsion": ([{"x": 0.0, "M3": 1.0, "B": 0.02}], {**TWIST, "holes": SLOTTED}),
}


def _scenario(name, member_payload, folder):
    rows, changes = SCENARIOS[name]
    changes = dict(changes)
    folder.mkdir(exist_ok=True)
    etabs = {k: changes.pop(k) for k in ("analysis", "bimoments") if k in changes}
    return _report(member_payload, folder, rows, etabs=_etabs(member_payload, **etabs), **changes)


@pytest.mark.parametrize("name", SCENARIOS)
def test_every_substitution_gives_the_value_of_the_result(member_payload, tmp_path, validated_material, name):
    """The formulas of the report are text: this is what keeps them equal to the ones the engine evaluates."""
    blocks, result = _scenario(name, member_payload, tmp_path)
    steps = _steps(blocks)
    checks = [c for c in result["cases"][0]["checks"] if c["ratio"] is not None]
    assert checks and len(steps) > 3 * len(checks)
    for step in steps:
        if step.substitution:
            assert _value(step.substitution) == pytest.approx(step.value, rel=1e-3, abs=1e-6), step


def test_the_scenarios_cover_every_branch(member_payload, tmp_path, validated_material):
    formulas = {s.formula for name in SCENARIOS for s in _steps(_scenario(name, member_payload, tmp_path / name)[0])}
    text = " | ".join(formulas)
    for expected in ("λc ≤ 1.5", "λc > 1.5", "Mcre > 0.5·Mp", "Mcre ≤ 0.5·Mp", "B1 = Cm", "α·Pn ≤ Pn,IOF", "(Cb·ro/2)", "Cs·|j|", "Pex·Pt",
                     "E·I2", "0.91·P/Pn", "P/Pa + Mx/Max", "− T/Ta", "Vn,ala", "Pnℓ = Ae·Fn", "Mnℓ = Sec·Fn", "Mnℓo = Sec·Fn",
                     "Fcre ≥ 2.78·Fy", "0.56·Fy < Fcre", "Fcre ≤ 0.56·Fy", "b = w, w/t ≤ 0.328·S", "D/w ≤ 0.25", "D/w > 0.25", "ho/bo > 4",
                     "ψ > 0.236", "λ ≤ 0.673", "λ > 0.673", "k = 0.578/(ψ + 0.34)", "k = 0.43",
                     "By = Fy·Cw/ωn,máx", "Mx/Max + My/May + B/Ba", "P/Pa + Mx/Max + B/Ba", "T/Ta + Mx/Max + B/Ba",
                     "Mx/Mxat + T/Ta + B/Ba",
                     "Ix,prom = [Ix·(s − Lh)", "Ixy,prom", "Cw,neta", "Pcrℓ,neta = Ag", "Mcrℓ,neta = Sfc", "·Aneta/Ag", "·Sfc,neta/Sfc",
                     "tr = 0, Lh > Ldh",
                     "Fcrd = mín(Fcrd,tr, Fcrd,t)", "tr = t·(1 − Lh/Ldh)", "Pnℓ,neta = 1.2", "Mnℓ,neta = Mp,neta", "ks·My)] ≤ My3,neta",
                     "Pnd = 1.2·Py,neta", "Mnd = Mp,neta", "Fcre·Ag/Aneta", "Fcre·Sfc/Sfc,neta", "b = w − dh, λ ≤ 0.673",
                     "b = w·[1 − 0.22/λ − 0.8·dh/w", "w = (h − dh)/2", "dh,eq =", "kv = mín(kv,1", "αvh =", "Rc = 1.01", "Rc = 0.90",
                     "Anet = mín((Anet/Ag)·Ag, Aneta)"):
        assert expected in text, expected


def test_equations_are_cited_with_the_page_of_the_transcription(member_payload, tmp_path, validated_material):
    """Each `Ec. X (p. Y)` of the report agrees with the docstring of codes/ that transcribes equation X."""
    files = (ROOT / "src/cfs_design/codes/aisi_s100_24").glob("*.py")
    source = [line for p in files for line in p.read_text(encoding="utf-8").splitlines()]
    cited = set()
    for name in SCENARIOS:
        for step in _steps(_scenario(name, member_payload, tmp_path / name)[0]):
            cited |= set(re.findall(r"Ec\. (\S+) \(p\. ([\d-]+)\)", step.reference))
    assert len(cited) > 40
    for equation, page in sorted(cited):
        if equation in VERIFIED_IN_THE_PDF:
            assert page == VERIFIED_IN_THE_PDF[equation]
            continue
        lines = [line for line in source if re.search(rf"(?<![\d.]){re.escape(equation)}(?!\d)", line)]
        assert any(re.search(rf"(?<![\d-]){page}(?![\d-])", line) for line in lines), (equation, page, lines)


@pytest.mark.parametrize("buckling, warned", [({"Lm": 300, "k_phi": 100}, True), ({"k_phi": 100}, False), ({"Lm": 300}, False)])
def test_a_declared_lm_that_is_not_used_is_warned(member_payload, tmp_path, validated_material, buckling, warned):
    """A2-1: with continuous rotational stiffness, Lm = Lcrd (2.3.3, p. 2-14)."""
    text = _text(_report(member_payload, tmp_path, [{"x": 0.0, "M3": 1.0}], buckling=buckling)[0])
    assert ("Aviso: el Lm declarado es menor que Lcrd y no se usa" in text) is warned


def test_only_the_worst_case_of_each_check_is_developed(member_payload, tmp_path, validated_material):
    rows = [{"x": x, "M3": m} for x, m in ((0.0, 0.5), (1.0, 1.5), (2.0, 1.0))]
    text = _text(_report(member_payload, tmp_path, rows)[0])
    assert text.count("### 4.") == 1 and "Caso: 9001 · U1 · x = 1.000 m" in text
    assert "Caso: 9001 · U1 · x = 0.000 m" not in text


def test_largest_ratio_of_every_combination_without_crossing(member_payload, tmp_path, validated_material):
    """One row per combination, Max and Min apart, with the ratio of the result."""
    rows = [{"x": x, "case": "U1", "step": s, "M3": m} for s, m0 in (("Max", 1.0), ("Min", 0.4)) for x, m in ((0.0, m0), (1.0, 2 * m0))]
    rows += [{"x": 0.0, "case": "U2", "M3": 0.2}]
    blocks, result = _report(member_payload, tmp_path, rows, combinations=("U1", "U2"))
    table = next(b for b in blocks if b["kind"] == "table" and "Razón máx." in b["headers"] and "Combinación" in b["headers"])
    ratios = {c["name"]: c["ratio"] for c in result["cases"]}
    assert [(r[1], r[2], r[4]) for r in table["rows"]] == [
        ("U1 Max", f"{ratios['9001 · U1 Max · x = 1.000 m']:.3f}", "1.000"),
        ("U1 Min", f"{ratios['9001 · U1 Min · x = 1.000 m']:.3f}", "1.000"),
        ("U2", f"{ratios['9001 · U2 · x = 0.000 m']:.3f}", "0.000")]


def test_cases_without_result_are_listed_with_their_reason(member_payload, tmp_path, validated_material):
    rows = [{"x": 0.0, "M3": 1.0, "M2": -0.1}, {"x": 1.0, "M3": 1.0}]
    text = _text(_report(member_payload, tmp_path, rows)[0])
    assert "RESULTADO: INCOMPLETO" in text and "El miembro no está verificado" in text
    chapter = text.split("## 6. Casos sin resultado")[1].split("## 7.")[0]
    assert "no cubre el distorsional con el alma en compresión" in chapter and "Sin resultado: Flexión sobre y (M2)." in chapter
    assert re.search(r"9001\s+U1\s+1\s+0\.000\s+R1, R2", chapter)


def test_a_failure_is_not_hidden_by_an_incomplete_case(member_payload, tmp_path, validated_material):
    blocks, result = _report(member_payload, tmp_path, [{"x": 0.0, "M3": 50.0, "M2": -0.1}])
    assert result["status"] == "INCOMPLETE" and any("NO CUMPLEN" in b.get("text", "") for b in blocks if b["kind"] == "alert")


def test_out_of_scope_names_the_variable_and_the_limit(member_payload, tmp_path, validated_material):
    section = {"shape": "C_LIPPED", "H": 203.2, "B": 63.5, "D": 55, "t": 1.519, "R": 3.2}
    text = _text(_report(member_payload, tmp_path, [{"x": 0.0, "M3": 1.0}], section=section)[0])
    assert "FUERA DEL ALCANCE DEL MÉTODO" in text and re.search(r"do/bo = 0\.86614 > 0\.7", text)


def test_unstable_member_and_missing_data(member_payload, tmp_path, validated_material):
    rows = [{"x": 0.0, "P": -500.0, "M3": 1.0}]
    text = _text(_report(member_payload, tmp_path, rows, etabs=_etabs(member_payload, analysis="p_delta"))[0])
    assert "el miembro es inestable" in text
    text = _text(_report(member_payload, tmp_path, [{"x": 0.0, "P": 5.0, "V2": 1.0}], tension=None, web_crippling=None)[0])
    assert "Dato que falta: tension.Anet_Ag." in text and "Dato que falta: web_crippling." in text


def test_a_blocked_section_still_has_a_report(member_payload, tmp_path, validated_material):
    section = {"shape": "HAT", "H": 100, "B": 50, "t": 1.5}
    blocks, _ = _report(member_payload, tmp_path, [{"x": 0.0, "M3": 1.0}], section=section)
    assert "La forma HAT está fuera del alcance" in _text(blocks) and pdf_bytes(blocks).startswith(b"%PDF")


def test_constant_messages_of_the_engine_are_translated():
    """Messages written as a plain string in domain/ and buckling/; one without translation would reach the report in English."""
    messages = []
    for folder in ("domain", "buckling"):
        for path in (ROOT / "src/cfs_design" / folder).glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("IncompleteDataError", "RuleNotImplementedError",
                                                                                   "OutOfMethodScopeError"):
                    if isinstance(node.args[0], ast.Constant):
                        messages.append(node.args[0].value)
    assert len(messages) > 20
    assert [m for m in messages if translate(m) == m] == []


def test_unknown_message_is_shown_as_it_is():
    assert reason({"message": "something new", "details": {}}) == "something new"


def test_number_format():
    assert [num(v) for v in (0, 340.0, 2580, 31969.71, 0.16430411, 0.0009, 2.105e9, -41.8485)] == [
        "0", "340", "2580", "31970", "0.1643", "0.0009", "2.1050e+09", "-41.849"]


def test_pdf_has_the_same_content(member_payload, tmp_path, validated_material, monkeypatch):
    """The PDF is drawn with a system font and, where there is none, with the Latin-1 font of every PDF reader."""
    blocks, _ = _report(member_payload, tmp_path, *SCENARIOS["tension_and_biaxial"][:1])
    assert pdf_bytes(blocks).startswith(b"%PDF")
    monkeypatch.setattr("cfs_design.reporting.pdf._FONTS", ())
    assert pdf_bytes(blocks).startswith(b"%PDF")


def test_the_report_says_what_torsion_does_not_cover(member_payload, tmp_path, validated_material):
    """M8-8, M8-11, M8-16."""
    text = " ".join(_text(_scenario("torsion_tension_z", member_payload, tmp_path)[0]).split())
    for expected in ("Bn = By no considera el pandeo", "Criterio del proyecto, no de AISI S100-24",
                     "Esta memoria no los verifica", "B (kN·m²)"):
        assert expected in text, expected
    assert "Bn = By no considera el pandeo" not in _text(_scenario("torsion", member_payload, tmp_path / "c")[0])


def test_missing_torsion_data_are_explained_in_spanish(member_payload, tmp_path, validated_material):
    """A row without its bimoment and the undeclared shear, with their warnings."""
    rows = [{"x": 0.0, "M3": 1.0, "B": 0.0, "T": 0.01}, {"x": 1.0, "M3": 1.0}]
    changes = {"flexure": {"twisting_prevented": False}, "etabs": _etabs(member_payload, bimoments="bimoments.xlsx")}
    blocks, result = _report(member_payload, tmp_path, rows, **changes)
    messages = [e["message"] for c in result["cases"] for k in c["checks"] for e in k["errors"]] + result["etabs"]["warnings"]
    assert len(set(messages)) >= 5
    assert not [m for m in messages if translate(m) == m]
    assert "Un bimomento nulo se escribe como 0" in _text(blocks)
