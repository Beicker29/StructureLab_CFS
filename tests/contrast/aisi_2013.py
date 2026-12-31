"""External contrast: worked examples of the AISI Cold-Formed Steel Design Manual, 2013 edition, Volume 1.

The Manual follows AISI S100-12, not S100-24, and is not an oracle: this script computes the repo values and writes
docs/validation-aisi-2013.md next to the Manual values (transcribed with their page) for the user to adjudicate.
Same rules as tests/contrast/yu_2019.py; finite strip values are shown only as a reference (M6-6).

Run: python -m tests.contrast.aisi_2013   (tests/test_design_examples.py checks the file is current)
"""
import sys
from pathlib import Path

from cfs_design.codes.aisi_s100_24 import appendix_2 as a2
from cfs_design.codes.aisi_s100_24 import compression as e2
from cfs_design.codes.aisi_s100_24 import flexure as ff
from cfs_design.codes.aisi_s100_24 import interaction as hh
from cfs_design.codes.aisi_s100_24 import shear as g2
from cfs_design.codes.aisi_s100_24 import stability as c1
from cfs_design.codes.aisi_s100_24 import web_crippling as wc
from cfs_design.domain import effective_width as ew
from cfs_design.models import HolesInput
from tests.contrast import aisi_2013_gross as gross
from tests.contrast import aisi_2013_tables as tables
from tests.contrast import report
from tests.contrast.report import F_FSM, IN, IN2, IN3, IN4, IN6, KIP, KIP_IN, KSI, SAME, Example, Row

OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "validation-aisi-2013.md"
F_EDITION = "distinta: S100-12 vs S100-24"
F_CONST = "igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa)"
F_CORNERS = gross.F_CORNERS


C_9X059 = (9.0, 2.5, 0.773, 0.059, 0.1875)            # 9CS2.5x059 (p. I-84)


def example_i_8() -> Example:
    """9CS2.5x059, Fy = 55 ksi: Se at first yield and Ae at 37.25 ksi (pp. I-84 to I-90)."""
    s = report.section("C_LIPPED", *C_9X059)
    e = report.flexure_effective(s, 55.0)
    rows = report.effective_rows(e, {"S": 29.64, "Ia": 0.00166, "Is": 0.000720, "RI": 0.434, "k": 2.62, "b": 1.618}, F_CONST, ", a 55 ksi")
    rows += report.effective_rows(e, {"ycg": 4.859, "Ixe": 9.18, "Sec": 1.89}, F_CONST, ", convergido")
    rows += report.effective_rows(report.compression_effective(s, 37.25), {
        "Ia": 0.00113, "RI": 0.637, "k": 2.906, "b": 1.897, "ds": 0.336, "b_web": 2.901, "Ae": 0.515}, F_CONST, ", a 37,25 ksi")
    r_i = report.compression_effective(s, 37.25 * a2.E / (29500 * KSI))["elements"]["flange"]["RI"]
    return ("Ejemplo I-8, pp. I-84 a I-90", "C 9CS2.5×059 (9 × 2,5 × 0,773 × 0,059 in, R = 0,1875 in), Fy = 55 ksi. Sección efectiva a "
            "flexión y en compresión uniforme. Ia varía con el cubo de (w/t)/S, así que RI y ds amplifican la diferencia de E y el "
            f"redondeo del Manual: con E = 29 500 ksi el repo da RI = {report.comma(r_i, 4)} a 37,25 ksi.", rows)


