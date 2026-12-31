"""The code as the oracles of group 3 and M1 see it (DC-10): G2, G5, G8.1, C1.2.1.1, H1.2, H2, H3, H4, Appendix 1,
E3.1, F2.1, F3.1 and sections.

Each adapter takes the inputs of a case and returns what the code computes, with the keys of the oracle. They go through domain/ where
it has the limits and the selection, and through codes/ elsewhere. `NOT_IN_CODE`: values of a case that the code does not compute.
"""
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from cfs_design.codes.aisi_s100_24 import appendix_1 as a1
from cfs_design.codes.aisi_s100_24 import appendix_2 as a2
from cfs_design.codes.aisi_s100_24 import compression as e
from cfs_design.codes.aisi_s100_24 import flexure as f
from cfs_design.codes.aisi_s100_24 import interaction as h
from cfs_design.codes.aisi_s100_24 import shear as g
from cfs_design.codes.aisi_s100_24 import stability as c1
from cfs_design.domain import applicability, effective_width, web_crippling
from cfs_design.domain.interaction import h4_check
from cfs_design.domain.torsion import torsion_check
from cfs_design.errors import ValidationError
from cfs_design.models import BearingDemand, CaseDemand, SectionInput, WebCripplingInput
from cfs_design.sections import resolve_section

Values = dict[str, Any]
NOT_IN_CODE = "not in code"
SHAPES: dict[str, Any] = {"C": "C_LIPPED", "Z": "Z_LIPPED"}


# --- shear and web crippling -----------------------------------------------------------------------------------------

def _g2_1(i: Values) -> Values:
    h_t = i["h_mm"] / i["t_mm"]
    applicability.check_dsm({"shear_y"}, {"h_t": h_t, "b_t": 0, "d_t": 0, "R_t": 0, "do_bo": 0}, i["Fy_MPa"])
    v_y = g.vy(i["h_mm"], i["t_mm"], i["Fy_MPa"])
    lam = g.lambda_v(v_y, i["Vcr_N"])
    v_n = g.vn(v_y, lam)
    return {"h_over_t": h_t, "Vy_N": v_y, "lambda_v": lam, "Vn_N": v_n, "phi_v": g.PHI_V, "phi_Vn_N": g.PHI_V * v_n}


def _g2_3(i: Values) -> Values:
    return {"kv": g.KV_UNREINFORCED, "Vcr_N": g.vcr_flat_web(i["h_mm"], i["t_mm"], g.KV_UNREINFORCED)}


def _g2(i: Values) -> Values:
    v_cr = _g2_3(i)
    return {**v_cr, **_g2_1({**i, **v_cr})}


def _load_case(i: Values) -> Values:
    """The user declares the load case; the engine only checks end against interior."""
    accepted = []
    for load_case in ("EOF", "IOF", "ETF", "ITF"):
        point = WebCripplingInput(x=0, N=50, load_case=load_case, fastened=True, end_distance=i["edge_to_end_mm"])
        try:
            web_crippling._check_end_or_interior(point, i["h_mm"])
        except ValidationError:
            continue
        accepted.append(load_case)
    return {"position": {("EOF", "ETF"): "end", ("IOF", "ITF"): "interior"}[tuple(accepted)], NOT_IN_CODE: {"loading", "load_case"}}


def _g5(i: Values) -> Values:
    point = WebCripplingInput(x=0, N=i["N_mm"], load_case=i["load_case"], fastened=i["support"] == "fastened",
                              end_distance=i["edge_to_end_mm"])
    t = i["t_mm"]
    section = SimpleNamespace(shape=SHAPES[i["shape"]], dimensions={"t": t, "R": i["R_mm"], "H": i["d_mm"]},
                              elements={"h": i["h_mm"], "h_t": i["h_mm"] / t, "R_t": i["R_mm"] / t})
    ctx: Any = SimpleNamespace(member=SimpleNamespace(web_crippling=[point], holes=None),
                               material=SimpleNamespace(Fy=i["Fy_MPa"]), section=section,
                               bearing=BearingDemand(point=point, Pw=1.0, source="oracle"))
    check = web_crippling.web_crippling_check(ctx, 1.0)
    assert check.capacity is not None
    r = check.result
    out = {**{k: r["coefficients"][k] for k in ("C", "CR", "CN", "Ch")}, "Pn_N": r["Pn_kN"] * 1e3, "phi_w": r["phi_w"]}
    if i["overhang_Lo_mm"] is None:
        return {**out, "phi_Pn_N": check.capacity * 1e3}
    overhang = r["overhang"]
    out |= {"Lo_over_h": overhang["Lo_h"], "alpha": overhang["alpha"], "Pnc_N": overhang["Pnc_kN"] * 1e3,
            "phi_Pnc_N": check.capacity * 1e3}
    if "Pn_IOF_kN" not in overhang:                              # α = 1: the engine does not need the interior strength
        return {**out, NOT_IN_CODE: {"Pn_IOF_N", "interior_cap_active"}}
    return {**out, "Pn_IOF_N": overhang["Pn_IOF_kN"] * 1e3, "interior_cap_active": overhang["capped_by_IOF"]}


