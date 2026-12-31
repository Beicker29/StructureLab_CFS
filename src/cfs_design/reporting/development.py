"""Development of one check: each equation of S100-24 with its numbers, its result and its page (M6-5).

A step shows an equation, the same equation with the values of the result, and the value the engine obtained. Nothing is
recalculated: `value` always comes from the result, and tests/test_reporting.py evaluates every substitution and compares it
with that value. An equation too long for a line shows only its value and where it is.
Forces in kN, moments in kN·m, bimoments in kN·m², stresses in MPa, lengths in mm.
"""
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, NamedTuple, cast

from ..codes.aisi_s100_24 import appendix_1 as a1
from ..codes.aisi_s100_24 import compression as chapter_e
from ..codes.aisi_s100_24 import flexure as chapter_f
from ..codes.aisi_s100_24 import web_crippling as wc
from ..domain.applicability import DSM_LIMITS, ewm_limits
from ..models import HolesInput
from .glossary import (
    BENDING,
    CAPPED_FCRD,
    CHECKS,
    ELEMENTS,
    HALF_WAVELENGTHS,
    LIMITS,
    LOAD_CASES,
    MODES,
    NO_DISTORTIONAL,
    STATES,
    Z_BIMOMENT,
    num,
)

Block = dict[str, Any]
HEADERS = ["Paso", "Ecuación", "Sustitución", "Valor", "Unidad", "S100-24"]


class Step(NamedTuple):
    name: str
    formula: str
    substitution: str
    value: float
    unit: str
    reference: str


@dataclass(frozen=True)
class View:
    """What a development reads: the check, the other checks of its case and method, and the member data of the result."""

    check: Mapping[str, Any]
    others: Mapping[str, Mapping[str, Any]]
    section: Mapping[str, Any]
    buckling: Mapping[str, Any]
    holes: HolesInput | None

    @property
    def r(self) -> Mapping[str, Any]:
        return self.check["result"]

    @property
    def p(self) -> Mapping[str, float]:
        return self.section["properties"]

    @property
    def g_p(self) -> Mapping[str, float]:
        """Properties for global buckling: with web holes, the averages of 2.3.1 (p. 2-4)."""
        return self.p if self.holes is None else cast(Mapping[str, float], self.buckling["holes"]["average"])

    def g_name(self, symbol: str) -> str:
        """Symbol of a property of `g_p`."""
        return symbol if self.holes is None else f"{symbol},{'neta' if symbol == 'Cw' else 'prom'}"

    @property
    def d(self) -> Mapping[str, float]:
        return self.section["dimensions"]

    @property
    def e(self) -> str:
        return num(self.buckling["constants"]["E_MPa"])

    @property
    def g(self) -> str:
        return num(self.buckling["constants"]["G_MPa"])

    @property
    def mu(self) -> str:
        return num(self.buckling["constants"]["mu"])


def table(steps: list[Step]) -> Block:
    return {"kind": "table", "headers": HEADERS, "steps": steps,
            "rows": [[s.name, s.formula, s.substitution or "–", num(s.value), s.unit, s.reference] for s in steps]}


def _title(text: str) -> Block:
    return {"kind": "h3", "text": text}


def note(text: str) -> Block:
    return {"kind": "note", "text": text}


def _capacity(v: View, symbol: str, phi: float, nominal: float, reference: str, governing: str | None = None) -> list[Block]:
    """Last step of every strength: φ times the nominal strength, and the demand over it."""
    name, unit, demand = CHECKS[v.check["check"]]
    c = v.check
    out = [_title("Resistencia de diseño")]
    if governing:
        out.append({"kind": "p", "text": f"Gobierna {STATES[governing]}."})
    return [*out, table([
        Step("Resistencia de diseño", f"φ·{symbol}", f"{num(phi)}·{num(nominal)}", c["capacity"], unit, reference),
        Step("Demanda / capacidad", f"{demand}/(φ·{symbol})", f"{num(c['demand'])}/{num(c['capacity'])}", c["ratio"], "–", "")])]


# --- elastic buckling (Appendix 2) -------------------------------------------------------------------------------------

def _euler(v: View, symbol: str, inertia: str, length: float, name: str, value: float) -> Step:
    axis = symbol[-1]
    return Step(name, f"{symbol} = π²·E·{v.g_name(inertia)}/(K{axis}·L{axis})²", f"π²·{v.e}·{num(v.g_p[inertia])}/{num(length)}²/1000",
                value, "kN",
                f"Ec. 2.3.1-{1 if axis == 'x' else 2} (p. 2-3)")


def _torsional(v: View, terms: Mapping[str, float]) -> Step:
    p, j, cw, ro = v.g_p, *(v.g_name(s) for s in ("J", "Cw", "ro"))
    return Step("Pandeo por torsión", f"Pt = [G·{j} + π²·E·{cw}/(Kt·Lt)²]/{ro}²",
                f"({v.g}·{num(p['J'])} + π²·{v.e}·{num(p['Cw'])}/{num(terms['KtLt_mm'])}²)/{num(p['ro'])}²/1000", terms["Pt_kN"], "kN",
                "Ec. 2.3.1-3 (p. 2-3)")


def _global_compression(v: View) -> list[Step]:
    g, p = v.buckling["compression"]["global"], v.g_p
    terms, modes = g["terms"], g["modes_kN"]
    steps = [_euler(v, "Pex", "Ix", terms["KxLx_mm"], "Pandeo por flexión sobre x", modes["flexural_x"]),
             _euler(v, "Pey", "Iy", terms["KyLy_mm"], "Pandeo por flexión sobre y", modes["flexural_y"]), _torsional(v, terms)]
    if "beta" in terms:
        x, t, b = num(modes["flexural_x"]), num(terms["Pt_kN"]), num(terms["beta"])
        steps += [
            Step("Factor de flexotorsión", "β = 1 − (xo/ro)²·(Kt·Lt/(Kx·Lx))²",
                 f"1 − ({num(p['xo'])}/{num(p['ro'])})²·({num(terms['KtLt_mm'])}/{num(terms['KxLx_mm'])})²", terms["beta"], "–",
                 "Ec. 2.3.1-4 (p. 2-3)"),
            Step("Pandeo por flexotorsión", "[(Pex + Pt) − √((Pex + Pt)² − 4·β·Pex·Pt)]/(2·β)",
                 f"(({x} + {t}) − √(({x} + {t})² − 4·{b}·{x}·{t}))/(2·{b})", modes["flexural_torsional"], "kN",
                 "Ec. 2.3.1.1.2-1 (p. 2-6)")]
    else:
        longest = max(terms["KxLx_mm"], terms["KyLy_mm"])
        steps.append(Step("Pandeo sobre el eje principal menor", "π²·E·I2/máx(Kx·Lx, Ky·Ly)²",
                          f"π²·{v.e}·{num(p['I2'])}/{num(longest)}²/1000", modes["flexural_minor_principal"], "kN",
                          "2.3.1.1.1 (pp. 2-5, 2-6)"))
    return [*steps, Step(f"Esfuerzo crítico global: {MODES[g['mode']]}", "Fcre = Pcre/Ag", f"1000·{num(g['value'])}/{num(v.p['A'])}",
                         g["stress_MPa"], "MPa", "Ec. 2.3.1.1-1 (p. 2-5)")]


def _global_flexure(v: View) -> list[Step]:
    f2 = v.r["F2"]
    g, p = f2["elastic"], v.g_p
    terms, cb = g["terms"], num(f2["Cb"])
    segment = f2.get("Cb_segment")
    if segment:
        m, a, b, c = (num(segment[k]) for k in ("Mmax", "MA", "MB", "MC"))
        steps = [Step(f"Cb del tramo x = {segment['segment_start_m']:.3f} a {segment['segment_end_m']:.3f} m",
                      "Cb = 12.5·Mmax/(2.5·Mmax + 3·MA + 4·MB + 3·MC)", f"12.5·{m}/(2.5·{m} + 3·{a} + 4·{b} + 3·{c})", f2["Cb"], "–",
                      "Ec. 2.3.1-8 (p. 2-4)")]
    else:
        steps = [Step("Cb declarado en la plantilla", "Cb", "", f2["Cb"], "–", "2.3.1 (p. 2-4)")]
    if "Pex_kN" in terms:
        x, t, j = num(terms["Pex_kN"]), num(terms["Pt_kN"]), num(abs(p["j_asym"]))
        steps += [_euler(v, "Pex", "Ix", terms["KxLx_mm"], "Pandeo por flexión sobre x", terms["Pex_kN"]), _torsional(v, terms),
                  Step("Momento crítico global", "Mcre = Cb·Pex·[Cs·|j| + √(j² + ro²·Pt/Pex)]",
                       f"{cb}·{x}·({terms['Cs']}·{j} + √({j}² + {num(p['ro'])}²·{t}/{x}))/1000", g["value"], "kN·m",
                       "Ec. 2.3.1.2.2-1 (p. 2-8)")]
        return steps
    is_c = v.section["shape"] == "C_LIPPED"
    root = f"√({num(terms['Pey_kN'])}·{num(terms['Pt_kN'])})/1000"
    return [*steps, _euler(v, "Pey", "Iy", terms["KyLy_mm"], "Pandeo por flexión sobre y", terms["Pey_kN"]), _torsional(v, terms),
            Step("Momento crítico global", "Mcre = Cb·ro·√(Pey·Pt)" if is_c else "Mcre = (Cb·ro/2)·√(Pey·Pt)",
                 f"{cb}·{num(p['ro'])}{'' if is_c else '/2'}·{root}", g["value"], "kN·m",
                 "Ec. 2.3.1.2.1-1 (p. 2-7)" if is_c else "Ec. 2.3.1.2.3-1 (p. 2-8)")]


def _modulus(v: View, case: str) -> tuple[str, float]:
    """Section property that turns a critical stress into the critical load: Ag, or Sfc of the extreme compression fiber."""
    symbol, key = {"compression": ("Ag", "A"), "flexure_x": ("Sfc", "Sx"), "flexure_y_tips_compression": ("Sfc", "Sy_tip"),
                   "flexure_y_web_compression": ("Sfc", "Sy_web")}[case]
    return symbol, v.p[key if key in v.p else "Sy"]                 # the Z has the same Sy at both fibres


def _hole_factor(case: str) -> str:
    """Factor of the web strip at a hole (pp. 2-10, 2-11)."""
    return "Aneta/Ag" if case == "compression" else "Sfc,neta/Sfc"