def example_i_10() -> Example:
    """8ZS2.25x059, lip at 50 degrees, Fy = 55 ksi: Se at first yield and Ae at 25.9 ksi (pp. I-94 to I-100)."""
    s = report.section("Z_LIPPED", 8.0, 2.25, 0.910, 0.059, 0.1875, 50.0)
    e = report.flexure_effective(s, 55.0)
    rows: list[Row] = [
        ("w del ala", 1.889, s.elements["b"] / IN, "in", SAME), ("d del labio", 0.795, s.elements["d"] / IN, "in", SAME),
        ("Ag", 0.822, s.properties["A"] / IN2, "in²", SAME), ("Ix", 7.76, s.properties["Ix"] / IN4, "in⁴", SAME)]
    rows += report.effective_rows(e, {
        "S": 29.64, "Ia": 0.00156, "Is": 0.00145, "RI": 0.929, "k": 2.78, "lambda": 0.872, "b": 1.619, "ds": 0.635, "psi": 0.939,
        "k_web": 22.46, "b1_web": 1.313, "b2_web": 2.586, "ycg": 4.119, "Ixe": 7.394, "Sec": 7.394 / 4.119}, F_CONST, ", a 55 ksi")
    rows += [("Mnℓo = Se·Fy (Ec. F3.1-1)", 99.0, ff.mnl_ewm(e["Sec_mm3"], 55 * KSI, e["Set_mm3"], 55 * KSI) / KIP_IN, "kip·in", F_CONST)]
    rows += report.effective_rows(report.compression_effective(s, 25.9), {"b_web": 3.371, "Ae": 0.578}, F_CONST, ", a 25,9 ksi")
    return ("Ejemplo I-10, pp. I-94 a I-100", "Z 8ZS2.25×059 (8 × 2,25 × 0,91 × 0,059 in, labio a 50°, R = 0,1875 in), Fy = 55 ksi. "
            "Único contraste de resistencia de la Z con labio. Se se toma de 7,394/4,119 = 1,795 in³; el Manual lo redondea a 1,80, "
            "y su Mn = 99,0 kip·in sale de ese redondeo.", rows)


def example_ii_1() -> Example:
    """Lapped C-purlins 9CS2.5x070 and 9CS2.5x059, Fy = 55 ksi, LRFD: shear, web crippling, H2 and H3 (pp. II-104 to II-107)."""
    fy, r, n = 55 * KSI, 0.1875 * IN, 5.0 * IN
    rows: list[Row] = []
    for name, t_in, v_book, iof, mn_book in (("t = 0,070 in", 0.070, 5.76, 4.24, 11.3), ("t = 0,059 in", 0.059, 3.44, 2.96, 8.66)):
        t = t_in * IN
        s = report.section("C_LIPPED", 9.0, 2.5, tables.LIP_C[t_in], t_in, 0.1875)
        h, e = s.elements["h"], report.flexure_effective(s, 55.0)
        rows += [(f"Vcr del alma sola, {name} (Ecs. G2.3-1 a -3)", v_book, g2.vcr_flat_web(h, t, g2.KV_UNREINFORCED) / KIP, "kip", F_CONST),
                 (f"Pn, IOF, {name} (Ec. G5-1)", iof, wc.pn(wc.TABLE_G5_2_C[(True, "IOF")], t, fy, r, n, h) / KIP, "kip", SAME)]
        rows.append((f"Mn, {name} (Ec. F3.1-1, Fn = Fy)", mn_book, ff.mnl_ewm(e["Sec_mm3"], fy, e["Set_mm3"], fy) / KIP_IN / 12,
                     "kip·ft", F_CONST))
        if t_in == 0.070:
            rows.append((f"Pn, EOF, {name} (Ec. G5-1)", 2.56, wc.pn(wc.TABLE_G5_2_C[(True, "EOF")], t, fy, r, n, h) / KIP, "kip", SAME))
    for place, book, m, mn, v, vn in (("traslapo derecho, vano extremo", 0.824, 7.34, 11.3, 2.18, 5.76),
                                      ("primer apoyo interior", 0.727, 12.0, 11.3 + 8.66, 2.50, 5.76 + 3.44),
                                      ("traslapo, vano interior", 1.0, 6.54, 8.66, 1.78, 3.44),
                                      ("apoyo central", 0.539, 7.16, 2 * 8.66, 1.84, 2 * 3.44)):
        rows.append((f"H2-1, {place}", book, hh.h2_1(m / (0.90 * mn), v / (0.95 * vn)), "-", SAME))
    rows += [("H3-1b, primer apoyo interior", 1.20, hh.h3_1(4.74 / (4.24 + 2.96), 12.0 / (11.3 + 8.66)), "-", SAME),
             ("H3-1b, apoyo central", 0.976, hh.h3_1(3.66 / (2 * 2.96), 7.16 / (2 * 8.66)), "-", SAME),
             ("Límite 1,33φ de H3-1b", 1.20, hh.LIMIT_H3, "-", SAME)]
    return ("Ejemplo II-1, pp. II-104 a II-107", "Correas C 9CS2.5×070 y 9CS2.5×059 traslapadas, Fy = 55 ksi, LRFD, N = 5 in. Las "
            "ecuaciones de interacción se contrastan con los M, V, P y resistencias que da el Manual (φv = 0,95 en 2012). Mn es del "
            "EWM.", rows)