# --- stability and interaction ---------------------------------------------------------------------------------------

def _c1_2_1_1(i: Values) -> Values:
    """Without sway and with the stiffness of direct analysis (M6-1)."""
    p, p_y = i["Pnt_N"], i["Fy_MPa"] * i["Ag_mm2"]
    tau = c1.tau_b(p, p_y)
    k_f = c1.flexural_stiffness(a2.E, i["I_mm4"], tau)
    p_e1 = c1.pe1(k_f, i["K1L_mm"])
    out = {"P_N": p, "P_over_Py": p / p_y, "B2": 1.0, "tau_b": tau, "kf_Nmm2": k_f, "Pe1_N": p_e1, "Cm": c1.CM_CONSERVATIVE}
    if p >= p_e1:                                                # the engine reports the member as unstable (domain/stability.py)
        return {**out, "out_of_scope": True}
    b1 = c1.b1(c1.CM_CONSERVATIVE, p, p_e1)
    return {**out, "B1": b1, "M_Nmm": b1 * i["Mnt_Nmm"]}


def _h1_2(i: Values) -> Values:
    if i["Pu_N"] < 0:
        return {"out_of_scope": True}                            # axial tension: the engine uses H1.1 (tests/test_interaction.py)
    ratio = h.h1_2_1(i["Pu_N"] / i["Pa_N"], i["Mux_Nmm"] / i["Max_Nmm"], i["Muy_Nmm"] / i["May_Nmm"])
    return {"ratio_H1.2-1": ratio, "limit": h.LIMIT_H1, "satisfied": ratio <= h.LIMIT_H1}


def _h2(i: Values) -> Values:
    """M ≤ Ma and V ≤ Va are the flexure and shear checks of the same case."""
    m, v = i["Mu_Nmm"] / i["Ma_Nmm"], i["Vu_N"] / i["Va_N"]
    ratio = h.h2_1(i["Mu_Nmm"] / i["Malo_Nmm"], v)
    return {"M_over_Ma": m, "V_over_Va": v, "ratio_H2-1": ratio, "limit": h.LIMIT_H2,
            "satisfied": ratio <= h.LIMIT_H2 and m <= 1 and v <= 1}


def _h3(i: Values) -> Values:
    """P ≤ Pa is the web crippling check of the same case."""
    left = h.h3_1(i["Pu_N"] / i["Pn_N"], i["Mu_Nmm"] / i["Mnlo_Nmm"])
    p, m = i["Pu_N"] / (i["phi_w"] * i["Pn_N"]), i["Mu_Nmm"] / (f.PHI_B * i["Mnlo_Nmm"])
    return {"phi_b": f.PHI_B, "phi": h.PHI_H3, "left_side": left, "right_side": h.LIMIT_H3, "P_over_Pa": p, "M_over_Malo": m,
            "ratio_H3-1b": left / h.LIMIT_H3, "limit": 1.0, "satisfied": left <= h.LIMIT_H3 and p <= 1 and m <= 1}


# --- Appendix 1 ------------------------------------------------------------------------------------------------------

_RENAMED = {"w_t": "w_over_t", "D_w": "D_over_w", "compressed_mm": "compressed_flat_mm"}


def _element(values: Values) -> Values:
    return {_RENAMED.get(k, k): v for k, v in values.items()}


def _rho(i: Values) -> Values:
    lam = a1.slenderness(i["f_MPa"], i["Fcrl_MPa"])
    return {"lambda": lam, "rho": a1.reduction(lam)}


def _uniform(k: float) -> Callable[[Values], Values]:
    return lambda i: effective_width._plate(k, "", i["f_MPa"], i["w_mm"], i["t_mm"])


def _web(values: Values) -> Values:
    out = _element(values)
    return {**out, "be_mm": out.pop("b_mm")}