def _critical_load(v: View, case: str, mode: str, item: Mapping[str, Any], reference: str) -> Step:
    symbol, modulus = _modulus(v, case)
    axial = case == "compression"
    letter = "P" if axial else "M"
    return Step("Carga crítica" if axial else "Momento crítico", f"{letter}cr{mode} = {symbol}·Fcr{mode}",
                f"{num(modulus)}·{num(item['stress_MPa'])}/{'1000' if axial else '10⁶'}", item["value"], "kN" if axial else "kN·m",
                reference)


_FINITE_STRIP = "Apéndice 2, 2.2 (p. 2-2): franjas finitas"


def _buckling_length(item: Mapping[str, Any]) -> Step:
    return Step("Longitud de pandeo", "Ld = mín(Lcrd, Lm)", f"mín({num(item['Lcrd_mm'])}, {num(item['Lm_mm'])})", item["Ld_mm"], "mm",
                "2.3.3 (p. 2-14)")


def _reduced_web(v: View, item: Mapping[str, Any]) -> list[Step]:
    """Web thickness of the distortional buckling of a member with holes (2.3.3.3); it enters only in the stiffnesses of the web."""
    if v.holes is None:
        return []
    ld, ldh, lh, page = num(item["Ld_mm"]), num(item["Ldh_mm"]), num(item["Lh_mm"]), "2.3.3.3 (p. 2-17)"
    row = v.holes.s is not None
    zero = item["Lh_mm"] > item["Ldh_mm"]
    return [
        Step("Longitud de alma por perforación", "Ldh = mín(Lcrd, Lm, s)" if row else "Ldh = mín(Lcrd, Lm)",
             f"mín({ld}, {num(v.holes.s)})" if v.holes.s is not None else ld, item["Ldh_mm"], "mm", page),
        Step("Espesor reducido del alma", "tr = 0, Lh > Ldh" if zero else "tr = t·(1 − Lh/Ldh)^(1/3)",
             "0" if zero else f"{num(v.d['t'])}·(1 − {lh}/{ldh})^(1/3)", item["tr_mm"], "mm", "Ec. 2.3.3.3-1 (p. 2-17)"),
    ]


def _capped_fcrd(v: View, item: Mapping[str, Any]) -> list[Step]:
    """M9-11: with web holes Fcrd is not larger than without them."""
    if v.holes is None:
        return []
    with_tr, full = item["reduced_web_MPa"], item["without_holes_MPa"]
    return [Step("Esfuerzo sin perforaciones, con el espesor t", "Fcrd,t", "", full, "MPa", "M9-11"),
            Step("Menor de los dos", "Fcrd = mín(Fcrd,tr, Fcrd,t)", f"mín({num(with_tr)}, {num(full)})", item["stress_MPa"], "MPa",
                 "M9-11")]


def _raised_by_the_hole(v: View, case: str) -> list[Block]:
    """M9-11: the note where the cap governs."""
    item = v.buckling[case]["distortional"]
    return [note(CAPPED_FCRD)] if v.holes is not None and item["reduced_web_MPa"] > item["without_holes_MPa"] else []


def _signature_point(v: View, case: str, mode: str, item: Mapping[str, Any], length: float) -> list[Step]:
    """Finite strip result: the half-wavelength and the ordinate of the signature curve, which has no closed formula."""
    capped = _capped_fcrd(v, item) if mode == "d" else []
    return [Step(f"Semionda: {HALF_WAVELENGTHS[item['length_source']]}", f"Lcr{mode}", "", length, "mm", _FINITE_STRIP),
            *([_buckling_length(item), *_reduced_web(v, item)] if mode == "d" else []),
            Step("Esfuerzo crítico en esa semionda", f"Fcr{mode}{',tr' if capped else ''}", "",
                 item["reduced_web_MPa" if capped else "stress_MPa"], "MPa", _FINITE_STRIP), *capped,
            _critical_load(v, case, mode, item, "Ec. 2.1-1 (p. 2-1)" if case == "compression" else "Ec. 2.1-2 (p. 2-1)")]


def _section_local(v: View, case: str, mode: str, item: Mapping[str, Any]) -> list[Step]:
    """Local buckling of one section: the element that governs; the others are in the table of critical loads of the report."""
    if "length_source" in item:
        return _signature_point(v, case, mode, item, item["Lcrl_mm"])
    e = item["elements"][item["governing_element"]]
    section = "2.3.2.1" if case == "compression" else "2.3.2.2"
    scaled, ratio = abs(e["extrapolation"] - 1) > 1e-9, e.get("net_ratio")
    formula = f"Fcr{mode} = k·π²·E/[12·(1 − μ²)]·(t/w)²" + ("·f_ext/f1" if scaled else "") + (f"·{_hole_factor(case)}" if ratio else "")
    numbers = f"{num(e['k'])}·π²·{v.e}/(12·(1 − {v.mu}²))·({num(v.d['t'])}/{num(e['w_mm'])})²"
    return [Step(f"Esfuerzo crítico local: {ELEMENTS[item['governing_element']].lower()} (k según {e['k_source'].replace('Eq.', 'Ec.')})",
                 formula, numbers + (f"·{num(e['extrapolation'])}" if scaled else "") + (f"·{num(ratio)}" if ratio else ""),
                 item["stress_MPa"], "MPa", f"Ec. {section}-2 (p. 2-10)" + ("; User Note (p. 2-11)" if scaled else "")),
            _critical_load(v, case, mode, item, f"Ec. {section}-1 (p. 2-10)")]


def _local_buckling(v: View, case: str) -> list[Step]:
    """With web holes, the gross section, the net one and the lesser load, which Eqs. E3.2-1 and F3.2-1 take (pp. 45, 52)."""
    item = v.buckling[case]["local"]
    if v.holes is None:
        return _section_local(v, case, "ℓ", item)
    letter, unit = ("P", "kN") if case == "compression" else ("M", "kN·m")
    gross, net = item["value"], item["net"]["value"]
    return [*_section_local(v, case, "ℓ,bruta", item), *_section_local(v, case, "ℓ,neta", item["net"]),
            Step("Menor de las dos secciones", f"{letter}crℓ = mín({letter}crℓ,bruta, {letter}crℓ,neta)", f"mín({num(gross)}, {num(net)})",
                 min(gross, net), unit, "E3.2 (p. 45)" if letter == "P" else "F3.2 (p. 52)")]


_DISTORTIONAL = {  # case -> references of Lcrd, k̄φwe, k̃φfg, k̃φwg, Fcrd and the critical load
    "compression": ("Ec. 2.3.3.1-7 (p. 2-14)", "Ec. 2.3.3.1-4 (p. 2-13)", "Ec. 2.3.3.1-5 (p. 2-13)", "Ec. 2.3.3.1-6 (p. 2-13)",
                    "Ec. 2.3.3.1-2 (p. 2-13)", "Ec. 2.3.3.1-1 (p. 2-13)"),
    "flexure_x": ("Ec. 2.3.3.2-4 (p. 2-15)", "Ec. 2.3.3.2-5 (p. 2-15)", "Ec. 2.3.3.2-6 (p. 2-15)", "Ec. 2.3.3.2-7 (p. 2-15)",
                  "Ec. 2.3.3.2-2 (p. 2-14)", "Ec. 2.3.3.2-1 (p. 2-14)"),
    "flexure_y_tips_compression": ("Ec. 2.3.3.2-8 (p. 2-16)", "Ec. 2.3.3.2-9 (p. 2-16)", "Ec. 2.3.3.2-10 (p. 2-16)",
                                   "2.3.3.2(b) (p. 2-16)", "Ec. 2.3.3.2-2 (p. 2-14)", "Ec. 2.3.3.2-1 (p. 2-14)"),
}


def _distortional_buckling(v: View, case: str) -> list[Step]:
    item = v.buckling[case]["distortional"]
    if "length_source" in item:
        return _signature_point(v, case, "d", item, item["Lcrd_mm"])
    k, refs, capped = item["terms"], _DISTORTIONAL[case], _capped_fcrd(v, item)
    fe, we, phi, fg, wg = (num(k[n]) for n in ("k_phi_fe", "k_phi_we", "k_phi", "k_phi_fg", "k_phi_wg"))
    unit = "N·mm/mm/rad"
    beta = "" if case == "compression" else "β·"
    return [
        Step("Semionda crítica", "Lcrd", "", item["Lcrd_mm"], "mm", refs[0]),
        _buckling_length(item), *_reduced_web(v, item),
        Step("Rigidez elástica del ala", "kφfe", "", k["k_phi_fe"], unit, "Ec. 2.3.3.1-3 (p. 2-13)"),
        Step("Rigidez elástica del alma", "kφwe", "", k["k_phi_we"], unit, refs[1]),
        Step("Rigidez geométrica del ala", "kφfg", "", k["k_phi_fg"], "mm²", refs[2]),
        Step("Rigidez geométrica del alma", "kφwg", "", k["k_phi_wg"], "mm²", refs[3]),
        Step("Esfuerzo crítico distorsional", f"Fcrd{',tr' if capped else ''} = {beta}(kφfe + kφwe + kφ)/(kφfg + kφwg)",
             f"{num(item['beta']) + '·' if beta else ''}({fe} + {we} + {phi})/({fg} + {wg})",
             item["reduced_web_MPa" if capped else "stress_MPa"], "MPa", refs[4]), *capped,
        _critical_load(v, case, "d", item, refs[5])]


# --- effective section (Appendix 1) -------------------------------------------------------------------------------------

