"""The code as the oracle of web holes sees it (M9, DC-10): each adapter builds the member of a case and runs the real path, from the
input to the check wherever the case has the data of a member, and returns the values with the keys of the oracle.
"""
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from cfs_design.buckling import analytical, member_buckling
from cfs_design.codes.aisi_s100_24 import compression as e
from cfs_design.codes.aisi_s100_24 import flexure as f
from cfs_design.codes.aisi_s100_24 import shear as g
from cfs_design.domain import DesignContext, holes, web_crippling
from cfs_design.domain.compression import _local_net, compression_check
from cfs_design.domain.flexure import _local_dsm, _net_moments, _yield_values, flexure_check
from cfs_design.domain.shear import _strength_at_hole
from cfs_design.domain.torsion import torsion_check
from cfs_design.errors import CfsDesignError, OutOfMethodScopeError
from cfs_design.models import BearingDemand, HolesInput, MemberInput, Status, WebCripplingInput
from cfs_design.sections import resolve_section

from .oracle_adapters import NOT_IN_CODE, SHAPES, _element, _web

Values = dict[str, Any]
OUT = {"out_of_scope": True}


def _holes(i: Values, **extra: Any) -> HolesInput:
    shape = "rectangular" if i["hole_shape"] == "square" else i["hole_shape"]
    radius = {"corner_radius": i["corner_radius_mm"]} if shape == "rectangular" else {}
    return HolesInput(shape=shape, dh=i["dh_mm"], Lh=i["Lh_mm"], s=i["s_mm"], **radius, **extra)


def _context(i: Values, hole: HolesInput | None = None, **member: Any) -> DesignContext:
    """The context of a check; the steel is the one of the case, without its Fu."""
    data = MemberInput(section={"shape": SHAPES[i["shape"]], "H": i["H_mm"], "B": i["B_mm"], "D": i["D_mm"], "t": i["t_mm"], "R": i["R_mm"],
                                "lip_angle": i["theta_deg"]}, material="oracle", holes=hole or _holes(i, end_distance=i.get("s_end_mm")),
                       lengths={k: i[n] for k, n in (("Lx", "KxLx_mm"), ("Ly", "KyLy_mm"), ("Lz", "KtLt_mm")) if n in i},
                       flexure={"Cb": i.get("Cb"), "twisting_prevented": True}, torsion={"shear_checked": True}, **member)
    section = resolve_section(data.section, data.holes)
    material: Any = SimpleNamespace(Fy=i.get("Fy_MPa"))
    return DesignContext(data, material, section, member_buckling(data, section), Bu=1.0)


_NAMES = {"A": "A_mm2", "Ix": "Ix_mm4", "Iy": "Iy_mm4", "Ixy": "Ixy_mm4", "J": "J_mm4", "Cw": "Cw_mm6", "xo": "xo_mm", "ro": "ro_mm",
          "j_asym": "j_mm", "wn_max": "wn_max_mm2", "Sx": "Sx_mm3", "Zx": "Zx_mm3", "Zy": "Zy_mm3", "Sy_web": "Sy_web_mm3",
          "Sy_tip": "Sy_tips_mm3", "I2": "I2_mm4", "xcent": "x_centroid_from_web_mm"}


def _named(p: dict[str, float], *absent: str) -> Values:
    return {_NAMES[k]: v for k, v in p.items() if k in _NAMES} | {NOT_IN_CODE: {"yo_mm", *absent}}


def _section(i: Values) -> Values:
    ctx = _context(i)
    assert ctx.section.net is not None
    return {"gross": _named(ctx.section.properties, "Sy_mm3"), "net": _named(ctx.section.net, "ro_mm", "Sy_mm3"),
            "average": _named(ctx.buckling["holes"]["average"])}


def _global_compression(i: Values) -> Values:
    ctx = _context(i)
    r = ctx.buckling["compression"]["global"]
    modes = {k: v * 1e3 for k, v in r["modes_kN"].items()}
    return {"average": _named(ctx.buckling["holes"]["average"]), "Pex_N": modes["flexural_x"], "Pey_N": modes["flexural_y"],
            "Pt_N": r["terms"]["Pt_kN"] * 1e3, "beta": r["terms"].get("beta"), "P_flexural_torsional_N": modes.get("flexural_torsional"),
            "P_minor_N": modes.get("flexural_minor_principal"), "governing": r["mode"], "Pcre_N": r["value"] * 1e3,
            "Fcre_MPa": r["stress_MPa"]}