def example_ii_5() -> Example:
    """800S200-54, Fy = 50 ksi: distortional buckling in flexure (pp. II-135 to II-143)."""
    r = report.member(8.0, 2.0, 0.625, 0.0566, 0.0849, flexure={"Cb": 1.0})
    f, t, ho, d = report.flange(r), 0.0566 * IN, 8.0 * IN, r["buckling"]["flexure_x"]["distortional"]
    ld, sx = d["Ld_mm"], r["section"]["properties"]["Sx"]
    k_total = a2.k_phi_fe(f, ld) + a2.k_phi_we_flexure_perpendicular(t, ho, ld)
    fcrd_sheathed = d["stress_MPa"] * (k_total + 0.0957 * KIP) / k_total / KSI
    rows: list[Row] = report.flange_rows(f, {"Af": 0.144, "Ixf": 0.00334, "Iyf": 0.0590, "Ixyf": 0.00750, "xof": 0.743, "yof": -0.0702,
                                             "xhf": -1.20, "Jf": 0.000154})
    rows += [
        ("Sx", 1.64, sx / IN3, "in³", SAME),
        ("Lcrd (Ec. 2.3.3.2-4)", 19.4, d["Lcrd_mm"] / IN, "in", F_CONST),
        ("k̄φfe (Ec. 2.3.3.1-3)", 0.228, a2.k_phi_fe(f, ld) / KIP, "kip", F_CONST),
        ("k̄φwe (Ec. 2.3.3.2-5)", 0.217, a2.k_phi_we_flexure_perpendicular(t, ho, ld) / KIP, "kip", F_EDITION),
        ("k̃φfg (Ec. 2.3.3.2-6)", 0.00745, a2.k_phi_fg_flexure(f, ld) / IN2, "in²", F_EDITION),
        ("k̃φwg (Ec. 2.3.3.2-7)", 0.00213, a2.k_phi_wg_flexure_perpendicular(t, ho, ld, 2.0) / IN2, "in²", F_EDITION),
        ("Fcrd sin cubierta", 46.5, d["stress_MPa"] / KSI, "ksi", F_EDITION),
        ("Fcrd con kφ = 0,0957 kip", 56.4, fcrd_sheathed, "ksi", F_EDITION),
        ("Fcrd sin cubierta, CUFSM (referencia)", 51.5, d["stress_MPa"] / KSI, "ksi", F_FSM),
        ("Mnd con My y Mcrd del Manual (Ec. F4-1)", 66.7, _mnd(r, 82.0, 92.5), "kip·in", F_EDITION),
    ]
    return ("Ejemplo II-5, pp. II-135 a II-143", "C 800S200-54 (8 × 2 × 0,625 × 0,0566 in), Fy = 50 ksi. Distorsional en flexión "
            "sobre x por las ecuaciones, sin y con la rigidez de la cubierta. No se contrasta el método simplificado del Commentary.", rows)


def _mnd(r: dict, m_y: float, m_crd: float) -> float:
    """Eq. F4-1 of 2024 for bending about x with the reference My and Mcrd and the repo Mp/My."""
    p = r["section"]["properties"]
    m_p = m_y * p["Zx"] / p["Sx"]
    return ff.mnd_dsm(m_p, 1.0, 1.0, ff.lambda_distortional(m_y, m_crd), ff.my3(m_p, m_y))