def _plate(v: View, name: str, symbol: str, e: Mapping[str, Any]) -> list[Step]:
    """Fcrℓ, λ, ρ and the effective width of one element, 1.1(a)."""
    lam, full = num(e["lambda"]), e["lambda"] <= a1.LAMBDA_FULLY_EFFECTIVE
    steps = [
        Step(f"{name}: esfuerzo crítico", "Fcrℓ = k·π²·E/[12·(1 − μ²)]·(t/w)²",
             f"{num(e['k'])}·π²·{v.e}/(12·(1 − {v.mu}²))·({num(v.d['t'])}/{num(e['w_mm'])})²", e["Fcrl_MPa"], "MPa", "Ec. 1.1-4 (p. 1-1)"),
        Step(f"{name}: esbeltez", "λ = √(f/Fcrℓ)", f"√({num(e['f_MPa'])}/{num(e['Fcrl_MPa'])})", e["lambda"], "–", "Ec. 1.1-3 (p. 1-1)")]
    if e.get("hole") == "circular":
        w, dh = num(e["w_mm"]), num(e["dh_mm"])
        return [*steps, Step(
            f"{name}: ancho efectivo", f"{symbol} = w − dh, λ ≤ 0.673" if full else
            f"{symbol} = w·[1 − 0.22/λ − 0.8·dh/w + 0.085·dh/(w·λ)]/λ ≤ w − dh, λ > 0.673",
            f"{w} − {dh}" if full else f"mín({w}·(1 − 0.22/{lam} − 0.8·{dh}/{w} + 0.085·{dh}/({w}·{lam}))/{lam}, {w} − {dh})", e["b_mm"],
            "mm", f"Ec. 1.1.1-{1 if full else 2} (p. 1-3)")]
    return [
        *steps,
        Step(f"{name}: factor de reducción", "ρ = 1, λ ≤ 0.673" if full else "ρ = (1 − 0.22/λ)/λ, λ > 0.673",
             "1" if full else f"(1 − 0.22/{lam})/{lam}", e["rho"], "–", "Ec. 1.1-2 (p. 1-1)"),
        Step(f"{name}: ancho efectivo", f"{symbol} = ρ·w", f"{num(e['rho'])}·{num(e['w_mm'])}", e["b_mm"], "mm", "Ec. 1.1-1 (p. 1-1)")]


def _effective_flange(v: View, e: Mapping[str, Any]) -> list[Step]:
    """1.3(a): flange with a simple lip."""
    s, t, w_t = num(e["S"]), num(v.d["t"]), num(e["w_t"])
    steps = [Step("Ala: parámetro S", "S = 1.28·√(E/f)", f"1.28·√({v.e}/{num(e['f_MPa'])})", e["S"], "–", "Ec. 1.3-7 (p. 1-12)")]
    if not e["stiffener_needed"]:
        return [*steps, Step("Ala: ancho efectivo", "b = w, w/t ≤ 0.328·S", num(e["w_mm"]), e["b_mm"], "mm", "Ec. 1.3-1 (p. 1-12)")]
    r_i, n, d_w = num(e["RI"]), num(e["n"]), num(e["D_w"])
    short = e["D_w"] <= 0.25
    b = num(e["b_mm"])
    return [
        *steps,
        Step("Inercia adecuada del labio", "Ia = 399·t^4·[(w/t)/S − 0.328]^3 ≤ t^4·[115·(w/t)/S + 5]",
             f"mín(399·{t}^4·({w_t}/{s} − 0.328)^3, {t}^4·(115·{w_t}/{s} + 5))", e["Ia_mm4"], "mm⁴", "Ec. 1.3-8 (p. 1-12)"),
        Step("Inercia del labio", "Is = d^3·t·sen²θ/12", f"{num(v.section['elements']['d'])}^3·{t}·sen({num(v.d['lip_angle'])}°)²/12",
             e["Is_mm4"], "mm⁴", "Ec. 1.3-10 (p. 1-13)"),
        Step("Razón de inercias", "RI = Is/Ia ≤ 1", f"mín({num(e['Is_mm4'])}/{num(e['Ia_mm4'])}, 1)", e["RI"], "–", "Ec. 1.3-9 (p. 1-12)"),
        Step("Exponente", "n = 0.582 − (w/t)/(4·S) ≥ 1/3", f"máx(0.582 − {w_t}/(4·{s}), 1/3)", e["n"], "–", "Ec. 1.3-11 (p. 1-13)"),
        Step("Ala: coeficiente de pandeo",
             "k = 3.57·RI^n + 0.43 ≤ 4, D/w ≤ 0.25" if short else "k = (4.82 − 5·D/w)·RI^n + 0.43 ≤ 4, D/w > 0.25",
             f"mín(3.57·{r_i}^{n} + 0.43, 4)" if short else f"mín((4.82 − 5·{d_w})·{r_i}^{n} + 0.43, 4)", e["k"], "–",
             "Tabla 1.3-1 (p. 1-13)"),
        *_plate(v, "Ala", "b", e),
        Step("Ala: parte junto al labio", "b1 = (b/2)·RI", f"{b}/2·{r_i}", e["b1_mm"], "mm", "Ec. 1.3-4 (p. 1-12)"),
        Step("Ala: parte junto al alma", "b2 = b − b1", f"{b} − {num(e['b1_mm'])}", e["b2_mm"], "mm", "Ec. 1.3-5 (p. 1-12)")]


def _effective_lip(v: View, e: Mapping[str, Any], r_i: float) -> list[Step]:
    uniform = e["k_source"] == "1.2.1"
    k = (Step("Labio: coeficiente de pandeo", "k = 0.43, compresión uniforme", "0.43", e["k"], "–", "1.2.1 (p. 1-9)") if uniform else
         Step("Labio: coeficiente de pandeo, ψ = f2/f1", "k = 0.578/(ψ + 0.34)", f"0.578/({num(e['f2_MPa'])}/{num(e['f1_MPa'])} + 0.34)",
              e["k"], "–", "Ec. 1.2.2-2 (p. 1-10)"))
    return [k, *_plate(v, "Labio", "d's", e),
            Step("Labio: ancho efectivo reducido", "ds = d's·RI", f"{num(e['b_mm'])}·{num(r_i)}", e["ds_mm"], "mm", "Ec. 1.3-6 (p. 1-12)")]


def _web_strip(v: View, e: Mapping[str, Any]) -> list[Step]:
    """Web next to a hole as an unstiffened element: uniform compression (1.1.1) or stress gradient (1.1.3)."""
    name = "Franja de alma junto a la perforación"
    width = Step(f"{name}: ancho", "w = (h − dh)/2", f"({num(v.section['elements']['h'])} − {num(e['dh_mm'])})/2", e["w_mm"], "mm",
                 "1.1.1(a) (p. 1-3)" if e["hole"] == "noncircular" else "1.1.3(a) (p. 1-6)")
    if e["hole"] == "noncircular":
        return [width, Step(f"{name}: coeficiente de pandeo", "k = 0.43", "0.43", e["k"], "–", "1.1.1(a) (p. 1-3)"),
                *_plate(v, name, "b", e)]
    return [width, Step(f"{name}: coeficiente de pandeo, ψ = f2/f1", "k = 0.578/(ψ + 0.34)",
                        f"0.578/({num(e['f2_MPa'])}/{num(e['f1_MPa'])} + 0.34)", e["k"], "–", "Ec. 1.2.2-2 (p. 1-10)"),
            *_plate(v, name, "b", e)]


def _effective_web(v: View, e: Mapping[str, Any]) -> list[Step]:
    if e.get("hole") in ("noncircular", "strip"):
        return _web_strip(v, e)
    if "psi" not in e:
        return [Step("Alma: coeficiente de pandeo", "k = 4, compresión uniforme", "4", e["k"], "–", "1.1 (p. 1-1)"),
                *_plate(v, "Alma", "b", e)]
    psi, be, b1 = num(e["psi"]), num(e["b_mm"]), num(e["b1_mm"])
    deep, over = e["ho_bo"] > 4, e["psi"] > a1.PSI_B2
    b2 = ("b2 = be/(1 + ψ) − b1, ho/bo > 4", f"{be}/(1 + {psi}) − {b1}", "7") if deep else \
        ("b2 = be/2, ψ > 0.236", f"{be}/2", "4") if over else ("b2 = be − b1, ψ ≤ 0.236", f"{be} − {b1}", "5")
    return [
        Step("Alma: relación de esfuerzos", "ψ = |f2/f1|", f"{num(abs(e['f2_MPa']))}/{num(e['f1_MPa'])}", e["psi"], "–",
             "Ec. 1.1.2-1 (p. 1-4)"),
        Step("Alma: coeficiente de pandeo", "k = 4 + 2·(1 + ψ)^3 + 2·(1 + ψ)", f"4 + 2·(1 + {psi})^3 + 2·(1 + {psi})", e["k"], "–",
             "Ec. 1.1.2-2 (p. 1-4)"),
        *_plate(v, "Alma", "be", e),
        Step("Alma: parte junto al ala", "b1 = be/(3 + ψ)", f"{be}/(3 + {psi})", e["b1_mm"], "mm",
             f"Ec. 1.1.2-{6 if deep else 3} (p. 1-4)"),
        Step("Alma: parte junto al eje neutro", b2[0], b2[1], e["b2_mm"], "mm", f"Ec. 1.1.2-{b2[2]} (p. 1-4)"),
        Step("Alma: altura plana comprimida", "hc", "", e["compressed_mm"], "mm", "1.1.2(a)(1) (p. 1-4)"),
        Step("Alma: franja inefectiva", "hc − (b1 + b2) ≥ 0", "", e["ineffective_mm"], "mm", "1.1.2(a)(1) (p. 1-4)")]


def _effective_elements(v: View, effective: Mapping[str, Any]) -> list[Step]:
    e = effective["elements"]
    return [*_effective_flange(v, e["flange"]), *_effective_lip(v, e["lip"], e["flange"]["RI"]), *_effective_web(v, e["web"])]


def _effective_moment(v: View, effective: Mapping[str, Any], fn: float, symbol: str, value: float) -> list[Block]:
    """Effective section about x and Eq. F3.1-1; the stresses of the elements are those of the converged neutral axis."""
    ycg, ix, sec, set_ = (num(effective[k]) for k in ("ycg_mm", "Ixe_mm4", "Sec_mm3", "Set_mm3"))
    return [
        note(f"Sección efectiva con la fibra comprimida extrema a f = {num(fn)} MPa. Los esfuerzos del labio y del alma son los de la "
              f"sección efectiva: el eje neutro convergió en {effective['iterations']} iteraciones."),
        table([
            *_effective_elements(v, effective),
            Step("Eje neutro desde la fibra comprimida", "ycg", "", effective["ycg_mm"], "mm", "F3.1 (p. 51)"),
            Step("Inercia efectiva", "Ixe", "", effective["Ixe_mm4"], "mm⁴", "F3.1 (p. 51)"),
            Step("Módulo efectivo, fibra comprimida", "Sec = Ixe/ycg", f"{ix}/{ycg}", effective["Sec_mm3"], "mm³", "F3.1 (p. 51)"),
            Step("Módulo efectivo, fibra traccionada", "Set = Ixe/(H − ycg)", f"{ix}/({num(v.d['H'])} − {ycg})", effective["Set_mm3"],
                 "mm³", "F3.1 (p. 51)"),
            Step("Resistencia local" if symbol == "Mnℓ" else "Momento nominal", f"{symbol} = Sec·Fn ≤ Set·Fy",
                 f"mín({sec}·{num(fn)}, {set_}·{num(v.r['Fy_MPa'] if 'Fy_MPa' in v.r else v.r['Malo']['Fy_MPa'])})/10⁶", value, "kN·m",
                 "Ec. F3.1-1 (p. 51)")])]