_BENDING = {"x": "flexure_x", "y_web_compressed": "flexure_y_web_compression", "y_lips_compressed": "flexure_y_tips_compression"}


def _global_flexure(i: Values) -> Values:
    ctx = _context(i)
    r = ctx.buckling[_BENDING[i["bending"]]]["global"]
    t = r["terms"]
    return {"average": _named(ctx.buckling["holes"]["average"]), "Pt_N": t["Pt_kN"] * 1e3, "Pey_N": t.get("Pey_kN", 0) * 1e3,
            "Pex_N": t.get("Pex_kN", 0) * 1e3, "Cs": t.get("Cs"), "Mcre_Nmm": r["value"] * 1e6, "Fcre_MPa": r["stress_MPa"]}


def _local(i: Values) -> Values:
    """The code takes k = 4 for the flange (D11 and Commentary, pp. 2-42, 2-43); the oracle, the k of 1.3 at a given stress."""
    ctx = _context(i)
    case = {"compression": "compression", "flexure_x": "flexure_x", "flexure_y_web_compressed": "flexure_y_web_compression"}[i["action"]]
    r, letter = ctx.buckling[case]["local"], "P" if i["action"] == "compression" else "M"
    scale, unit = (1e3, "N") if letter == "P" else (1e6, "Nmm")
    elements = {}
    for name, item in {**r["elements"], **r["net"]["elements"]}.items():
        basis = item["Fcr_MPa"] / item["extrapolation"]
        elements[name] = {"k": item["k"], "w_mm": item["w_mm"], "Fcr_plate_MPa": basis / item.get("net_ratio", 1.0),
                          "Fcr_gross_basis_MPa": basis, "Fcr_extreme_fiber_MPa": item["Fcr_MPa"], NOT_IN_CODE: {"y_mm"}}
    return {"net_over_gross": r["net"]["elements"]["web_strip"]["net_ratio"], "elements": elements,
            "governing_gross": r["governing_element"], "Fcrl_gross_MPa": r["stress_MPa"], f"{letter}crl_gross_{unit}": r["value"] * scale,
            "governing_net": r["net"]["governing_element"], "Fcrl_net_MPa": r["net"]["stress_MPa"],
            f"{letter}crl_net_{unit}": r["net"]["value"] * scale}


def _distortional(i: Values) -> Values:
    """The depth of the hole does not enter in 2.3.3.3: any value serves."""
    hole = HolesInput(shape="rectangular", dh=10, Lh=i["Lh_mm"], s=i["s_mm"], corner_radius=5)
    ctx = _context(i, hole, buckling={"Lm": i["Lm_mm"], "k_phi": i["k_phi_N"]})
    case = {"compression": "compression", "flexure_x": "flexure_x", "flexure_y_lips_compressed": "flexure_y_tips_compression"}[i["action"]]
    r = ctx.buckling[case]["distortional"]
    k = r["terms"]
    return {"Lcrd_mm": r["Lcrd_mm"], "Ld_mm": r["Ld_mm"], "Ldh_mm": r["Ldh_mm"], "tr_mm": r["tr_mm"], "k_phi_fe_N": k["k_phi_fe"],
            "k_phi_we_N": k["k_phi_we"], "k_phi_fg_mm2": k["k_phi_fg"], "k_phi_wg_mm2": k["k_phi_wg"], "Fcrd_MPa": r["stress_MPa"],
            "Pcrd_N": r["value"] * 1e3, "Mcrd_Nmm": r["value"] * 1e6, "Fcrd_without_holes_MPa": r["without_holes_MPa"]}


# --- strengths of the Direct Strength Method --------------------------------------------------------------------------

