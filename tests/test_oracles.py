"""The code against the independent oracles (DC-10): frozen references of tests/fixtures/, written by tests/oracles/ from the PDF.

Chapter D goes through its check (domain/tension.py), and the global buckling and the length Ld of Appendix 2 through buckling/. The
rest compares the functions of codes/; how the domain feeds them (section, stresses, tension fiber) is covered by the tests of each
chapter. The adapters of group 3 and M1 are in oracle_adapters.py, and those
of web holes in hole_adapters.py. A reference value is never changed to make this pass: a value where
the code differs is listed in DIFFERENCES with its reason, and a case outside the scope of the code in NOT_IMPLEMENTED.
"""
import json
import math
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from cfs_design.buckling import analytical
from cfs_design.codes.aisi_s100_24 import appendix_2 as a2
from cfs_design.codes.aisi_s100_24 import compression as e
from cfs_design.codes.aisi_s100_24 import flexure as f
from cfs_design.codes.aisi_s100_24 import interaction as h
from cfs_design.domain.tension import tension_check
from cfs_design.errors import OutOfMethodScopeError, RuleNotImplementedError, ValidationError

from .hole_adapters import HOLE_ADAPTERS
from .oracle_adapters import ADAPTERS, NOT_IN_CODE

FIXTURES = Path(__file__).parent / "fixtures"
ORACLES = Path(__file__).parent / "oracles"
CASES = [{**case, "oracle": path.parent.name, "id": ("holes " if path.parent.name == "holes" else "") + case["id"]}
         for path in sorted(FIXTURES.glob("*/reference.json")) for case in json.loads(path.read_text(encoding="utf-8"))["cases"]]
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


def _e4(i: Values) -> Values:
    p_y = e.py(i["Ag_mm2"], i["Fy_MPa"])
    lam = e.lambda_distortional(p_y, i["Pcrd_N"])
    if lam > e.LAMBDA_DSM_MAX:
        return {"out_of_scope": True, "Py_N": p_y, "lambda_d": lam, "lambda_d_limit": e.LAMBDA_DSM_MAX, "phi_c": e.PHI_C}
    p_nd = e.pnd_dsm(p_y, lam)
    return {"Py_N": p_y, "lambda_d": lam, "Pnd_N": p_nd, "phi_c": e.PHI_C, "phi_Pnd_N": e.PHI_C * p_nd}


def _f2_1(i: Values) -> Values:
    return {"My_Nmm": f.my(i["Sf_mm3"], i["Fy_MPa"])}


def _f2_2(i: Values) -> Values:
    m_p = f.mp(i["Zf_mm3"], i["Fy_MPa"])
    m_ne = f.mne_dsm(m_p, i["Mcre_Nmm"])
    return {**_f2_1(i), "Mp_Nmm": m_p, "Mne_Nmm": m_ne, "phi_b": f.PHI_B, "phi_Mne_Nmm": f.PHI_B * m_ne}


def _bending(i: Values) -> Values:
    """Values of F3.2 and F4 that do not depend on the mode."""
    m_y, m_p = f.my(i["Sf_mm3"], i["Fy_MPa"]), f.mp(i["Zf_mm3"], i["Fy_MPa"])
    return {"My_Nmm": m_y, "Mp_Nmm": m_p, "ks": f.ks(m_p, m_y), "beta_s": f.beta_s(i["yc_mm"], i["d_mm"]), "My3_Nmm": f.my3(m_p, m_y),
            "phi_b": f.PHI_B}


def _f3_2(i: Values) -> Values:
    b = _bending(i)
    m_ne = f.mne_bar(i["Mne_Nmm"], b["My_Nmm"])
    lam = f.lambda_local(m_ne, i["Mcrl_Nmm"])
    b |= {"Mne_bar_Nmm": m_ne, "lambda_l": lam}
    if lam > f.LAMBDA_DSM_MAX:
        return b | {"out_of_scope": True, "lambda_l_limit": f.LAMBDA_DSM_MAX}
    m_nl = f.mnl_dsm(b["ks"], m_ne, i["alpha_s"], b["beta_s"], lam, b["My3_Nmm"])
    return b | {"Mnl_Nmm": m_nl, "phi_Mnl_Nmm": f.PHI_B * m_nl}