def example_ii_15() -> Example:
    """9CS2.5x059, Fy = 55 ksi: shear by DSM with a finite strip Vcr, and H2 (pp. II-189 to II-191)."""
    r = report.member(9.0, 2.5, 0.773, 0.059, 0.1875, flexure={"Cb": 1.0})
    p, web, fy = r["section"]["properties"], r["buckling"]["shear"]["web"], 55 * KSI
    h, t = r["section"]["elements"]["h"], 0.059 * IN
    v_y, m_y, m_p = g2.vy(h, t, fy) / KIP, p["Sx"] * fy / KIP_IN, p["Zx"] * fy / KIP_IN
    vcr, vcr_flat = web["value"] * 1e3 / KIP, web["flat_web_alone"]["value"] * 1e3 / KIP
    m_crl = r["buckling"]["flexure_x"]["local"]["value"] * 1e6 / KIP_IN

    def mnlo(critical: float) -> float:
        return ff.mnl_dsm(m_p / m_y, m_y, 1.0, 1.0, ff.lambda_local(m_y, critical), ff.my3(m_p, m_y))

    vn_repo, vn_manual = (g2.vn(v_y, g2.lambda_v(v_y, v)) for v in (vcr, 4.06))
    rows: list[Row] = [
        ("Vy (Ec. G2.1-3)", 16.6, v_y, "kip", SAME), ("My", 126.0, m_y, "kip·in", SAME),
        ("Vcr con kv de la Ec. 2.3.4-2 (el que usa el repo, M5-4)", 4.06, vcr, "kip", F_FSM),
        ("Vcr del alma sola, kv = 5,34", 4.06, vcr_flat, "kip", F_FSM),
        ("Vn con el Vcr del repo (Ec. G2.1-1)", 4.06, vn_repo, "kip", F_EDITION),
        ("Vn con el Vcr del Manual (Ec. G2.1-1)", 4.06, vn_manual, "kip", F_EDITION),
        ("Mcrℓ", 85.5, m_crl, "kip·in", F_FSM),
        ("Mnℓo con el Mcrℓ del Manual (Ec. F3.2-1, Mne = My)", 94.0, mnlo(85.5), "kip·in", F_EDITION),
        ("Mnℓo con el Mcrℓ del repo", 94.0, mnlo(m_crl), "kip·in", F_EDITION),
        ("H2-1 con las resistencias del Manual", 1.04, hh.h2_1(78.5 / (0.90 * 94.0), 1.78 / (0.95 * 4.06)), "-", SAME),
    ]
    return ("Ejemplo II-15, pp. II-189 a II-191", "C 9CS2.5×059, Fy = 55 ksi. El Manual obtiene Vcr y Mcrℓ por franjas finitas: "
            f"son referencias, no valores que el repo deba igualar. Su Vcr equivale a "
            f"kv = {report.comma(5.34 * 4.06 / vcr_flat, 2)}; la Ec. 2.3.4-2 da "
            f"kv = {report.comma(web['kv'], 2)}, y con él Vn es un {100 * (vn_repo / vn_manual - 1):.0f} % mayor que con el Vcr del Manual "
            "en la misma Ec. G2.1-1. "
            "El usuario mantuvo la Ec. 2.3.4-2 con este dato (2026-12-30).", rows)