def _e3_2(i: Values) -> Values:
    p_ynet, gross_or_net = e.pynet(i["Anet_mm2"], i["Fy_MPa"]), min(i["Pcrl_gross_N"], i["Pcrl_net_N"])
    lam = e.lambda_local(i["Pne_N"], gross_or_net)
    try:
        net = _local_net(p_ynet, i["Pne_N"], i["Pcrl_net_N"])
    except OutOfMethodScopeError:
        return OUT
    first = e.pnl_dsm(i["Pne_N"], lam)
    p_nl = min(first, net["Pnl_kN"])
    return {"Pynet_N": p_ynet, "lambda_l_E3_2_1": lam, "Pnl_E3_2_1_N": first, "lambda_l_net": net["lambda_l"],
            "Pnl_E3_2_3_N": net["Pnl_kN"], "governing": "E3.2-1" if first <= net["Pnl_kN"] else "E3.2-3",
            "Pnl_N": p_nl, "phi_c": e.PHI_C, "phi_Pnl_N": e.PHI_C * p_nl}


def _e4(i: Values) -> Values:
    p_y, p_ynet = e.py(i["Ag_mm2"], i["Fy_MPa"]), e.pynet(i["Anet_mm2"], i["Fy_MPa"])
    lam = e.lambda_distortional(p_y, i["Pcrd_N"])
    if lam > e.LAMBDA_DSM_MAX:
        return OUT
    p_nd = e.pnd_dsm_net(p_ynet, p_y, lam)
    return {"Py_N": p_y, "Pynet_N": p_ynet, "lambda_d": lam, "Pnd_N": p_nd, "phi_c": e.PHI_C, "phi_Pnd_N": e.PHI_C * p_nd}


def _moments(i: Values) -> tuple[Any, Values, Values]:
    """A context with the moduli and the critical moments of the case, and the values that F3.2 and F4 share, in N·mm."""
    ctx: Any = SimpleNamespace(
        material=SimpleNamespace(Fy=i["Fy_MPa"]), section=SimpleNamespace(net={"Sx": i["Sfnet_mm3"], "Zx": i["Zfnet_mm3"]}),
        buckling={"flexure_x": {"local": {"value": i.get("Mcrl_gross_Nmm", 0) / 1e6, "net": {"value": i.get("Mcrl_net_Nmm", 0) / 1e6}}}})
    m_y, m_p = f.my(i["Sf_mm3"], i["Fy_MPa"]) / 1e6, f.mp(i["Zf_mm3"], i["Fy_MPa"]) / 1e6
    y = _yield_values("flexure_x", {"Sf": i["Sf_mm3"], "Zf": i["Zf_mm3"], "yc": i["yc_mm"], "d": i["d_mm"]}, i["Fy_MPa"], m_y, m_p)
    y |= _net_moments(ctx, "flexure_x") or {}
    shared = {k.replace("_kNm", "_Nmm"): v * 1e6 for k, v in y.items() if k.endswith("_kNm")}
    return ctx, y, {**shared, "ks": y["ks"], "beta_s": y["beta_s"], "phi_b": f.PHI_B}


def _f3_2(i: Values) -> Values:
    ctx, y, out = _moments(i)
    m_ne_bar = f.mne_bar(i["Mne_Nmm"] / 1e6, y["My_kNm"])
    try:
        result: Values = {}
        _local_dsm(ctx, "flexure_x", m_ne_bar, y, i["alpha_s"], result)
        r = result["F3"]
    except OutOfMethodScopeError:
        return OUT
    first, net, m_nl = r["Mnl_gross_kNm"], r["net"]["Mnl_kNm"], r["Mnl_kNm"] * 1e6
    return out | {"Mne_bar_Nmm": m_ne_bar * 1e6, "lambda_l_F3_2_1": r["lambda_l"], "Mnl_F3_2_1_Nmm": first * 1e6,
                  "lambda_l_net": r["net"]["lambda_l"], "Mnl_F3_2_6_Nmm": net * 1e6, "governing": "F3.2-1" if first <= net else "F3.2-6",
                  "Mnl_Nmm": m_nl, "phi_Mnl_Nmm": f.PHI_B * m_nl}


def _f4(i: Values) -> Values:
    _, y, out = _moments(i)
    lam = f.lambda_distortional(y["My_kNm"], i["Mcrd_Nmm"] / 1e6)
    if lam > f.LAMBDA_DSM_MAX:
        return OUT
    m_nd = f.mnd_dsm_net(y["Mpnet_kNm"], y["Mp_kNm"], i["alpha_s"], y["beta_s"], lam, y["My3net_kNm"]) * 1e6
    return out | {"lambda_d": lam, "Mnd_Nmm": m_nd, "phi_Mnd_Nmm": f.PHI_B * m_nd}