def _f4(i: Values) -> Values:
    b = _bending(i)
    lam = f.lambda_distortional(b["My_Nmm"], i["Mcrd_Nmm"])
    b["lambda_d"] = lam
    if lam > f.LAMBDA_DSM_MAX:
        return b | {"out_of_scope": True, "lambda_d_limit": f.LAMBDA_DSM_MAX}
    m_nd = f.mnd_dsm(b["Mp_Nmm"], i["alpha_s"], b["beta_s"], lam, b["My3_Nmm"])
    return b | {"Mnd_Nmm": m_nd, "phi_Mnd_Nmm": f.PHI_B * m_nd}


def _member(i: Values, is_c: bool) -> Any:
    """What buckling/analytical.py reads of a member, from the data of the oracle."""
    names = {"Ag_mm2": "A", "Ix_mm4": "Ix", "Iy_mm4": "Iy", "I_minor_mm4": "I2", "ro_mm": "ro", "xo_mm": "xo", "J_mm4": "J", "Cw_mm6": "Cw",
             "j_mm": "j_asym"}
    p = {names[k]: v for k, v in i.items() if k in names}
    return SimpleNamespace(p=p, g=p, is_c=is_c, cb=i.get("Cb"), kxlx=i.get("KxLx_mm"), kyly=i.get("KyLy_mm"), ktlt=i.get("KtLt_mm"),
                           pt=lambda ktlt: a2.torsional_buckling_force(p["ro"], p["J"], p["Cw"], ktlt))


def _global_compression(i: Values) -> Values:
    single = i["symmetry"] == "single"
    r = analytical._compression_global(_member(i, single))
    modes = {k: v * 1e3 for k, v in r["modes_kN"].items()}
    out = {"Pex_N": modes["flexural_x"], "Pey_N": modes["flexural_y"], "Pt_N": r["terms"]["Pt_kN"] * 1e3, "governing": r["mode"],
           "Pcre_N": r["value"] * 1e3, "Fcre_MPa": r["stress_MPa"]}
    if single:
        return out | {"beta": r["terms"]["beta"], "P_flexural_torsional_N": modes["flexural_torsional"]}
    if i["KL_minor_mm"] != max(i["KxLx_mm"], i["KyLy_mm"]):
        # D10: the engine takes max(KxLx, KyLy) for the minor principal axis; here the length is a datum of the oracle
        modes["flexural_minor_principal"] = a2.flexural_buckling_force(i["I_minor_mm4"], i["KL_minor_mm"])
        governing = min(modes, key=lambda k: modes[k])
        out |= {"governing": governing, "Pcre_N": modes[governing], "Fcre_MPa": modes[governing] / i["Ag_mm2"]}
    return out | {"P_minor_N": modes["flexural_minor_principal"]}


def _global_flexure(i: Values) -> Values:
    kind = i["kind"]
    if kind == "Cb":
        if i["free_end_unbraced"]:
            return {"Cb": 1.0}      # declared by the user: the engine does not detect cantilevers (docs/etabs.md)
        return {"Cb": a2.cb_moment_gradient(*(abs(i[f"{m}_Nmm"]) for m in ("Mmax", "MA", "MB", "MC")))}
    m = _member(i, kind != "Z_x")
    m.p |= {k: i["Sfc_mm3"] for k in ("Sx", "Sy_tip", "Sy_web")} | ({"xo": -45.0} if kind == "C_y" else {})
    r = analytical._flexure_global(m, "y" if kind == "C_y" else "x", i.get("compression_side") == "lips")
    terms = {k.removesuffix("_kN") + "_N": v * 1e3 for k, v in r["terms"].items() if k.endswith("_kN")}
    return {**terms, "Mcre_Nmm": r["value"] * 1e6, "Fcre_MPa": r["stress_MPa"], "Cs": r["terms"].get("Cs")}