def _1_1_2(i: Values) -> Values:
    f1, f2, w, t = i["f1_MPa"], i["f2_MPa"], i["w_mm"], i["t_mm"]
    psi = abs(f2 / f1)
    if f2 > 0:       # only k: bending about x always puts part of the web in tension, so Eqs. 1.1.2-9 and -10 are not needed
        plate = effective_width._plate(a1.k_stiffened_both_compression(psi), "", f1, w, t)
        return {**_web(plate), "psi": psi, NOT_IN_CODE: {"b1_mm", "b2_mm", "compressed_flat_mm", "fully_effective", "ineffective_mm"}}
    section: Any = SimpleNamespace(dimensions={"H": i["ho_mm"], "B": i["bo_mm"], "t": t}, elements={"h": w})
    return _web(effective_width._web(section, f1, f2, w / (1 + psi)))


def _1_2_2(i: Values) -> Values:
    f1, f2, w, t = i["f1_MPa"], i["f2_MPa"], i["w_mm"], i["t_mm"]
    if i["f1_at"] == "unsupported":
        psi = f2 / f1
        return {**effective_width._plate(a1.k_unstiffened_increasing_to_free_edge(psi), "", i["f_MPa"], w, t), "psi": psi}
    section: Any = SimpleNamespace(dimensions={"t": t}, elements={"d": w})
    return effective_width._lip(section, f1, f2, 1.0)


def _1_3(i: Values) -> Values:
    w, t = i["w_mm"], i["t_mm"]
    section: Any = SimpleNamespace(dimensions={"t": t, "D": i["D_mm"], "lip_angle": i["theta_deg"]},
                                   elements={"b": w, "b_t": w / t, "d": i["d_mm"]})
    flange = _element(effective_width._flange(section, i["f_MPa"]))
    return {**flange, "ds_mm": a1.lip_reduced_width(i["ds_prime_mm"], flange["RI"])}


def _resolve(i: Values) -> Any:
    return resolve_section(SectionInput(shape=SHAPES[i["shape"]], H=i["H_mm"], B=i["B_mm"], D=i["D_mm"], t=i["t_mm"], R=i["R_mm"],
                                        lip_angle=i["theta_deg"]))


def _parts(section: Any, elements: dict[str, Values]) -> Values:
    widths = section.elements
    return {"flat_widths": {"h_mm": widths["h"], "w_mm": widths["b"], "d_mm": widths["d"]}, "Ag_mm2": section.properties["A"],
            "lip": elements["lip"], "flange": {**_element(elements["flange"]), "ds_mm": elements["lip"]["ds_mm"]}}


def _e3_1_section(i: Values) -> Values:
    section, fn = _resolve(i), i["Fn_MPa"]
    r = effective_width.compression_section(section, fn)
    strength = _e3_1({"Ag_mm2": section.properties["A"], "Ae_mm2": r["Ae_mm2"], "Fn_MPa": fn})
    return {**_parts(section, r["elements"]), "web": r["elements"]["web"], "Ae_mm2": r["Ae_mm2"], **strength}


def _f3_1_section(i: Values) -> Values:
    section, fn = _resolve(i), i["Fn_MPa"]
    r = effective_width.flexure_x_section(section, fn)
    strength = _f3_1({"Sec_mm3": r["Sec_mm3"], "Set_mm3": r["Set_mm3"], "Fn_MPa": fn, "Fy_MPa": i["Fy_MPa"]})
    return {**_parts(section, r["elements"]), "web": _web(r["elements"]["web"]), "Ix_gross_mm4": section.properties["Ix"],
            "Sf_gross_mm3": section.properties["Sx"], "Ae_flexure_mm2": r["Ae_mm2"], "yc_mm": r["ycg_mm"], "Ie_mm4": r["Ixe_mm4"],
            "Sec_mm3": r["Sec_mm3"], "Set_mm3": r["Set_mm3"], **strength}


_PROPERTIES = {
    "A_mm2": "A", "x_centroid_from_web_mm": "xcent", "x_extreme_from_centroid_mm": "xcent",
    "Ix_mm4": "Ix", "Iy_mm4": "Iy", "Ixy_mm4": "Ixy", "I1_mm4": "I1", "I2_mm4": "I2", "angle_deg": "theta_p_deg",
    "Sx_mm3": "Sx", "Sy_mm3": "Sy", "Sy_web_mm3": "Sy_web", "Sy_tips_mm3": "Sy_tip", "Zx_mm3": "Zx", "Zy_mm3": "Zy",
    "rx_mm": "rx", "ry_mm": "ry", "ro_mm": "ro", "xo_mm": "xo", "J_mm4": "J", "Cw_mm6": "Cw", "wn_max_mm2": "wn_max", "j_mm": "j_asym",
}
_WIDTHS = {"h_flat_mm": "h", "b_flat_mm": "b", "d_flat_mm": "d", "h_over_t": "h_t", "b_over_t": "b_t", "d_over_t": "d_t", "R_over_t": "R_t",
           "do_over_bo": "do_bo", "h_sharp_mm": "h_mid", "b_sharp_mm": "b_mid", "d_sharp_mm": "d_mid"}