# --- strength of each chapter ------------------------------------------------------------------------------------------

def _net_area(v: View) -> Step:
    d3 = v.r["D3"]
    declared = f"{num(d3['Anet_Ag'])}·{num(v.r['Ag_mm2'])}"
    if v.holes is None:
        return Step("Área neta declarada", "Anet = (Anet/Ag)·Ag", declared, d3["Anet_mm2"], "mm²", "M5-3")
    return Step("Área neta: la declarada o la de las perforaciones", "Anet = mín((Anet/Ag)·Ag, Aneta)",
                f"mín({declared}, {num(d3['Anet_hole_mm2'])})", d3["Anet_mm2"], "mm²", "M5-3; M9-7")


def tension(v: View) -> list[Block]:
    r = v.r
    d2, d3 = r["D2"], r["D3"]
    return [
        _title(STATES["D2"]), table([
            Step("Resistencia nominal", "Tn = Ag·Fy", f"{num(r['Ag_mm2'])}·{num(r['Fy_MPa'])}/1000", d2["Tn_kN"], "kN",
                 "Ec. D2-1 (p. 42)"),
            Step("Resistencia de diseño", "φt·Tn", f"{num(d2['phi_t'])}·{num(d2['Tn_kN'])}", d2["phi_Tn_kN"], "kN", "D2 (p. 42)")]),
        _title(STATES["D3"]), table([
            _net_area(v),
            Step("Resistencia nominal", "Tn = Anet·Fu", f"{num(d3['Anet_mm2'])}·{num(r['Fu_MPa'])}/1000", d3["Tn_kN"], "kN",
                 "Ec. D3-1 (p. 42)"),
            Step("Resistencia de diseño", "φt·Tn", f"{num(d3['phi_t'])}·{num(d3['Tn_kN'])}", d3["phi_Tn_kN"], "kN", "D3 (p. 42)")]),
        *_capacity(v, "Tn", r[r["governing"]]["phi_t"], r[r["governing"]]["Tn_kN"], "D1 (p. 42)", r["governing"]),
        note("D1 (p. 42) también limita Tn por la resistencia de las conexiones (capítulo J), que esta memoria no evalúa."),
    ]


def _local_compression_dsm(v: View) -> list[Block]:
    e3, pne = v.r["E3"], num(v.r["E2"]["Pne_kN"])
    ll = num(e3["lambda_l"])
    symbol, gross = ("Pnℓ", e3["Pnl_kN"]) if v.holes is None else ("Pnℓ,bruta", e3["Pnl_gross_kN"])
    return [table([
        *_local_buckling(v, "compression"),
        Step("Esbeltez local", "λℓ = √(Pne/Pcrℓ)", f"√({pne}/{num(e3['Pcrl_kN'])})", e3["lambda_l"], "–", "Ec. E3.2-2 (p. 45)"),
        Step("Resistencia local", f"{symbol} = 1.2·Pne·(1 + 0.10·λℓ²)/(1 + 0.55·λℓ²) ≤ Pne",
             f"mín(1.2·{pne}·(1 + 0.10·{ll}²)/(1 + 0.55·{ll}²), {pne})", gross, "kN", "Ec. E3.2-1 (p. 45)"),
        *([] if v.holes is None else _local_compression_net(v))])]


def _local_compression_net(v: View) -> list[Step]:
    """Eq. E3.2-3 at the net section, and the lesser of the two."""
    r, e3 = v.r, v.r["E3"]
    net, pne, py = e3["net"], num(r["E2"]["Pne_kN"]), num(r["Pynet_kN"])
    ll = num(net["lambda_l"])
    return [
        _net_squash(v),
        Step("Esbeltez local de la sección neta", "λℓ,neta = √(Pne/Pcrℓ,neta)", f"√({pne}/{num(net['Pcrl_kN'])})", net["lambda_l"], "–",
             "Ec. E3.2-2 (p. 45)"),
        Step("Resistencia local de la sección neta",
             "Pnℓ,neta = 1.2·Py,neta·(1 + 0.10·λℓ²)/[1 + 0.55·λℓ²·(Py,neta/Pne)] ≤ Py,neta",
             f"mín(1.2·{py}·(1 + 0.10·{ll}²)/(1 + 0.55·{ll}²·({py}/{pne})), {py})", net["Pnl_kN"], "kN", "Ec. E3.2-3 (p. 45)"),
        Step("Resistencia local", "Pnℓ = mín(Pnℓ,bruta, Pnℓ,neta)", f"mín({num(e3['Pnl_gross_kN'])}, {num(net['Pnl_kN'])})", e3["Pnl_kN"],
             "kN", "E3.2 (p. 45)")]


def _net_squash(v: View) -> Step:
    return Step("Carga de fluencia de la sección neta", "Py,neta = Aneta·Fy", f"{num(v.r['Anet_mm2'])}·{num(v.r['Fy_MPa'])}/1000",
                v.r["Pynet_kN"], "kN", "Ec. E3.2-4 (p. 45)")


def _local_compression_ewm(v: View) -> list[Block]:
    e3, e2 = v.r["E3"], v.r["E2"]
    hole = e3.get("hole")
    effective, fn = e3["effective"], num((hole or e2)["Fn_MPa"])
    at_hole = [] if hole is None else [
        Step("Esfuerzo crítico global aumentado", "Fcre·Ag/Aneta", f"{num(e2['Fcre_MPa'])}·{num(v.r['Ag_mm2'])}/{num(v.r['Anet_mm2'])}",
             hole["Fcre_MPa"], "MPa", "E3.1 (p. 45)"), *_global_stress(v.r["Fy_MPa"], hole)]
    out = [
        note(f"Área efectiva con todos los elementos a f = Fn = {fn} MPa."
             + ("" if hole is None else " Con perforaciones, este Fn sale de Fcre·Ag/Aneta (E3.1, p. 45).")), table([
            *at_hole, *_effective_elements(v, effective),
            Step("Área efectiva", "Ae = Ag − t·Σ(anchos inefectivos)", "", effective["Ae_mm2"], "mm²", "E3.1 (p. 45)"),
            Step("Resistencia local", "Pnℓ = Ae·Fn ≤ Pne", f"mín({num(effective['Ae_mm2'])}·{fn}/1000, {num(e2['Pne_kN'])})", e3["Pnl_kN"],
                 "kN", "Ec. E3.1-1 (p. 44)")])]
    if abs(effective["centroid_shift_mm"]) > 1e-9:
        shift = num(effective["centroid_shift_mm"])
        out.append(note(f"El centroide de la sección efectiva queda a {shift} mm del de la bruta (positivo hacia los labios). La norma no "
                         "pide un momento adicional por ello y no se añade (M7-5)."))
    return out


def _global_stress(fy_mpa: float, e: Mapping[str, float]) -> list[Step]:
    """λc and Fn of E2; `e` holds Fcre and both."""
    fy, lc = num(fy_mpa), num(e["lambda_c"])
    inelastic = e["lambda_c"] <= chapter_e.LAMBDA_C_INELASTIC
    return [
        Step("Esbeltez global", "λc = √(Fy/Fcre)", f"√({fy}/{num(e['Fcre_MPa'])})", e["lambda_c"], "–", "Ec. E2-4 (p. 43)"),
        Step("Esfuerzo global", "Fn = 0.658^(λc²)·Fy, λc ≤ 1.5" if inelastic else "Fn = (0.877/λc²)·Fy, λc > 1.5",
             f"0.658^({lc}²)·{fy}" if inelastic else f"(0.877/{lc}²)·{fy}", e["Fn_MPa"], "MPa",
             f"Ec. E2-{2 if inelastic else 3} (p. 43)")]


def _distortional_strength(v: View) -> list[Step]:
    """Eq. E4-1, or E4-4 with web holes."""
    e4 = v.r["E4"]
    py, ld = num(e4["Py_kN"]), num(e4["lambda_d"])
    if v.holes is None:
        return [Step("Resistencia distorsional", "Pnd = 1.2·Py·(1 + 0.05·λd²)/(1 + 0.67·λd²) ≤ Py",
                     f"mín(1.2·{py}·(1 + 0.05·{ld}²)/(1 + 0.67·{ld}²), {py})", e4["Pnd_kN"], "kN", "Ec. E4-1 (p. 46)")]
    net = num(v.r["Pynet_kN"])
    return [_net_squash(v),
            Step("Resistencia distorsional", "Pnd = 1.2·Py,neta·(1 + 0.05·λd²)/[1 + 0.67·λd²·(Py,neta/Py)] ≤ Py,neta",
                 f"mín(1.2·{net}·(1 + 0.05·{ld}²)/(1 + 0.67·{ld}²·({net}/{py})), {net})", e4["Pnd_kN"], "kN", "Ec. E4-4 (p. 47)")]


def compression(v: View) -> list[Block]:
    r = v.r
    e2, e4 = r["E2"], r["E4"]
    fy, py = num(r["Fy_MPa"]), num(e4["Py_kN"])
    return [
        _title(STATES["E2"]), table([
            *_global_compression(v), *_global_stress(r["Fy_MPa"], e2),
            Step("Resistencia global", "Pne = Ag·Fn", f"{num(r['Ag_mm2'])}·{num(e2['Fn_MPa'])}/1000", e2["Pne_kN"], "kN",
                 "Ec. E2-1 (p. 43)")]),
        _title(STATES["E3"]), *(_local_compression_dsm(v) if v.check["method"] == "DSM" else _local_compression_ewm(v)),
        _title(STATES["E4"]), table([
            *_distortional_buckling(v, "compression"),
            Step("Carga de fluencia", "Py = Ag·Fy", f"{num(r['Ag_mm2'])}·{fy}/1000", e4["Py_kN"], "kN", "Ec. E4-3 (p. 46)"),
            Step("Esbeltez distorsional", "λd = √(Py/Pcrd)", f"√({py}/{num(e4['Pcrd_kN'])})", e4["lambda_d"], "–", "Ec. E4-2 (p. 46)"),
            *_distortional_strength(v)]), *_raised_by_the_hole(v, "compression"),
        *_capacity(v, "Pn", r["phi_c"], r["Pn_kN"], "E1; φc de E2 a E4 (pp. 43-46)", r["governing"]),
    ]