def example_iii_1() -> Example:
    """9CS2.5x059, Fy = 55 ksi, L = 240 in: compression and bending about x, LRFD (pp. III-32 to III-35)."""
    r = report.member(9.0, 2.5, 0.773, 0.059, 0.1875, lengths={"Lx": 240 * IN, "Ly": 240 * IN, "Lz": 240 * IN})
    p = r["section"]["properties"]
    p_ex = c1.pe1(a2.E * p["Ix"], 240 * IN) / KIP
    fe = p_ex / (p["A"] / IN2)
    b1_full, b1_reduced = c1.b1(1.0, 3.80, 52.1), c1.b1(1.0, 3.80, 0.90 * 52.1)
    pn, mn = 0.85 * 19.2, 0.90 * 104
    s, fn = report.section("C_LIPPED", *C_9X059), e2.fn_global(55.0, e2.lambda_c(55.0, fe))
    e = report.flexure_effective(s, 55.0)
    pn_repo, pno_repo = (report.compression_effective(s, f)["Ae_mm2"] * f * KSI / KIP for f in (fn, 55.0))
    rows: list[Row] = [
        ("Ag", 0.881, p["A"] / IN2, "in²", SAME), ("Ix", 10.3, p["Ix"] / IN4, "in⁴", SAME),
        ("Fcre, flexión x (Ec. 2.3.1-1)", 59.12, fe, "ksi", F_CONST),
        ("Fn (Ec. E2-2)", 37.25, fn, "ksi", F_CONST),
        ("Pn = Ae·Fn (Ec. E3.1-1)", 19.2, pn_repo, "kip", F_CONST),
        ("Pno = Ae·Fy (Ec. E3.1-1, Fn = Fy)", 24.3, pno_repo, "kip", F_CONST),
        ("Mn = Se·Fy (Ec. F3.1-1)", 104.0, ff.mnl_ewm(e["Sec_mm3"], 55 * KSI, e["Set_mm3"], 55 * KSI) / KIP_IN, "kip·in", F_CONST),
        ("PEx con la rigidez EIx (Ec. C1.2.1.1-5)", 52.1, p_ex, "kip", F_CONST),
        ("B1 = 1/αx con la rigidez EIx (Ec. C1.2.1.1-3)", 1 / 0.927, b1_full, "-", SAME),
        ("B1 con la rigidez reducida 0,90EIx (M6-1)", 1 / 0.927, b1_reduced, "-", F_EDITION),
        ("H1.2-1 con B1 sin reducir y las resistencias del Manual", 0.869, hh.h1_2_1(3.80 / pn, b1_full * 55.2 / mn, 0.0), "-", SAME),
        ("H1.2-1 con B1 reducido y las resistencias del Manual", 0.869, hh.h1_2_1(3.80 / pn, b1_reduced * 55.2 / mn, 0.0), "-", F_EDITION),
        ("Segunda ecuación de 2012 (Pno, sin amplificar)", 0.774, hh.h1_2_1(3.80 / (0.85 * 24.3), 55.2 / mn, 0.0), "-", SAME),
    ]
    return ("Ejemplo III-1, pp. III-32 a III-35", "C 9CS2.5×059, Fy = 55 ksi, L = 240 in, Pu = 3,80 kip, Mux = 55,2 kip·in. "
            "Pn, Pno y Mn son del EWM. La interacción se contrasta con las resistencias del Manual. En 2012 la amplificación "
            "va dentro de la ecuación (αx); en 2024, en el momento (B1), y con la rigidez reducida de C1.1.1.3.", rows)


def example_iii_2() -> Example:
    """550S162-33 with 1.5 x 4.5 in punchouts at 24 in, Fy = 33 ksi: compression by E3.1 with holes (pp. III-36 to III-40)."""
    payload = {"lengths": {"Lx": 96 * IN, "Ly": 48 * IN, "Lz": 48 * IN},
               "holes": {"shape": "slotted", "dh": 1.5 * IN, "Lh": 4.5 * IN, "s": 24 * IN, "end_distance": 10 * IN}}
    r = report.member(5.5, 1.625, 0.5, 0.0346, 0.0765, **payload)
    s = report.section("C_LIPPED", 5.5, 1.625, 0.5, 0.0346, 0.0765)
    holes = HolesInput(**payload["holes"])
    p, net = r["section"]["properties"], r["section"]["net"]
    fcre = r["buckling"]["compression"]["global"]["stress_MPa"] / KSI
    fn_2012, fn = (e2.fn_global(33.0, e2.lambda_c(33.0, f)) for f in (fcre, fcre * p["A"] / net["A"]))
    e, e_fn = (ew.compression_section(s, f * KSI, holes) for f in (23.85, fn))
    web = e["elements"]["web"]
    rows: list[Row] = [
        ("A", 0.327, p["A"] / IN2, "in²", SAME),
        ("w de la franja de alma", 1.889, web["w_mm"] / IN, "in", SAME),
        ("Fcrℓ de la franja, k = 0,43 (Ec. 1.1-4)", 3.846, web["Fcrl_MPa"] / KSI, "ksi", F_CONST),
        ("λ de la franja (Ec. 1.1-3)", 2.49, web["lambda"], "-", F_CONST),
        ("ρ de la franja (Ec. 1.1-2)", 0.366, web["rho"], "-", F_CONST),
        ("b de la franja (Ec. 1.1-1)", 0.691, web["b_mm"] / IN, "in", F_CONST),
        ("Ae a 23,85 ksi (E3.1, 1.1.1)", 0.192, e["Ae_mm2"] / IN2, "in²", F_CONST),
        ("Pn = Ae·Fn con el Fn del Manual (Ec. E3.1-1)", 4.58, e["Ae_mm2"] * 23.85 * KSI / KIP, "kip", F_CONST),
        ("Fcre, flexotorsión, propiedades promedio y β de 2024", 42.52, fcre, "ksi", F_EDITION),
        ("Fn con ese Fcre", 23.85, fn_2012, "ksi", F_EDITION),
        ("Fn con Fcre·Ag/Anet (E3.1, p. 45)", 23.85, fn, "ksi", F_EDITION),
        ("Pn de 2024 = Ae·Fn (Ec. E3.1-1)", 4.58, e_fn["Ae_mm2"] * fn * KSI / KIP, "kip", F_EDITION),
    ]
    return ("Ejemplo III-2, pp. III-36 a III-40", "C 550S162-33 (5,5 × 1,625 × 0,5 × 0,0346 in, R = 0,0765 in) con perforaciones de "
            "1,5 × 4,5 in cada 24 in, Fy = 33 ksi, Lx = 96 in, Ly = Lt = 48 in. Único ejemplo analítico del Manual con perforaciones. En "
            "2012 el pandeo global usaba la sección bruta; en 2024, las propiedades promedio (2.3.1, p. 2-4), y Fn sale de Fcre·Ag/Anet.",
            rows)


