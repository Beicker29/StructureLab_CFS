"""The code against the independent oracles (DC-10): frozen references of tests/fixtures/, written by tests/oracles/ from the PDF.

Chapter D goes through its check (domain/tension.py). E2, E3.2, F2.1, F2.2 and H1.1 compare the functions of codes/; how the domain
feeds them (section, elastic loads, tension fiber) is covered by the tests of each chapter. A reference value is never changed to
make this pass.
"""
import json
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from cfs_design.codes.aisi_s100_24 import compression as e
from cfs_design.codes.aisi_s100_24 import flexure as f
from cfs_design.codes.aisi_s100_24 import interaction as h
from cfs_design.domain.tension import tension_check

FIXTURES = Path(__file__).parent / "fixtures"
ORACLES = Path(__file__).parent / "oracles"
CASES = [case for path in sorted(FIXTURES.glob("*/reference.json")) for case in json.loads(path.read_text(encoding="utf-8"))["cases"]]
TOLERANCE = 1e-12

Values = dict[str, Any]


def _e2(i: Values) -> Values:
    lam = e.lambda_c(i["Fy_MPa"], i["Fcre_MPa"])
    fn = e.fn_global(i["Fy_MPa"], lam)
    p_ne = e.pne(i["Ag_mm2"], fn)
    return {"lambda_c": lam, "Fn_MPa": fn, "Pne_N": p_ne, "phi_c": e.PHI_C, "phi_Pne_N": e.PHI_C * p_ne}


def _e3_2(i: Values) -> Values:
    lam = e.lambda_local(i["Pne_N"], i["Pcrl_N"])
    if lam > e.LAMBDA_DSM_MAX:
        return {"out_of_scope": True, "lambda_l": lam, "lambda_l_limit": e.LAMBDA_DSM_MAX}
    p_nl = e.pnl_dsm(i["Pne_N"], lam)
    return {"lambda_l": lam, "Pnl_N": p_nl, "phi_c": e.PHI_C, "phi_Pnl_N": e.PHI_C * p_nl}


def _f2_1(i: Values) -> Values:
    return {"My_Nmm": f.my(i["Sf_mm3"], i["Fy_MPa"])}


def _f2_2(i: Values) -> Values:
    m_p = f.mp(i["Zf_mm3"], i["Fy_MPa"])
    m_ne = f.mne_dsm(m_p, i["Mcre_Nmm"])
    return {**_f2_1(i), "Mp_Nmm": m_p, "Mne_Nmm": m_ne, "phi_b": f.PHI_B, "phi_Mne_Nmm": f.PHI_B * m_ne}


def _d(i: Values) -> Values:
    ctx: Any = SimpleNamespace(section=SimpleNamespace(properties={"A": i["Ag_mm2"]}),
                               material=SimpleNamespace(Fy=i["Fy_MPa"], Fu=i["Fu_MPa"]),
                               member=SimpleNamespace(tension=SimpleNamespace(Anet_Ag=i["Anet_mm2"] / i["Ag_mm2"])))
    check = tension_check(ctx, 1.0)
    assert check.capacity is not None
    out: Values = {"phi_Tn_N": check.capacity * 1e3, "governing": check.result["governing"]}
    for name in ("D2", "D3"):
        r = check.result[name]
        out |= {f"Tn_{name}_N": r["Tn_kN"] * 1e3, f"phi_t_{name}": r["phi_t"], f"phi_Tn_{name}_N": r["phi_Tn_kN"] * 1e3}
    return out


def _h1_1(i: Values) -> Values:
    maxt, mayt = h.maxt(i["Sftx_mm3"], i["Fy_MPa"]), h.maxt(i["Sfty_mm3"], i["Fy_MPa"])
    mx, my, t = i["Mux_Nmm"], i["Muy_Nmm"], i["Tu_N"] / i["Ta_N"]
    first, second = h.h1_1_1(mx / maxt, my / mayt, t), h.h1_1_2(mx / i["Max_Nmm"], my / i["May_Nmm"], t)
    return {"phi_b": h.PHI_B, "Maxt_Nmm": maxt, "Mayt_Nmm": mayt, "ratio_H1.1-1": first, "ratio_H1.1-2": second,
            "governing_ratio": max(first, second), "limit": h.LIMIT_H1,
            "governing": "H1.1-1" if first > second else "H1.1-2", "satisfied": max(first, second) <= h.LIMIT_H1}


PROVISIONS: dict[str, Callable[[Values], Values]] = {"E2": _e2, "E3.2": _e3_2, "F2.1": _f2_1, "F2.2": _f2_2, "D2, D3": _d, "H1.1": _h1_1}

# expected keys without a counterpart in the code: the text of the reason and the value before the cap
NOT_COMPARED = {"reason", "Pnl_uncapped_N"}


def _is_tie(case: Values) -> bool:
    """Exact tie or exact limit: a float may fall on either side, so the label is not compared, only the values."""
    expected = case["expected"]
    return "=" in expected.get("governing", "") or expected.get("governing_ratio") == expected.get("limit", "-")


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_code_matches_the_oracle(case):
    inputs = {k: float(v) for k, v in case["inputs"].items()}
    expected = {k: v for k, v in case["expected"].items() if k not in NOT_COMPARED}
    if case["provision"] == "H1.1" and expected.get("out_of_scope"):
        assert inputs["Tu_N"] < 0      # axial compression: the engine uses H1.2 (tests/test_interaction.py)
        return
    computed = PROVISIONS[case["provision"]](inputs)
    for key, value in expected.items():
        if isinstance(value, bool) or key == "governing":
            assert _is_tie(case) or computed[key] == value, key
        else:
            assert computed[key] == pytest.approx(float(value), rel=TOLERANCE, abs=TOLERANCE), key


def test_every_oracle_has_its_reference_and_does_not_import_the_package():
    oracles = {p.stem for p in ORACLES.glob("*.py") if not p.name.startswith("_")}
    assert oracles == {p.parent.name for p in FIXTURES.glob("*/reference.json")}
    assert not [p.name for p in ORACLES.glob("*.py") if "cfs_design" in p.read_text(encoding="utf-8")]