# --- shear, web crippling and torsion ---------------------------------------------------------------------------------

def _g3(i: Values) -> Values:
    """The oracle evaluates kv at the `a` of the case; the envelope of a row of holes (M9-9) is in tests/test_holes.py. That is why the
    critical load is that of a single hole; the limits are those of the row."""
    h, t = i["h_mm"], i["t_mm"]
    row = _holes(i, end_distance=(i["a_mm"] - i["Lh_mm"]) / 2)
    m: Any = SimpleNamespace(holes=row.model_copy(update={"s": None, "single": True}), is_c=True, B=i["bf_mm"], t=t)
    ctx: Any = SimpleNamespace(member=SimpleNamespace(holes=row), section=SimpleNamespace(elements={"h": h}, dimensions={"t": t}),
                               buckling={"shear": {"web_at_hole": analytical._shear_at_hole(m, h)}})
    v_y = g.vy(h, t, i["Fy_MPa"])
    r = _strength_at_hole(ctx, v_y / 1e3)
    v_n = r["Vn_kN"] * 1e3
    return {"dh_over_h": r["limits"]["dh_h"]["value"], "dh_eq_mm": r["dh_mm"], "Lh_eq_mm": r["Lh_mm"],
            "Vyh_equation": "G3-1" if r["dh_mm"] / h <= 0.1 else "G3-2", "Vy_N": v_y, "Vyh_N": r["Vyh_kN"] * 1e3, "kv": r["kv"],
            "Vcr_N": r["Vcr_kN"] * 1e3, "alpha_vh": r["alpha_vh"], "Vcrh_N": r["Vcrh_kN"] * 1e3, "lambda_v": r["lambda_v"], "Vn_N": v_n,
            "phi_v": g.PHI_V, "phi_Vn_N": g.PHI_V * v_n, NOT_IN_CODE: {"Ah_mm2", "a0", "a1", "a2"}}


def _g6(i: Values) -> Values:
    """The bearing is placed so that G5 accepts its case."""
    h, t = i["h_mm"], i["t_mm"]
    point = WebCripplingInput(x=0, N=i["N_mm"], load_case=i["load_case"], fastened=i["support"] == "fastened",
                              end_distance=0 if i["load_case"].startswith("E") else 3 * h, hole_distance=i["x_mm"])
    section = SimpleNamespace(shape="C_LIPPED", dimensions={"t": t, "R": i["R_mm"], "H": i["d_mm"]},
                              elements={"h": h, "h_t": h / t, "R_t": i["R_mm"] / t})
    ctx: Any = SimpleNamespace(member=SimpleNamespace(web_crippling=[point], holes=_holes(i, end_distance=i["end_to_hole_edge_mm"])),
                               material=SimpleNamespace(Fy=i["Fy_MPa"]), section=section,
                               bearing=BearingDemand(point=point, Pw=1.0, source="oracle"))
    try:
        check = web_crippling.web_crippling_check(ctx, 1.0)
    except CfsDesignError:
        return OUT
    r = check.result
    assert check.capacity is not None
    return {"equation": r["hole"]["equation"].removeprefix("Eq. "), "Pn_without_hole_N": r["Pn_kN"] * 1e3, "Rc": r["hole"]["Rc"],
            "Pn_N": r["hole"]["Pn_kN"] * 1e3, "phi_w": r["phi_w"], "phi_Pn_N": check.capacity * 1e3, NOT_IN_CODE: {"Rc_uncapped"}}


def _g8_1(i: Values) -> Values:
    check = torsion_check(_context(i), 1.0)
    r = check.result
    assert check.capacity is not None
    return {"Cw_net_mm6": r["Cw_mm6"], "wn_max_net_mm2": r["wn_max_mm2"], "By_Nmm2": r["By_kNm2"] * 1e9, "Bn_Nmm2": r["Bn_kNm2"] * 1e9,
            "phi_b": r["phi_b"], "phi_Bn_Nmm2": check.capacity * 1e9}