def _yielding(r: Mapping[str, Any]) -> list[Step]:
    """My, Mp, ks, βs and My3, shared by F2 to F4 and by Mnℓo; `r` holds the values under the same keys in both."""
    fy, my, mp = num(r["Fy_MPa"]), num(r["My_kNm"]), num(r["Mp_kNm"])
    return [
        Step("Momento de primera fluencia", "My = Sf·Fy", f"{num(r['Sf_mm3'])}·{fy}/10⁶", r["My_kNm"], "kN·m", "Ec. F2.1-2 (p. 48)"),
        Step("Momento plástico", "Mp = Zf·Fy", f"{num(r['Zf_mm3'])}·{fy}/10⁶", r["Mp_kNm"], "kN·m", "Ec. F2.2-3 (p. 50)"),
        Step("Factor de forma", "ks = Mp/My", f"{mp}/{my}", r["ks"], "–", "Ec. F3.2-3 (p. 52)"),
        Step("Posición del eje neutro", "βs = 2·yc/d ≥ 0.4", f"máx(2·{num(r['yc_mm'])}/{num(r['d_mm'])}, 0.4)", r["beta_s"], "–",
             "Ec. F3.2-4 (p. 52)"),
        Step("Momento en el límite de deformación", "My3 = Mp − (Mp − My)/9", f"{mp} − ({mp} − {my})/9", r["My3_kNm"], "kN·m",
             "Ec. F3.2-5 (p. 52)")]


def _net_yielding(r: Mapping[str, Any]) -> list[Step]:
    """Moments of the net section, for Eqs. F3.2-6 and F4-4; nothing without web holes."""
    n = r.get("net_moments")
    if n is None:
        return []
    fy, my, mp = num(r["Fy_MPa"]), num(n["Mynet_kNm"]), num(n["Mpnet_kNm"])
    return [
        Step("Primera fluencia de la sección neta", "My,neta = Sf,neta·Fy", f"{num(n['Sfnet_mm3'])}·{fy}/10⁶", n["Mynet_kNm"], "kN·m",
             "Ec. F3.2-9 (p. 53)"),
        Step("Momento plástico de la sección neta", "Mp,neta = Zf,neta·Fy", f"{num(n['Zfnet_mm3'])}·{fy}/10⁶", n["Mpnet_kNm"], "kN·m",
             "Ec. F3.2-7 (p. 53)"),
        Step("Límite de deformación de la sección neta", "My3,neta = Mp,neta − (Mp,neta − My,neta)/9", f"{mp} − ({mp} − {my})/9",
             n["My3net_kNm"], "kN·m", "Ec. F3.2-8 (p. 53)")]


def _net_local_moment(r: Mapping[str, Any], item: Mapping[str, Any], m: float, symbol: str, alpha: float, value: float) -> list[Step]:
    """Eq. F3.2-6 at the net section and the lesser of the two; `symbol` names the limited global moment `m`."""
    net, n = item["net"], r["net_moments"]
    mp, lam = num(n["Mpnet_kNm"]), num(net["lambda_l"])
    return [
        Step("Esbeltez local de la sección neta", f"λℓ,neta = √({symbol}/Mcrℓ,neta)", f"√({num(m)}/{num(net['Mcrl_kNm'])})",
             net["lambda_l"], "–", "Ec. F3.2-2 (p. 52)"),
        Step("Resistencia local de la sección neta",
             f"Mnℓ,neta = Mp,neta·(1 + 0.10·αs·λℓ²)/[1 + 0.55·βs·λℓ²·Mp,neta/(ks·{symbol})] ≤ My3,neta",
             f"mín({mp}·(1 + 0.10·{num(alpha)}·{lam}²)/(1 + 0.55·{num(r['beta_s'])}·{lam}²·{mp}/({num(r['ks'])}·{num(m)})), "
             f"{num(n['My3net_kNm'])})", net["Mnl_kNm"], "kN·m", "Ec. F3.2-6 (p. 53)"),
        Step("Resistencia local", "Mnℓ = mín(Mnℓ,bruta, Mnℓ,neta)", f"mín({num(item['Mnl_gross_kNm'])}, {num(net['Mnl_kNm'])})", value,
             "kN·m", "F3.2 (p. 52)")]


def _local_moment(ks: float, m: float, alpha: float, beta: float, lam: float, my3: float) -> str:
    return (f"mín({num(ks)}·{num(m)}·(1 + 0.10·{num(alpha)}·{num(lam)}²)/(1 + 0.55·{num(beta)}·{num(lam)}²), {num(my3)})")


def _global_moment_dsm(v: View) -> list[Step]:
    f2, mp, mcre = v.r["F2"], num(v.r["Mp_kNm"]), num(v.r["F2"]["Mcre_kNm"])
    inelastic = f2["Mcre_kNm"] > 0.5 * v.r["Mp_kNm"]
    return [Step("Resistencia global", "Mne = Mp·(1 − 0.25·Mp/Mcre), Mcre > 0.5·Mp" if inelastic else "Mne = Mcre, Mcre ≤ 0.5·Mp",
                 f"{mp}·(1 − 0.25·{mp}/{mcre})" if inelastic else mcre, f2["Mne_kNm"], "kN·m",
                 f"Ec. F2.2-{1 if inelastic else 2} (p. 50)")]


def _global_moment_ewm(v: View) -> list[Step]:
    r, f2 = v.r, v.r["F2"]
    sf = num(r["Sf_mm3"])
    return [
        Step("Esfuerzo crítico global", "Fcre = Mcre/Sfc", f"{num(f2['Mcre_kNm'])}·10⁶/{sf}", f2["Fcre_MPa"], "MPa",
             "Ec. 2.3.1.2-1 (p. 2-7)"),
        _bending_stress(r["Fy_MPa"], f2),
        Step("Resistencia global", "Mne = Sfc·Fn ≤ My", f"mín({sf}·{num(f2['Fn_MPa'])}/10⁶, {num(r['My_kNm'])})", f2["Mne_kNm"], "kN·m",
             "Ec. F2.1-1 (p. 48)")]


def _bending_stress(fy_mpa: float, item: Mapping[str, float]) -> Step:
    """Fn of F2.1; `item` holds it and Fcre."""
    fy, fcre, ratio = num(fy_mpa), num(item["Fcre_MPa"]), item["Fcre_MPa"] / fy_mpa
    if ratio >= chapter_f.FCRE_FY_YIELDING:
        stress = ("Fn = Fy, Fcre ≥ 2.78·Fy", fy, 3)
    elif ratio > chapter_f.FCRE_FY_ELASTIC:
        stress = ("Fn = (10/9)·Fy·[1 − 10·Fy/(36·Fcre)], 0.56·Fy < Fcre < 2.78·Fy", f"10/9·{fy}·(1 − 10·{fy}/(36·{fcre}))", 4)
    else:
        stress = ("Fn = Fcre, Fcre ≤ 0.56·Fy", fcre, 5)
    return Step("Esfuerzo global", stress[0], stress[1], item["Fn_MPa"], "MPa", f"Ec. F2.1-{stress[2]} (p. 49)")


def _local_moment_ewm(v: View) -> list[Block]:
    f2, f3 = v.r["F2"], v.r["F3"]
    hole = f3.get("hole")
    fn = (hole or f2)["Fn_MPa"]
    section = _effective_moment(v, f3["effective"], fn, "Mnℓ", f3["Mnl_kNm"])
    if hole is None:
        return section
    return [
        note("Con perforaciones, el Fn de F3.1 sale de Fcre·Sfc/Sfc,neta (F3.1, p. 52)."), table([
            Step("Esfuerzo crítico global aumentado", "Fcre·Sfc/Sfc,neta",
                 f"{num(f2['Fcre_MPa'])}·{num(v.r['Sf_mm3'])}/{num(hole['Sfcnet_mm3'])}", hole["Fcre_MPa"], "MPa", "F3.1 (p. 52)"),
            _bending_stress(v.r["Fy_MPa"], hole)]), *_ignored_hole(f3["effective"]), *section]


def _ignored_hole(effective: Mapping[str, Any]) -> list[Block]:
    if "hole" in effective["elements"]["web"]:
        return []
    return [note("dh/h < 0.38: el alma se calcula como si no hubiera perforación, sin descontarla (1.1.3(a), p. 1-6; M9-4).")]


def _local_moment_dsm(v: View) -> list[Block]:
    r, f2, f3 = v.r, v.r["F2"], v.r["F3"]
    symbol, gross = ("Mnℓ", f3["Mnl_kNm"]) if v.holes is None else ("Mnℓ,bruta", f3["Mnl_gross_kNm"])
    return [table([
        *_local_buckling(v, r["case"]),
        Step("Momento global limitado (Mne con barra en la norma)", "Mne,lím = mín(Mne, My)",
             f"mín({num(f2['Mne_kNm'])}, {num(r['My_kNm'])})", f3["Mne_bar_kNm"], "kN·m", "F3.2 (p. 52)"),
        Step("Esbeltez local", "λℓ = √(Mne,lím/Mcrℓ)", f"√({num(f3['Mne_bar_kNm'])}/{num(f3['Mcrl_kNm'])})", f3["lambda_l"], "–",
             "Ec. F3.2-2 (p. 52)"),
        Step("Resistencia local", f"{symbol} = ks·Mne,lím·(1 + 0.10·αs·λℓ²)/(1 + 0.55·βs·λℓ²) ≤ My3",
             _local_moment(r["ks"], f3["Mne_bar_kNm"], r["alpha_s"]["local"], r["beta_s"], f3["lambda_l"], r["My3_kNm"]), gross,
             "kN·m", "Ec. F3.2-1 (p. 52)"),
        *([] if v.holes is None else
          _net_local_moment(r, f3, f3["Mne_bar_kNm"], "Mne,lím", r["alpha_s"]["local"], f3["Mnl_kNm"]))])]