def _local(i: Values) -> Values:
    plates = {k: a2.plate_buckling_stress(p["k"], p["t_mm"], p["w_mm"]) for k, p in i["elements"].items()}
    out: Values = {"Fcr_elements_MPa": plates}
    if i["member"] == "flexure":
        plates = {k: v * i["yc_mm"] / i["elements"][k]["y_mm"] for k, v in plates.items()}
        out["Fcr_extreme_fiber_MPa"] = plates
    governing = min(plates, key=lambda k: plates[k])
    name, factor = ("Mcrl_Nmm", i["Sfc_mm3"]) if i["member"] == "flexure" else ("Pcrl_N", i["Ag_mm2"])
    return {**out, "governing": governing, "Fcrl_MPa": plates[governing], name: factor * plates[governing]}


def _flange(i: Values) -> a2.FlangeProperties:
    if i["shape"] == "C":
        return a2.flange_properties_c(i["b_mm"], i["d_mm"], i["t_mm"])
    return a2.flange_properties_z(i["b_mm"], i["d_mm"], i["t_mm"], math.radians(i["theta_deg"]))


def _table_2_3_3_1(i: Values) -> Values:
    units = {"Af": "mm2", "Jf": "mm4", "Ixf": "mm4", "Iyf": "mm4", "Ixyf": "mm4", "Cwf": "mm6",
             "xof": "mm", "xhf": "mm", "yhf": "mm", "yof": "mm"}
    flange = _flange(i)
    return {f"{k}_{unit}": getattr(flange, k) for k, unit in units.items()}


def _ld(i: Values, lcrd: float) -> float:
    return analytical._Member.ld(SimpleNamespace(lm=i["Lm_mm"], k_phi=i["k_phi_N"]), lcrd)[0]      # type: ignore[arg-type]


def _stiffnesses(lcrd: float, ld: float, k_fe: float, k_we: float, k_fg: float, k_wg: float) -> Values:
    return {"Lcrd_mm": lcrd, "Ld_mm": ld, "k_phi_fe_N": k_fe, "k_phi_we_N": k_we, "k_phi_fg_mm2": k_fg, "k_phi_wg_mm2": k_wg}


def _distortional_compression(i: Values) -> Values:
    flange, t, ho = _flange(i), i["t_mm"], i["ho_mm"]
    lcrd = a2.lcrd_compression(flange, t, ho)
    ld = _ld(i, lcrd)
    k = (a2.k_phi_fe(flange, ld), a2.k_phi_we_compression(t, ho), a2.k_phi_fg_compression(flange, ld), a2.k_phi_wg_compression(t, ho, ld))
    fcrd = a2.fcrd_compression(k[0], k[1], i["k_phi_N"], k[2], k[3])
    return _stiffnesses(lcrd, ld, *k) | {"Fcrd_MPa": fcrd, "Pcrd_N": i["Ag_mm2"] * fcrd}


def _distortional_flexure(i: Values) -> Values:
    flange, t, xi = _flange(i), i["t_mm"], (i["f1_MPa"] - i["f2_MPa"]) / i["f1_MPa"]
    if i["axis"] == "perpendicular_to_web":
        lcrd = a2.lcrd_flexure_perpendicular(flange, t, i["ho_mm"])
        ld = _ld(i, lcrd)
        k = (a2.k_phi_fe(flange, ld), a2.k_phi_we_flexure_perpendicular(t, i["ho_mm"], ld), a2.k_phi_fg_flexure(flange, ld),
             a2.k_phi_wg_flexure_perpendicular(t, i["ho_mm"], ld, xi))
        extra = {"xi_web": xi}
    else:
        he, psi = a2.he_parallel(flange), i["fcg_MPa"] / i["f1_MPa"]
        lcrd = a2.lcrd_flexure_parallel(flange, t, he)
        ld = _ld(i, lcrd)
        k = (a2.k_phi_fe(flange, ld), a2.k_phi_we_flexure_parallel(t, he, ld), a2.k_phi_fg_flexure_parallel(flange, ld, psi, xi), 0.0)
        extra = {"he_mm": he, "xi_f": xi, "psi_f": psi}
    fcrd = a2.fcrd_flexure(i["beta"], k[0], k[1], i["k_phi_N"], k[2], k[3])
    return _stiffnesses(lcrd, ld, *k) | extra | {"Fcrd_MPa": fcrd, "Mcrd_Nmm": i["Sfc_mm3"] * fcrd}