# --- Effective Width Method -------------------------------------------------------------------------------------------

def _parts(elements: dict[str, Values]) -> Values:
    """Steps that the code does not report: the two terms of Ia, and the k of a flange that needs no stiffener."""
    return {"flange": {**_element(elements["flange"]), "ds_mm": elements["lip"]["ds_mm"]}, "lip": elements["lip"]}


def _e3_1(i: Values) -> Values:
    ctx = _context(i)
    try:
        holes.check_1_1_1(ctx, ctx.member.holes)               # type: ignore[arg-type]
    except OutOfMethodScopeError:
        return OUT
    r = compression_check(ctx, 1.0, "EWM").result
    at, effective, web = r["E3"]["hole"], r["E3"]["effective"], r["E3"]["effective"]["elements"]["web"]
    strip = web["hole"] == "noncircular"
    total = (2 if strip else 1) * web["b_mm"]
    p_nl = r["E3"]["Pnl_kN"] * 1e3
    return {"Ag_mm2": r["Ag_mm2"], "Anet_mm2": r["Anet_mm2"], "Pcre_N": ctx.buckling["compression"]["global"]["value"] * 1e3,
            "Fcre_MPa": r["E2"]["Fcre_MPa"], "Fcre_Ag_over_Anet_MPa": at["Fcre_MPa"], "lambda_c": at["lambda_c"], "Fn_MPa": at["Fn_MPa"],
            "web": {"c_mm": web["w_mm"], "k": web["k"], "Fcrl_MPa": web["Fcrl_MPa"], "lambda": web["lambda"], "rho": web["rho"],
                    "b_mm": web["b_mm"], "b_total_mm": total, NOT_IN_CODE: {"equation", "b_uncapped_mm"}},
            **_parts(effective["elements"]), "Ae_mm2": effective["Ae_mm2"], "Pnl_N": p_nl, "phi_c": e.PHI_C, "phi_Pnl_N": e.PHI_C * p_nl,
            NOT_IN_CODE: {"Fn_equation"}}


def _f3_1(i: Values) -> Values:
    ctx = _context(i)
    check = flexure_check(ctx, "flexure_x", 1.0, "EWM")
    r = check.result
    if "F3" not in r:
        assert check.status in (Status.INCOMPLETE, Status.OUT_OF_METHOD_SCOPE)
        return OUT
    at, effective, m_nl = r["F3"]["hole"], r["F3"]["effective"], r["F3"]["Mnl_kNm"] * 1e6
    web = effective["elements"]["web"]
    strip = web.get("hole") == "strip"
    return {"dh_over_h": at["limits"]["dh_h"]["value"], "web_rule": "1.2.2(a)" if strip else "1.1.2(a)", "Sfc_mm3": r["Sf_mm3"],
            "Sfcnet_mm3": at["Sfcnet_mm3"], "Mcre_Nmm": r["F2"]["Mcre_kNm"] * 1e6, "Fcre_MPa": r["F2"]["Fcre_MPa"],
            "Fcre_Sfc_over_Sfcnet_MPa": at["Fcre_MPa"], "Fn_MPa": at["Fn_MPa"], "web": _element(web) if strip else _web(web),
            **_parts(effective["elements"]), "Ae_flexure_mm2": effective["Ae_mm2"], "yc_mm": effective["ycg_mm"],
            "Ie_mm4": effective["Ixe_mm4"], "Sec_mm3": effective["Sec_mm3"], "Set_mm3": effective["Set_mm3"], "Mnl_Nmm": m_nl,
            "phi_b": f.PHI_B, "phi_Mnl_Nmm": f.PHI_B * m_nl, NOT_IN_CODE: {"Fn_equation", "hole_deducted"}}


HOLE_ADAPTERS: dict[str, Callable[[Values], Values]] = {
    "2.3.1 (section)": _section, "2.3.1.1": _global_compression, "2.3.1.2": _global_flexure, "2.3.2.1": _local, "2.3.2.2": _local,
    "2.3.3.3": _distortional, "E3.2": _e3_2, "E4": _e4, "F3.2": _f3_2, "F4": _f4, "G3": _g3, "G6": _g6, "G8.1": _g8_1, "E3.1": _e3_1,
    "F3.1": _f3_1,
}