def _distortional_moment(v: View) -> list[Block]:
    r, f4 = v.r, v.r["F4"]
    if f4.get("occurs") is False:
        return [note(NO_DISTORTIONAL)]
    my, mp, ld, alpha = num(r["My_kNm"]), num(r["Mp_kNm"]), num(f4["lambda_d"]), num(r["alpha_s"]["distortional"])
    n = r.get("net_moments")
    strength = Step(
        "Resistencia distorsional", "Mnd = Mp·(1 + 0.07·αs·λd²)/(1 + 0.60·βs·λd²) ≤ My3",
        f"mín({mp}·(1 + 0.07·{alpha}·{ld}²)/(1 + 0.60·{num(r['beta_s'])}·{ld}²), {num(r['My3_kNm'])})", f4["Mnd_kNm"], "kN·m",
        "Ec. F4-1 (p. 54)") if n is None else Step(
        "Resistencia distorsional", "Mnd = Mp,neta·(1 + 0.07·αs·λd²)/[1 + 0.60·βs·λd²·(Mp,neta/Mp)] ≤ My3,neta",
        f"mín({num(n['Mpnet_kNm'])}·(1 + 0.07·{alpha}·{ld}²)/(1 + 0.60·{num(r['beta_s'])}·{ld}²·({num(n['Mpnet_kNm'])}/{mp})), "
        f"{num(n['My3net_kNm'])})", f4["Mnd_kNm"], "kN·m", "Ec. F4-4 (p. 55)")
    return [table([
        *_distortional_buckling(v, r["case"]),
        Step("Esbeltez distorsional", "λd = √(My/Mcrd)", f"√({my}/{num(f4['Mcrd_kNm'])})", f4["lambda_d"], "–", "Ec. F4-2 (p. 54)"),
        strength]), *_raised_by_the_hole(v, r["case"])]


def flexure(v: View) -> list[Block]:
    r = v.r
    alpha, dsm = r["alpha_s"], v.check["method"] == "DSM"
    local = f"{num(alpha['local'])} en F3 (User Note, p. 53) y " if dsm else ""
    return [
        {"kind": "p", "text": f"Caso: {BENDING[r['case']]}. αs = {local}{num(alpha['distortional'])} en F4 (User Note, p. 55)."},
        *_second_order(v),
        _title("Momentos de fluencia"), table([*_yielding(r), *_net_yielding(r)]),
        _title(STATES["F2"]), table([*_global_flexure(v), *(_global_moment_dsm(v) if dsm else _global_moment_ewm(v))]),
        _title(STATES["F3"]), *(_local_moment_dsm(v) if dsm else _local_moment_ewm(v)),
        _title(STATES["F4"]), *_distortional_moment(v),
        *_capacity(v, "Mn", r["phi_b"], r["Mn_kNm"], "F1; φb de F2 a F4 (pp. 48-54)", r["governing"]),
    ]


def _shear_buckling(v: View, width: str, value: float, kv: float, v_cr: float, reference: str) -> Step:
    b, t = num(value), num(v.d["t"])
    return Step("Cortante crítico", f"Vcr = π²·E·kv·{width}·t/[12·(1 − μ²)·({width}/t)²]",
                f"π²·{v.e}·{num(kv)}·{b}·{t}/(12·(1 − {v.mu}²)·({b}/{t})²)/1000", v_cr, "kN", reference)


def _shear_plate(v: View, width: str, value: float, kv: float, s: Mapping[str, float], references: tuple[str, str]) -> list[Step]:
    """Vcr, Vy, λv and Vn of G2.1 for a flat element of `width`."""
    b, t, vy, lam = num(value), num(v.d["t"]), num(s["Vy_kN"]), num(s["lambda_v"])
    return [
        Step("Coeficiente de pandeo", "kv", "", kv, "–", references[0]),
        _shear_buckling(v, width, value, kv, s["Vcr_kN"], references[1]),
        Step("Cortante de fluencia", f"Vy = 0.6·{width}·t·Fy", f"0.6·{b}·{t}·{num(v.r['Fy_MPa'])}/1000", s["Vy_kN"], "kN",
             "Ec. G2.1-3 (p. 57)"),
        Step("Esbeltez", "λv = √(Vy/Vcr)", f"√({vy}/{num(s['Vcr_kN'])})", s["lambda_v"], "–", "Ec. G2.1-2 (p. 57)"),
        Step("Resistencia nominal", "Vn = 1.2·Vy/(1 + 0.57·λv²) ≤ Vy", f"mín(1.2·{vy}/(1 + 0.57·{lam}²), {vy})", s["Vn_kN"], "kN",
             "Ec. G2.1-1 (p. 56)")]


def _shear_at_hole(v: View, holes: HolesInput) -> list[Block]:
    """G3, pp. 58-59: G2.1 with Vyh and Vcrh."""
    r, s = v.r, v.r["hole"]
    h, a, dh, lh, bf = num(r["h_mm"]), num(s["a_mm"]), num(s["dh_mm"]), num(s["Lh_mm"]), num(v.d["B"])
    vyh, lam = num(s["Vyh_kN"]), num(s["lambda_v"])
    raw = f"{num(holes.length)}/{num(holes.dh)}"
    equivalent = [] if holes.shape == "rectangular" else [
        Step("Profundidad equivalente", "dh,eq = [0.003·(Lh/dh) + 0.822]·dh", f"(0.003·{raw} + 0.822)·{num(holes.dh)}", s["dh_mm"], "mm",
             "Ec. G3-9 (p. 59)"),
        Step("Longitud equivalente, Ah: área de la perforación", "Lh,eq = 0.865·Ah/dh,eq", "", s["Lh_mm"], "mm", "Ec. G3-10 (p. 59)")]
    row = [] if holes.single else [
        Step("Coeficiente de pandeo de la fila", "kv = mín(kv,1, kv con a → ∞)",
             f"mín({num(s['kv_first_hole'])}, 4.86 − 3.63·{dh}/{h} + 0.57·{bf}/{h})", s["kv"], "–", "Ec. G3-8 (p. 59); M9-9")]
    return [_title("G3, alma en la perforación"), table([
        *equivalent,
        Step("Fluencia en la perforación", "Vyh/Vy, según dh/h y Lh/dh", "", s["Vyh_Vy"], "–", "Ecs. G3-1 a G3-5 (pp. 58-59)"),
        Step("Cortante de fluencia", "Vyh = (Vyh/Vy)·Vy", f"{num(s['Vyh_Vy'])}·{num(r['Vy_kN'])}", s["Vyh_kN"], "kN", "G3 (p. 58)"),
        Step("Dos veces la distancia del extremo al centro de la primera perforación", "a = 2·(extremo + Lh/2)",
             f"2·({num(cast(float, holes.end_distance))} + {num(holes.length)}/2)", s["a_mm"], "mm", "G3 (p. 58)"),
        Step("Coeficiente de pandeo de la primera perforación",
             "kv,1 = 4.86 + 6.15·h/a − 3.63·dh/h − 19.6·dh/a + 13.9·dh²/(a·h) + 0.57·bf/h",
             f"4.86 + 6.15·{h}/{a} − 3.63·{dh}/{h} − 19.6·{dh}/{a} + 13.9·{dh}²/({a}·{h}) + 0.57·{bf}/{h}", s["kv_first_hole"], "–",
             "Ec. G3-8 (p. 59)"), *row,
        _shear_buckling(v, "h", r["h_mm"], s["kv"], s["Vcr_kN"], "Ecs. G2.3-1 a G2.3-3 (p. 57)"),
        Step("Reducción por la longitud", "αvh = [1 − 0.4·(Lh − dh)/h]²", f"(1 − 0.4·({lh} − {dh})/{h})²", s["alpha_vh"], "–",
             "Ec. G3-7 (p. 59)"),
        Step("Cortante crítico en la perforación", "Vcrh = αvh·Vcr", f"{num(s['alpha_vh'])}·{num(s['Vcr_kN'])}", s["Vcrh_kN"], "kN",
             "Ec. G3-6 (p. 59)"),
        Step("Esbeltez", "λv = √(Vyh/Vcrh)", f"√({vyh}/{num(s['Vcrh_kN'])})", s["lambda_v"], "–", "Ec. G2.1-2 (p. 57)"),
        Step("Resistencia en la perforación", "Vnh = 1.2·Vyh/(1 + 0.57·λv²) ≤ Vyh", f"mín(1.2·{vyh}/(1 + 0.57·{lam}²), {vyh})", s["Vn_kN"],
             "kN", "Ec. G2.1-1 (p. 56)")]),
        note("Se toma la menor resistencia, del alma llena o en la perforación, en todas las estaciones: la plantilla no dice dónde está "
             "cada perforación (M9-3).")]


def shear_y(v: View) -> list[Block]:
    r = v.r
    holes = [] if v.holes is None else _shear_at_hole(v, v.holes)
    symbol, nominal = ("Vn", r["Vn_kN"]) if v.holes is None else ("mín(Vn, Vnh)", min(r["Vn_kN"], r["hole"]["Vn_kN"]))
    return [
        _title("G2.1, alma sin rigidizadores"),
        table(_shear_plate(v, "h", r["h_mm"], r["kv"], r, ("Ecs. 2.3.4-2 a 2.3.4-8 (p. 2-18)", "Ec. 2.3.4-1 (p. 2-18)"))),
        *holes, *_capacity(v, symbol, r["phi_v"], nominal, "G2 (p. 56)" if v.holes is None else "G2 y G3 (pp. 56, 58)"),
    ]


def shear_x(v: View) -> list[Block]:
    r = v.r
    one = r["one_flange"]
    return [
        _title("G2.1 aplicada a cada ala"),
        table([*_shear_plate(v, "b", r["b_mm"], r["kv"], one, ("G2.3(a) (p. 57)", "Ecs. G2.3-1 a G2.3-3 (p. 57)")),
               Step("Resistencia de las dos alas", "Vn = 2·Vn,ala", f"2·{num(one['Vn_kN'])}", r["Vn_kN"], "kN", "M5-6")]),
        *_capacity(v, "Vn", r["phi"], r["Vn_kN"], "A1.2.6(c) (p. 2)"),
        note("Análisis racional (A1.2.6(c), p. 2; decisión M5-6): G1 solo cubre el cortante en el plano del alma. Las dos alas actúan "
              "como almas, kv = 5.34 supone que el labio sostiene el borde del ala y los labios no aportan resistencia."),
    ]