def _2_3_4(i: Values) -> Values:
    if i["kind"] == "coefficients":
        return {"kv": a2.kv_flange_restraint(i["epsilon"], i["Lv_over_h"])}
    member: Any = SimpleNamespace(section=SimpleNamespace(elements={"h": i["h_mm"], "b": i["b_mm"]}), t=i["t_mm"],
                                  flange=_flange(i), holes=None)
    web = analytical._shear(member)["web"]
    return {"Lv_mm": web["Lv_mm"], "k_phi_fe_N": a2.k_phi_fe(member.flange, web["Lv_mm"]), "epsilon": web["epsilon"], "kv": web["kv"],
            "Vcr_N": web["value"] * 1e3}


def _d(i: Values) -> Values:
    ctx: Any = SimpleNamespace(section=SimpleNamespace(properties={"A": i["Ag_mm2"]}, net=None),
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


PROVISIONS: dict[str, Callable[[Values], Values]] = {
    "E2": _e2, "E3.2": _e3_2, "E4": _e4, "F2.1": _f2_1, "F2.2": _f2_2, "F3.2": _f3_2, "F4": _f4, "D2, D3": _d, "H1.1": _h1_1,
    "2.3.1.1": _global_compression, "2.3.1.2": _global_flexure, "2.3.2": _local, "Table 2.3.3-1": _table_2_3_3_1,
    "2.3.3.1": _distortional_compression, "2.3.3.2": _distortional_flexure,
    "2.3.4": _2_3_4, **ADAPTERS,
}

_CM = "M6-1: the engine always takes Cm = 1.0, conservative; the oracle uses the Cm of the end moments (C1.2.1.1, p. 34)"
_DEPTH = "M5-7: minimum depth of 4.5 in. = 114.3 mm; the oracle takes the 110 mm printed in Table G5-2 (p. 62)"
_ITERATION = "convergence of the neutral axis, 1e-12 of H: about 2e-12 in the web"
_PLASTIC = "plastic axis y inside a corner, integrated numerically: up to 1e-10"
_WEB = {"web.f2_MPa", "web.psi", "web.k", "web.Fcrl_MPa", "web.ineffective_mm"}
_FLANGE_K = "D6: k = 4 for the flange in local buckling (Commentary, pp. 2-42 and 2-43); the oracle takes the k of 1.3 at a given stress"
_FLANGE = {"flange.k", "flange.Fcr_plate_MPa", "flange.Fcr_gross_basis_MPa"}
_FLANGE_FLEXURE = _FLANGE | {"flange.Fcr_extreme_fiber_MPa"}
_CAP = "M9-11 (user): Fcrd with tr is not taken larger than without holes; the oracle applies the literal Eq. 2.3.3.3-1"
DIFFERENCES: dict[str, tuple[set[str], str]] = {
    **dict.fromkeys(("holes distortional-02", "holes distortional-03"), ({"Fcrd_MPa", "Pcrd_N"}, _CAP)),
    **dict.fromkeys((f"holes section-{n:02}" for n in range(1, 7)), ({"gross.Zy_mm3"}, _PLASTIC)),
    **dict.fromkeys(("holes section-07", "holes section-08"), ({"gross.Zy_mm3", "net.Zy_mm3"}, _PLASTIC)),
    **dict.fromkeys((f"holes local-{n:02}" for n in range(1, 5)), (_FLANGE, _FLANGE_K)),
    **dict.fromkeys(("holes local-05", "holes local-06"), (_FLANGE_FLEXURE, _FLANGE_K)),
    "holes local-07": (_FLANGE_FLEXURE | {"governing_gross", "Fcrl_gross_MPa", "Mcrl_gross_Nmm"}, _FLANGE_K),
    "holes F3.1-02": ({"web.f2_MPa", "web.k", "web.ineffective_mm", "web.Fcrl_MPa"}, _ITERATION),
    "holes F3.1-03": ({"web.f2_MPa", "web.Fcrl_MPa"}, _ITERATION), "holes F3.1-04": ({"web.f2_MPa"}, _ITERATION),
    "G5-50": ({"scope"}, _DEPTH), "G5-52": ({"scope"}, _DEPTH),
    "G5-60": ({"scope"}, "the engine rejects EOF beyond 1.5h, which is interior loading (p. 61); the oracle takes α = 1"),
    "C1.2.1.1-02": ({"Cm", "B1", "M_Nmm"}, _CM), "C1.2.1.1-04": ({"Cm", "B1", "M_Nmm"}, _CM),
    "section-08": (_WEB, _ITERATION), "section-12": (_WEB, _ITERATION),
    **dict.fromkeys(("C-02", "C-03", "Z-01", "Z-02", "Z-03", "Z-04", "Z-05"), ({"Zy_mm3"}, _PLASTIC)),
}
"""Values where the code gives something else than the oracle ("scope": it gives no value, or the oracle does not). The set of each case is
exact: the other values of the case must agree, and one that starts to agree also fails."""

_TENSION = "lip with tension (Eqs. 1.2.2-4 to -7): it does not occur in bending about x"
NOT_IMPLEMENTED = {
    **dict.fromkeys(("rho-06", "rho-07", "rho-08", "rho-09", *(f"1.2.2-{n:02}" for n in range(4, 12))), _TENSION),
    "2.3.4-11": "transverse web stiffeners (M5-5)", "G5-45": "web at an angle other than 90°",
    "C1.2.1.1-05": "effective length method (M6-1)", "C1.2.1.1-09": "B2 (M6-1)", "C1.2.1.1-10": "B2 (M6-1)",
}

NOT_COMPARED = {
    "reason", "Pnl_uncapped_N", "Pnd_uncapped_N", "Mnl_uncapped_Nmm", "Mnd_uncapped_Nmm",     # text and values before the cap
    "beta_uncapped",                                                    # Eq. 2.3.3.2-3: the code always takes β = 1.0 (D7)
    "Pnl_E3_2_3_uncapped_N", "Mnl_F3_2_6_uncapped_Nmm",
    "Mcre_alternative_Nmm", "Fcre_alternative_MPa",                     # Eq. 2.3.1.2.3-2: alternative permitted, not used
    "Vn_uncapped_N", "Mne_uncapped_Nmm", "Sec_Fn_Nmm", "Set_Fy_Nmm", "alpha_equation", "B1_equation",    # before a cap
    "Fcr_MPa", "Aw_mm2", "C1", "C2", "C3", "C4", "cos_phi", "0.328S", "Ia_cubic_mm4", "Ia_linear_mm4",      # steps inside one function
    "alpha_within_limits", "midline_model", "sharp_midline_model",      # label; other models of the oracle (no t³ terms, sharp corners)
    "xo_solid_mm", "ro_solid_mm", "j_solid_mm", "yo_mm", "y_extreme_from_centroid_mm", "x_plastic_from_web_mm",       # not reported (D1)
}


def _numbers(value: Any) -> Any:
    """Text of the fixture to float; labels, booleans and nulls stay."""
    if isinstance(value, dict):
        return {k: _numbers(v) for k, v in value.items()}
    try:
        return value if isinstance(value, bool) or value is None else float(value)
    except ValueError:
        return value


def _is_tie(case: Values) -> bool:
    """Exact tie or exact limit: a float may fall on either side, so the label is not compared, only the values."""
    expected = case["expected"]
    return "=" in expected.get("governing", "") or expected.get("governing_ratio") == expected.get("limit", "-")


def _outside(case: Values) -> bool:
    """Cases outside the provision that the engine rejects before reaching the equation, or sends to another one."""
    i = case["inputs"]
    if case["oracle"] == "holes":
        return False
    if case["expected"].get("out_of_scope") and case["provision"] == "H1.1":
        assert float(i["Tu_N"]) < 0                  # axial compression: the engine uses H1.2 (tests/test_interaction.py)
        return True
    if case["expected"].get("out_of_scope") and case["provision"] == "2.3.3.2":
        assert float(i["f1_MPa"]) < 0 and i["axis"] == "parallel_to_web"
        with pytest.raises(RuleNotImplementedError):          # web in compression (D8)
            analytical._flexure_y_distortional(SimpleNamespace(is_c=True), compression_at_tips=False)      # type: ignore[arg-type]
        return True
    return False


def _param(case: Values) -> Any:
    marks = []
    if case["id"] in NOT_IMPLEMENTED:
        marks.append(pytest.mark.skip(reason=NOT_IMPLEMENTED[case["id"]]))
    return pytest.param(case, id=case["id"], marks=marks)


def _differences(computed: Values, expected: Values, case: Values, prefix: str = "") -> set[str]:
    """Keys of the values that do not agree."""
    found = set()
    for key in expected.keys() - NOT_COMPARED - computed.get(NOT_IN_CODE, set()):
        value, reference = computed[key], expected[key]
        if isinstance(reference, dict) and isinstance(value, dict):
            found |= _differences(value, reference, case, f"{key}.")
        elif isinstance(reference, bool | str):
            if not _is_tie(case) and value != reference:
                found.add(prefix + key)
        else:
            scale = expected["Ix_mm4"] if key == "Ixy_mm4" else 1.0          # Ixy = 0 of the C is a sum of terms as large as Ix
            if value != pytest.approx(reference, rel=TOLERANCE, abs=TOLERANCE * scale):
                found.add(prefix + key)
    return found


def _evaluate(case: Values) -> set[str]:
    inputs, expected = _numbers(case["inputs"]), _numbers(case["expected"])
    with_holes = case["oracle"] == "holes"             # the same provisions as other oracles, with other inputs
    adapters = HOLE_ADAPTERS if with_holes else PROVISIONS
    if case["provision"] == "2.3.3.2":
        inputs["beta"] = expected.pop("beta")        # D7: the engine always takes 1.0; the equation is checked with the β of the oracle
    try:
        computed = adapters[case["provision"]](inputs)
    except (OutOfMethodScopeError, ValidationError):
        computed = {"out_of_scope": True}
    if (with_holes or case["provision"] in ADAPTERS) and (computed.get("out_of_scope") or expected.get("out_of_scope")):
        return set() if computed.get("out_of_scope") and expected.get("out_of_scope") else {"scope"}
    return _differences(computed, expected, case)


@pytest.mark.parametrize("case", [_param(c) for c in CASES])
def test_code_matches_the_oracle(case):
    if _outside(case):
        return
    declared, reason = DIFFERENCES.get(case["id"], (set(), ""))
    assert _evaluate(case) == declared
    if declared:
        pytest.xfail(reason)


def test_differences_and_pending_cases_exist():
    assert (DIFFERENCES.keys() | NOT_IMPLEMENTED.keys()) <= {c["id"] for c in CASES}


def test_every_oracle_has_its_reference_and_does_not_import_the_package():
    oracles = {p.stem for p in ORACLES.glob("*.py") if not p.name.startswith("_")}
    assert oracles == {p.parent.name for p in FIXTURES.glob("*/reference.json")}
    assert not [p.name for p in ORACLES.glob("*.py") if "cfs_design" in p.read_text(encoding="utf-8")]