def example_iii_3() -> Example:
    """362S162-54, Fy = 50 ksi, Lx = 120 in, Ly = Lt = 60 in: compression (pp. III-42 to III-48)."""
    r = report.member(3.625, 1.625, 0.500, 0.0566, 0.0849, lengths={"Lx": 120 * IN, "Ly": 60 * IN, "Lz": 60 * IN}, buckling={"Lm": 60 * IN})
    p, comp, f = r["section"]["properties"], r["buckling"]["compression"], report.flange(r)
    d, t, ho, area = comp["distortional"], 0.0566 * IN, 3.625 * IN, p["A"]
    modes = {k: v * 1e3 / area / KSI for k, v in comp["global"]["modes_kN"].items()}
    p_t = a2.torsional_buckling_force(p["ro"], p["J"], p["Cw"], 60 * IN)
    beta_2012 = 1 - (p["xo"] / p["ro"]) ** 2
    p_ex = comp["global"]["modes_kN"]["flexural_x"] * 1e3
    k_total = a2.k_phi_fe(f, d["Ld_mm"]) + a2.k_phi_we_compression(t, ho)
    ae = report.compression_effective(report.section("C_LIPPED", 3.625, 1.625, 0.500, 0.0566, 0.0849), 16.3)["Ae_mm2"]
    rows: list[Row] = [
        ("A", 0.422, area / IN2, "in²", SAME), ("rx", 1.44, p["rx"] / IN, "in", SAME), ("ry", 0.605, p["ry"] / IN, "in", SAME),
        ("J", 0.000451, p["J"] / IN4, "in⁴", SAME), ("xo", -1.28, p["xo"] / IN, "in", SAME), ("ro", 2.02, p["ro"] / IN, "in", SAME),
        ("Cw", 0.457, p["Cw"] / IN6, "in⁶", F_CORNERS),
        ("σex (Ec. 2.3.1-1)", 42.0, modes["flexural_x"], "ksi", F_CONST),
        ("Fcre, flexión y (Ec. 2.3.1-2)", 29.6, modes["flexural_y"], "ksi", F_CONST),
        ("σt (Ec. 2.3.1-3)", 24.4, p_t / area / KSI, "ksi", F_CORNERS),
        ("Fcre, flexotorsión, con el β de 2012", 18.5, a2.flexural_torsional_force(p_ex, p_t, beta_2012) / area / KSI, "ksi", F_CORNERS),
        ("Fcre, flexotorsión, con el β de 2024 (Ec. 2.3.1-4)", 18.5, modes["flexural_torsional"], "ksi", F_EDITION),
        ("Ae a 16,3 ksi (E3.1)", 0.414, ae / IN2, "in²", F_CONST),
        ("Pn = Ae·Fn con el Fn del Manual (Ec. E3.1-1)", 6.75, ae * 16.3 * KSI / KIP, "kip", F_CONST),
        ("Lcrd (Ec. 2.3.3.1-7)", 13.3, d["Lcrd_mm"] / IN, "in", F_CONST),
        ("k̄φfe (Ec. 2.3.3.1-3)", 0.348, a2.k_phi_fe(f, d["Ld_mm"]) / KIP, "kip", F_CONST),
        ("k̄φwe (Ec. 2.3.3.1-4)", 0.270, a2.k_phi_we_compression(t, ho) / KIP, "kip", F_CONST),
        ("k̃φfg (Ec. 2.3.3.1-5)", 0.00823, a2.k_phi_fg_compression(f, d["Ld_mm"]) / IN2, "in²", F_EDITION),
        ("k̃φwg (Ec. 2.3.3.1-6)", 0.00251, a2.k_phi_wg_compression(t, ho, d["Ld_mm"]) / IN2, "in²", F_EDITION),
        ("Fcrd con kφ = 0,0957 kip", 66.5, d["stress_MPa"] * (k_total + 0.0957 * KIP) / k_total / KSI, "ksi", F_EDITION),
        ("Fcrd sin cubierta, CUFSM (referencia)", 55.5, d["stress_MPa"] / KSI, "ksi", F_FSM),
        ("Pnd con Py y Pcrd del Manual (Ec. E4-1)", 17.6, e2.pnd_dsm(21.1, e2.lambda_distortional(21.1, 28.1)), "kip", F_EDITION),
    ]
    return ("Ejemplo III-3, pp. III-42 a III-48", "C 362S162-54 (3,625 × 1,625 × 0,5 × 0,0566 in), Fy = 50 ksi, Lx = 120 in, "
            "Ly = Lt = 60 in. En 2024 β lleva el factor (KtLt/KxLx)² (Ec. 2.3.1-4, p. 2-3), que en 2012 no existía: con Lt/Lx = 0,5 "
            f"sube Fcre. El Manual calcula Cw con esquinas rectas; el repo da {report.comma(_cw_sharp(), 3)} in⁶ con R = 0. En σex, "
            "el Manual redondea rx a 1,44 in.", rows)