def web_crippling(v: View) -> list[Block]:
    r = v.r
    point, c = r["point"], r["coefficients"]
    t, h, n = num(v.d["t"]), num(r["h_mm"]), num(point["N"])
    page = str(c["source"]).replace("Table", "Tabla")
    steps = [Step("Resistencia de un alma, θ = 90°", "Pn = C·t²·Fy·(1 − CR·√(R/t))·(1 + CN·√(N/t))·(1 − Ch·√(h/t))",
                  f"{num(c['C'])}·{t}²·{num(r['Fy_MPa'])}·(1 − {num(c['CR'])}·√({num(v.d['R'])}/{t}))·(1 + {num(c['CN'])}·√({n}/{t}))"
                  f"·(1 − {num(c['Ch'])}·√({h}/{t}))/1000", r["Pn_kN"], "kN", "Ec. G5-1 (p. 60)")]
    nominal, over = r["Pn_kN"], r.get("overhang")
    if over:
        nominal = over["Pnc_kN"]
        a = num(over["alpha"])
        steps.append(Step(f"Factor por voladizo, Lo/h = {num(over['Lo_h'])}", "α", "", over["alpha"], "–", "Ec. G5-3 (p. 61)"))
        capped = "Pn_IOF_kN" in over
        pn = num(r["Pn_kN"])
        steps.append(Step("Resistencia con voladizo", "Pnc = α·Pn ≤ Pn,IOF" if capped else "Pnc = α·Pn",
                          f"máx({pn}, mín({a}·{pn}, {num(over['Pn_IOF_kN'])}))" if capped else f"{a}·{pn}",
                          nominal, "kN", "Ec. G5-2 (p. 60)"))
    fastened = "sujeta" if point["fastened"] else "sin sujetar"
    jump = r["Pw_source"].startswith("jump")
    return [
        {"kind": "p", "text": f"Punto de apoyo en x = {num(point['x'])} mm, N = {n} mm: {LOAD_CASES[point['load_case']]}, "
                              f"ala {fastened} al apoyo, a {num(point['end_distance'])} mm del extremo. Pw es "
                              + ("el salto de V2 entre los dos lados de la estación." if jump else "|V2| en el extremo del elemento.")},
        {"kind": "p", "text": f"Coeficientes de la {page}: C = {num(c['C'])}, CR = {num(c['CR'])}, CN = {num(c['CN'])}, "
                              f"Ch = {num(c['Ch'])}, φw = {num(r['phi_w'])}."},
        _title("G5, un alma sin perforaciones"), table(steps),
        *([] if v.holes is None else _crippling_at_hole(v, nominal)),
        *(_capacity(v, "Pn" if not over else "Pnc", r["phi_w"], nominal, page) if v.holes is None else
          _capacity(v, "Rc·Pn", r["phi_w"], r["hole"]["Pn_kN"], page)),
    ]


def _crippling_at_hole(v: View, nominal: float) -> list[Block]:
    """G6, p. 65: Rc times the strength of G5."""
    hole, point = v.r["hole"], v.r["point"]
    end = point["load_case"] == "EOF"
    h, dh, x = num(v.r["h_mm"]), num(hole["dh_mm"]), num(point["hole_distance"])
    formula, a, b, c = ("Rc = 1.01 − 0.325·dh/h + 0.083·x/h ≤ 1", "1.01", "0.325", "0.083") if end else (
        "Rc = 0.90 − 0.047·dh/h + 0.053·x/h ≤ 1", "0.90", "0.047", "0.053")
    return [_title("G6, alma con perforaciones"), table([
        Step(f"Factor de reducción, x = {x} mm hasta la perforación", formula, f"mín({a} − {b}·{dh}/{h} + {c}·{x}/{h}, 1)", hole["Rc"], "–",
             f"Ec. G6-{1 if end else 2} (p. 65)"),
        Step("Resistencia reducida", "Rc·Pn", f"{num(hole['Rc'])}·{num(nominal)}", hole["Pn_kN"], "kN", "G6 (p. 65)")])]


# --- interaction (Chapter H) -------------------------------------------------------------------------------------------

def _second_order(v: View) -> list[Block]:
    """Required moments with compression and bending (C1, M6-1)."""
    info = v.r.get("required_moments")
    if not info:
        return []
    if "analysis" not in info:                                           # H1 is INCOMPLETE for this reason (M6-1)
        return [note("Momentos de ETABS sin amplificar: la plantilla no declara si el análisis es de segundo orden (etabs.analysis).")]
    if info["analysis"] == "second_order":
        return [note("Momentos de segundo orden: la plantilla declara que ETABS incluye P-Δ y P-δ (C1.1.1.1, p. 30).")]
    steps: list[Step] = []
    pu = v.others["compression"]["demand"]
    for axis in ("x", "y"):
        a = info.get(axis)
        if not a or "B1" not in a:
            continue
        steps += [
            Step(f"Carga elástica en el plano de flexión, {axis}", f"Pe1 = π²·(0.90·τb·E·{v.g_name('I')})/(K1·L)²",
                 f"π²·0.90·{num(a['tau_b'])}·{v.e}·{num(v.g_p['I' + axis])}/({num(a['K1'])}·{num(a['L_mm'])})²/1000", a["Pe1_kN"], "kN",
                 "Ec. C1.2.1.1-5 (p. 34)" + ("" if v.holes is None else "; M9-10")),
            Step(f"Amplificador P-δ, {axis}", "B1 = Cm/(1 − Pu/Pe1) ≥ 1", f"máx({num(a['Cm'])}/(1 − {num(pu)}/{num(a['Pe1_kN'])}), 1)",
                 a["B1"], "–", "Ec. C1.2.1.1-3 (p. 34)")]
    amplified = note("La plantilla declara que ETABS incluye solo P-Δ: los momentos se amplifican por B1 (C1.1.1.1, p. 31).")
    return [_title("Momentos de segundo orden"), amplified, *([table(steps)] if steps else [])]


def _component(v: View, name: str, label: str) -> Step:
    c = v.others[name]
    return Step(CHECKS[name][0], label, f"{num(c['demand'])}/{num(c['capacity'])}", c["ratio"], "–",
                f"{'Capítulo' if len(c['chapter']) == 1 else 'Sección'} {c['chapter']}")


def _verdict(v: View, labels: Mapping[str, tuple[str, str, str]]) -> list[Block]:
    """Every expression of the provision and the one that governs. labels: equation -> (formula, substitution, reference)."""
    r = v.r
    steps = [Step("Ecuación", *labels[e["equation"]][:2], e["value"], "–", labels[e["equation"]][2]) for e in r["expressions"]]
    return [table([*steps, Step("Demanda / límite", "valor / límite", f"{num(v.check['demand'])}/{num(v.check['capacity'])}",
                                v.check["ratio"], "–", labels[r["governing"]][2])])]


def _tension_fiber(v: View, bending: list[str]) -> list[Step]:
    """The bending terms of Eq. H1.1-1."""
    steps = []
    for n in bending:
        y, axis = v.r["tension_yielding"][n], n[-1]
        steps += [
            Step(f"Fluencia de la fibra traccionada, {axis}", f"M{axis}at = φb·Sft·Fy",
                 f"0.90·{num(y['Sft_mm3'])}·{num(v.others[n]['result']['Fy_MPa'])}/10⁶", y["Mat_kNm"], "kN·m", "Ec. H1.1-3b (p. 69)"),
            Step(f"Razón, {axis}", f"M{axis}/M{axis}at", f"{num(v.others[n]['demand'])}/{num(y['Mat_kNm'])}", y["ratio"], "–", "")]
    return steps


def h1(v: View) -> list[Block]:
    r = v.r
    if "component_ratios" not in r:                          # unstable member: B1 has no value (domain/interaction.py)
        return [{"kind": "alert", "text": f"Pu = {num(v.check['demand'])} kN alcanza Py o Pe1 = {num(v.check['capacity'])} kN: B1 no "
                                          "existe y el miembro es inestable (C1.2.1.1, p. 34)."}]
    ratios = r["component_ratios"]
    axial = next((n for n in ("tension", "compression") if n in ratios), None)
    bending = [n for n in ("flexure_x", "flexure_y") if n in ratios]
    steps = [_component(v, n, RATIOS[n]) for n in ratios]
    moments = " + ".join(num(ratios[n]) for n in bending)
    symbols = " + ".join(RATIOS[n] for n in bending)
    if axial != "tension":
        prefix, value = ("P/Pa + ", f"{num(ratios['compression'])} + ") if axial else ("", "")
        return [*_second_order(v), _title("Razones de cada componente"), table(steps), _title("H1.2"), *_verdict(v, {
            "Eq. H1.2-1": (f"{prefix}{symbols} ≤ 1", value + moments, "Ec. H1.2-1 (p. 70)")})]
    first = " + ".join(num(r["tension_yielding"][n]["ratio"]) for n in bending)
    t = num(ratios["tension"])
    return [_title("Razones de cada componente"), table(steps + _tension_fiber(v, bending)), _title("H1.1"), *_verdict(v, {
        "Eq. H1.1-1": (" + ".join(f"M{n[-1]}/M{n[-1]}at" for n in bending) + " + T/Ta ≤ 1", f"{first} + {t}", "Ec. H1.1-1 (p. 69)"),
        "Eq. H1.1-2": (f"{symbols} − T/Ta ≤ 1", f"{moments} − {t}", "Ec. H1.1-2 (p. 69)")})]


def _braced(v: View) -> list[Block]:
    """Mnℓo and Maℓo: F3 with Mne,lím = My."""
    m = v.r["Malo"]
    available = Step("Momento disponible", "Maℓo = φb·Mnℓo", f"{num(m['phi_b'])}·{num(m['Mnlo_kNm'])}", m["Malo_kNm"], "kN·m",
                     "H2 y H3 (pp. 71, 73)")
    if v.check["method"] == "EWM":
        return [_title(f"Maℓo: F3.1 con Fn = Fy, {BENDING[m['case']]}"), *([] if v.holes is None else _ignored_hole(m["effective"])),
                *_effective_moment(v, m["effective"], m["Fy_MPa"], "Mnℓo", m["Mnlo_kNm"]), table([available])]
    symbol, gross = ("Mnℓo", m["Mnlo_kNm"]) if v.holes is None else ("Mnℓ,bruta", m["Mnl_gross_kNm"])
    return [
        _title(f"Maℓo: F3 con Mne,lím = My, {BENDING[m['case']]}"), table([
            *_yielding(m), *_net_yielding(m), *_local_buckling(v, m["case"]),
            Step("Esbeltez local", "λℓ = √(My/Mcrℓ)", f"√({num(m['My_kNm'])}/{num(m['Mcrl_kNm'])})", m["lambda_l"], "–",
                 "Ec. F3.2-2 (p. 52)"),
            Step("Momento nominal", f"{symbol} = ks·My·(1 + 0.10·αs·λℓ²)/(1 + 0.55·βs·λℓ²) ≤ My3",
                 _local_moment(m["ks"], m["My_kNm"], m["alpha_s"], m["beta_s"], m["lambda_l"], m["My3_kNm"]), gross, "kN·m",
                 "Ec. F3.2-1 (p. 52)"),
            *([] if v.holes is None else _net_local_moment(m, m, m["My_kNm"], "My", m["alpha_s"], m["Mnlo_kNm"])),
            available])]