def _section(i: Values) -> Values:
    """Section properties from the geometry (M1), not from the catalog."""
    section = _resolve(i)
    return {**{k: section.properties[v] for k, v in _PROPERTIES.items() if v in section.properties},
            **{k: section.elements[v] for k, v in _WIDTHS.items()}}


# --- torsion ---------------------------------------------------------------------------------------------------------

def _g8_1(i: Values) -> Values:
    within = {"h_t": 0, "b_t": 0, "d_t": 0, "R_t": 0, "do_bo": 0}
    ctx: Any = SimpleNamespace(Bu=1.0, member=SimpleNamespace(torsion=SimpleNamespace(shear_checked=True)),
                               material=SimpleNamespace(Fy=i["Fy_MPa"]),
                               section=SimpleNamespace(shape="C_LIPPED", elements=within, net=None,
                                                       properties={"Cw": i["Cw_mm6"], "wn_max": i["wn_max_mm2"]}))
    check = torsion_check(ctx, 1.0)
    assert check.capacity is not None
    r = check.result
    return {"By_Nmm2": r["By_kNm2"] * 1e9, "Bn_Nmm2": r["Bn_kNm2"] * 1e9, "phi_b": r["phi_b"], "phi_Bn_Nmm2": check.capacity * 1e9}


def _h4(i: Values) -> Values:
    ratios = {"flexure_x": i["Mux_Nmm"] / i["Max_Nmm"], "flexure_y": i["Muy_Nmm"] / i["May_Nmm"], "torsion": i["Bu_Nmm2"] / i["Ba_Nmm2"]}
    checks: Any = {k: SimpleNamespace(ratio=v) for k, v in ratios.items()}
    check = h4_check(None, CaseDemand(name="c", Mux=i["Mux_Nmm"], Muy=i["Muy_Nmm"], Bu=i["Bu_Nmm2"]), checks, "DSM")   # type: ignore[arg-type]
    return {"interaction": check.demand, "limit": check.capacity, "passes": check.status.value == "PASS"}


# --- strengths of the Effective Width Method --------------------------------------------------------------------------

def _e3_1(i: Values) -> Values:
    p_ne = e.pne(i["Ag_mm2"], i["Fn_MPa"])
    p_nl = e.pnl_ewm(i["Ae_mm2"], i["Fn_MPa"], p_ne)
    return {"Pne_N": p_ne, "Pnl_N": p_nl, "phi_c": e.PHI_C, "phi_Pnl_N": e.PHI_C * p_nl}


def _f2_1(i: Values) -> Values:
    fn, m_y = f.fn_ewm(i["Fy_MPa"], i["Fcre_MPa"]), f.my(i["Sf_mm3"], i["Fy_MPa"])
    m_ne = f.mne_ewm(i["Sfc_mm3"], fn, m_y)
    return {"Fn_MPa": fn, "My_Nmm": m_y, "Mne_Nmm": m_ne, "phi_b": f.PHI_B, "phi_Mne_Nmm": f.PHI_B * m_ne}


def _f3_1(i: Values) -> Values:
    m_nl = f.mnl_ewm(i["Sec_mm3"], i["Fn_MPa"], i["Set_mm3"], i["Fy_MPa"])
    return {"Mnl_Nmm": m_nl, "phi_b": f.PHI_B, "phi_Mnl_Nmm": f.PHI_B * m_nl}


ADAPTERS: dict[str, Callable[[Values], Values]] = {
    "G2.1": _g2_1, "G2.3": _g2_3, "G2": _g2, "G5 (load case)": _load_case, "G5": _g5, "C1.2.1.1": _c1_2_1_1, "H1.2": _h1_2, "H2": _h2,
    "H3": _h3, "H4": _h4, "G8.1": _g8_1,
    "Appendix 1 (rho)": _rho, "1.1": _uniform(a1.K_STIFFENED), "1.2.1": _uniform(a1.K_UNSTIFFENED), "1.1.2": _1_1_2,
    "1.2.2": _1_2_2, "1.3": _1_3, "E3.1 (section)": _e3_1_section, "F3.1 (section)": _f3_1_section, "E3.1": _e3_1,
    "F2.1 (Mne)": _f2_1, "F3.1": _f3_1, "B5 (section)": _section,
}