def _cw_sharp() -> float:
    return report.member(3.625, 1.625, 0.500, 0.0566, 0.0)["section"]["properties"]["Cw"] / IN6


def tables_c() -> Example:
    return tables.tables_c(F_CONST)


def table_z() -> Example:
    return tables.table_z(F_CONST)


EXAMPLES = (gross.table_i_1, gross.table_i_4, example_i_8, example_i_10, tables_c, table_z, example_ii_1, example_ii_5, example_ii_15,
            example_iii_1, example_iii_2, example_iii_3)


def render(verdicts: dict[tuple[str, str], str] | None = None) -> str:
    lines = [
        "# Validación con ejemplos del Manual AISI 2013",
        "",
        "Contraste externo con los ejemplos resueltos del *AISI Cold-Formed Steel Design Manual*, ed. 2013, vol. 1, que está en",
        "`references/`. **El Manual sigue AISI S100-12, no S100-24**, y no es un oráculo. Este archivo lo genera",
        "`tests/contrast/aisi_2013.py`; no se edita a mano, salvo la columna *Dictamen*, que se copia al regenerar.",
        "",
        "Las reglas son las de [validation-yu-2019.md](validation-yu-2019.md): si la formulación difiere, la diferencia se atribuye en",
        "primera instancia a eso, y el usuario dirime en *Dictamen*. Un valor de franjas finitas es una referencia (M6-6). El Manual",
        "redondea a tres cifras. Tolerancia de *coincide*: 0,5 %.",
    ]
    return "\n".join(lines + report.example_tables(EXAMPLES, verdicts or {}, "Manual")) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(render(report.existing_verdicts(OUTPUT)), encoding="utf-8")
    sys.stdout.write(f"written {OUTPUT}\n")