def h2(v: View) -> list[Block]:
    r = v.r
    m, s = num(r["M_Malo"]), num(r["V_Va"])
    out = [*_second_order(v), *_braced(v), _title("H2, flexión y cortante"), table([
        Step("Flexión", "M/Maℓo", f"{num(r['M_kNm'])}/{num(r['Malo']['Malo_kNm'])}", r["M_Malo"], "–", "H2 (p. 70)"),
        _component(v, r["shear_check"], "V/Va")]), *_verdict(v, {
            "Eq. H2-1": ("√((M/Maℓo)² + (V/Va)²) ≤ 1", f"√({m}² + {s}²)", "Ec. H2-1 (p. 70)")})]
    if r["shear_check"] == "shear_x":
        out.append(note("Análisis racional (A1.2.6(c), p. 2; decisión M6-3): la Ec. H2-1 se extiende a la flexión sobre y con cortante "
                         "en las alas, que G1 no cubre."))
    return out


def h3(v: View) -> list[Block]:
    r = v.r
    m = r["Malo"]
    return [*_second_order(v), *_braced(v), _title("H3, flexión y web crippling"), *_verdict(v, {
        "Eq. H3-1b": ("0.91·P/Pn + M/Mnℓo ≤ 1.33·φ", f"0.91·{num(r['Pw_kN'])}/{num(r['Pn_kN'])} + {num(r['M_kNm'])}/{num(m['Mnlo_kNm'])}",
                      "Ec. H3-1b (p. 71)"),
        "M ≤ Maℓo (H3, p. 71)": ("M ≤ Maℓo, en kN·m", num(r["M_kNm"]), "H3(a) (p. 71)")})]


def torsion(v: View) -> list[Block]:
    r = v.r
    second_order = ("B viene de la tabla de la plantilla: debe salir de un análisis con alabeo (B = E·Cw·θ″) e incluir los efectos de "
                    "segundo orden (H4, p. 73; M8-7).")
    out = [note(second_order), note("La plantilla declara que los esfuerzos cortantes de la torsión se comprobaron por separado: G8.2 "
                                      "está reservado (p. 68; M8-16). Esta memoria no los verifica.")]
    if "warning" in r:
        out.append({"kind": "alert", "text": Z_BIMOMENT})
    return [*out, _title("G8.1, bimomento de primera fluencia"), table([
        Step("Bimomento de fluencia" + ("" if v.holes is None else ": Cw y ωn de la sección neta (p. 68)"), "By = Fy·Cw/ωn,máx",
             f"{num(r['Fy_MPa'])}·{num(r['Cw_mm6'])}/{num(r['wn_max_mm2'])}/10⁹", r["By_kNm2"], "kN·m²", "Ec. G8.1-2 (p. 67)"),
        Step("Bimomento nominal", "Bn = By", num(r["By_kNm2"]), r["Bn_kNm2"], "kN·m²", "Ec. G8.1-1 (p. 67)")]),
        *_capacity(v, "Bn", r["phi_b"], r["Bn_kNm2"], "G8.1 (p. 67)")]


RATIOS = {"compression": "P/Pa", "tension": "T/Ta", "flexure_x": "Mx/Max", "flexure_y": "My/May", "torsion": "B/Ba"}


def _sum(v: View, title: str, equation: str, reference: str) -> list[Block]:
    """An interaction that adds the ratios of its components; with tension, also the yielding of the tension fiber (M8-17)."""
    ratios = v.r["component_ratios"]
    steps, labels = [_component(v, n, RATIOS[n]) for n in ratios], {}
    if "tension_yielding" in v.r:
        bending = [n for n in ("flexure_x", "flexure_y") if n in ratios]
        steps += _tension_fiber(v, bending)
        labels["H1.1-1 + B (M8-17)"] = (
            " + ".join(f"M{n[-1]}/M{n[-1]}at" for n in bending) + " + T/Ta + B/Ba ≤ 1",
            " + ".join(num(x) for x in (*(v.r["tension_yielding"][n]["ratio"] for n in bending), ratios["tension"], ratios["torsion"])),
            "Criterio M8-17")
    return [_title("Razones de cada componente"), table(steps), _title(title), *_verdict(v, labels | {
        equation: (" + ".join(RATIOS[n] for n in ratios) + " ≤ 1", " + ".join(num(x) for x in ratios.values()), reference)})]


def h4(v: View) -> list[Block]:
    return [*_second_order(v), *_sum(v, "H4, flexión y torsión", "Eq. H4-1", "Ec. H4-1 (p. 73)"),
            note("Límite 1.0: no se usa el aumento a 1.25 que la p. 74 permite (M8-9). Max y May incluyen el pandeo "
                  "lateral-torsional (M8-14).")]


def pmb(v: View) -> list[Block]:
    return [note("Criterio del proyecto, no de AISI S100-24 (M8-11): H1 no incluye el bimomento ni H4 la fuerza axial, así que ninguna "
                  "suma todos los esfuerzos longitudinales."),
            *_second_order(v), *_sum(v, "Axial, flexión y torsión", "P + M + B (M8-11)", "Criterio M8-11")]


DEVELOPMENTS = {
    "compression": compression, "tension": tension, "flexure_x": flexure, "flexure_y": flexure, "shear_y": shear_y, "shear_x": shear_x,
    "web_crippling": web_crippling, "interaction_H1": h1, "interaction_H2_web": h2, "interaction_H2_flanges": h2, "interaction_H3": h3,
    "torsion": torsion, "interaction_H4": h4, "interaction_PMB": pmb,
}


def average_properties(section: Mapping[str, Any], buckling: Mapping[str, Any]) -> list[Block]:
    """Properties of a member with web holes for global buckling: averages along the member (2.3.1, p. 2-4)."""
    data, gross, net = buckling["holes"], section["properties"], section["net"]
    avg = data["average"]
    s, lh = num(data["s_mm"]), num(data["Lh_mm"])
    rows = [("A", "A", "mm²", 9), ("Ix", "Ix", "mm⁴", 10), ("Iy", "Iy", "mm⁴", 11), ("Ixy", "Ixy", "mm⁴", 12), ("J", "J", "mm⁴", 13),
            ("j_asym", "j", "mm", 14), ("xo", "xo", "mm", 15)]
    if section["shape"] == "C_LIPPED":
        rows = [row for row in rows if row[0] != "Ixy"]
    else:
        rows = [row for row in rows if row[0] not in ("j_asym", "xo")]
    steps = [Step(f"{symbol} promedio", f"{symbol},prom = [{symbol}·(s − Lh) + {symbol},neta·Lh]/s",
                  f"({num(gross[key])}·({s} − {lh}) + {num(net[key])}·{lh})/{s}", avg[key], unit, f"Ec. 2.3.1-{n} (p. 2-4)")
             for key, symbol, unit, n in rows]
    steps.append(Step("Radio polar promedio", "ro,prom = √(Ix,prom/A,prom + Iy,prom/A,prom + xo,prom²)",
                      f"√({num(avg['Ix'])}/{num(avg['A'])} + {num(avg['Iy'])}/{num(avg['A'])} + {num(abs(avg['xo']))}²)", avg["ro"], "mm",
                      "Ec. 2.3.1-7 (p. 2-4)"))
    if "I2" in avg:
        steps.append(Step("Inercia principal menor promedio", "I2,prom", "", avg["I2"], "mm⁴", "2.3.1 (p. 2-4)"))
    single = [] if data["s_source"] == "input" else [
        note("Una sola perforación: s es la mitad de la menor longitud no arriostrada (2.3.1, p. 2-5).")]
    return [table(steps), *single, note("El alabeo usa Cw de la sección neta (2.3.1, p. 2-4). Las promedio entran solo en las cargas "
                                         "críticas globales y en Pe1 (M9-5, M9-10).")]


def _hole_limits(r: Mapping[str, Any]) -> list[Block]:
    """Limits of the provision for web holes that the check uses."""
    places = ((r.get("hole"), "G6 (p. 65)" if "point" in r else "G3 (p. 58)"), (r.get("E3", {}).get("hole"), "1.1.1 (p. 1-3)"),
              (r.get("F3", {}).get("hole"), "1.1.3 (p. 1-6)"))
    return [block for item, source in places if item for block in (
        _title(f"Límites de aplicación con perforaciones: {source}"),
        {"kind": "table", "headers": ["Variable", "Elemento", "Valor", "Mínimo", "Máximo"],
         "rows": [[*LIMITS[k], float(x["value"]), x.get("minimum"), x.get("limit")] for k, x in item["limits"].items()]})]


def limits(v: View) -> list[Block]:
    """Applicability of the check: Table B4.1-1 or the table of G5, and the limits for web holes."""
    r = v.r
    if "B4_1" in r:
        maxima = ewm_limits(r["lip_adequate"]) if "lip_adequate" in r else DSM_LIMITS
        rows = [[*LIMITS[k], float(x), maxima[k][0]] for k, x in r["B4_1"].items()]
        source = "Tabla B4.1-1 (pp. 25-26)"
    elif "limits" in r:
        g5 = {"h_t": wc.H_T_MAX, "N_t": wc.N_T_MAX, "N_h": wc.N_H_MAX, "R_t": float(r["coefficients"]["R_t_max"])}
        rows = [[*LIMITS[k], float(x), g5[k]] for k, x in r["limits"].items()]
        source = str(r["coefficients"]["source"]).replace("Table", "Tabla")
    else:
        return _hole_limits(r)
    return [_title(f"Límites de aplicación: {source}"),
            {"kind": "table", "headers": ["Variable", "Elemento", "Valor", "Máximo"], "rows": rows}, *_hole_limits(r)]
