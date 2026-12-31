"""Calculation report of one member as a list of blocks, which text.py and pdf.py draw (M6-5, decided by the user).

Content: the result, the data, the elastic critical loads, the full development of the most unfavourable case of each check,
the largest ratio of every combination, and the cases without a result with their reason. Everything is read from the result
of execution.execute_template; no capacity, critical load or ratio is computed here.
"""
from collections import Counter
from collections.abc import Mapping
from typing import Any, NamedTuple

from ..models import MemberInput
from .development import DEVELOPMENTS, Block, View, average_properties, limits, note
from .glossary import (
    BENDING,
    CHECKS,
    ELEMENTS,
    HALF_WAVELENGTHS,
    HOLE_SHAPES,
    LOAD_CASES,
    MODES,
    NO_DISTORTIONAL,
    SECTION_PROPERTIES,
    SHAPES,
    STATUS_TEXT,
    Z_BIMOMENT,
    num,
    reason,
    translate,
)

Result = Mapping[str, Any]
Key = tuple[str, str | None]                      # (check, method); the method is None where DSM and EWM share the check
WITHOUT_RESULT = ("INCOMPLETE", "OUT_OF_METHOD_SCOPE")


class Worst(NamedTuple):
    case: Mapping[str, Any]
    check: Mapping[str, Any]


def _h(level: int, text: str) -> Block:
    return {"kind": f"h{level}", "text": text}


def _table(headers: list[str], rows: list[list[Any]]) -> Block:
    return {"kind": "table", "headers": headers, "rows": rows}


def _name(key: Key) -> str:
    return CHECKS[key[0]][0] + (f" · {key[1]}" if key[1] else "")


def _worst(result: Result) -> dict[Key, Worst | None]:
    """The case with the largest ratio of each check and method, in the order of the chapters; None if none has a ratio."""
    found: dict[Key, Worst | None] = {}
    for case in result["cases"]:
        for check in case["checks"]:
            key = (check["check"], check["method"])
            best = found.setdefault(key, None)
            if check["ratio"] is not None and (best is None or check["ratio"] > best.check["ratio"]):
                found[key] = Worst(case, check)
    order = list(CHECKS)
    return dict(sorted(found.items(), key=lambda item: (order.index(item[0][0]), item[0][1] or "")))


def _failing(result: Result) -> int:
    return sum(check["status"] == "FAIL" for case in result["cases"] for check in case["checks"])


# --- title and result ----------------------------------------------------------------------------------------------------

def _section_name(section: Mapping[str, Any]) -> str:
    d = section["dimensions"]
    size = " × ".join(num(d[k]) for k in ("H", "B", "D", "t"))
    return section["name"] or f"{SHAPES[section['shape']]} {size} mm"


def _title(member: MemberInput, result: Result, source: str) -> Block:
    etabs, material, section = result["etabs"], result["material"], result["section"]
    names = ", ".join(etabs["unique_names"])
    declared = member.section.name or SHAPES.get(str(member.section.shape), str(member.section.shape))
    meta = [
        ("Plantilla", source), ("Norma", "AISI S100-24, LRFD"),
        ("Método", {"DSM": "Resistencia Directa (DSM)", "EWM": "Ancho Efectivo (EWM)", "both": "DSM y EWM"}[member.method]),
        ("Perfil", _section_name(section) if section else declared),
        ("Acero", f"{material['name']}: Fy = {num(material['Fy_MPa'])} MPa"
                  + (f", Fu = {num(material['Fu_MPa'])} MPa" if material["Fu_MPa"] else "")),
        ("Fuerzas de ETABS", etabs["forces"]), ("Combinaciones", etabs["combinations"]), ("Casos", str(etabs["cases"]))]
    plural = "Elementos" if len(etabs["unique_names"]) > 1 else "Elemento"
    return {"kind": "title", "member": f"{plural} {names}", "meta": meta, "status": result["status"], "ratio": result["ratio"]}


def _summary(result: Result, worst: Mapping[Key, Worst | None]) -> list[Block]:
    count: dict[Key, Counter[str]] = {key: Counter() for key in worst}
    for case in result["cases"]:
        for check in case["checks"]:
            count[(check["check"], check["method"])][check["status"]] += 1
    rows: list[list[Any]] = []
    for key, best in worst.items():
        n = count[key]
        rows.append([_name(key), "–" if best is None else f"{best.check['ratio']:.3f}", "–" if best is None else best.case["name"],
                     n["PASS"], n["FAIL"], sum(n[s] for s in WITHOUT_RESULT)])
    out = [_h(1, "1. Resultado")]
    failing = _failing(result)
    if failing and result["status"] != "FAIL":
        out.append({"kind": "alert", "text": f"{failing} comprobaciones NO CUMPLEN. El estado general es {STATUS_TEXT[result['status']]} "
                                             "porque además hay casos sin resultado."})
    if result["status"] == "INCOMPLETE":
        out.append({"kind": "alert", "text": "El miembro no está verificado: hay comprobaciones sin resultado (capítulo 6). Las razones "
                                             "son las de las comprobaciones calculadas."})
    return [*out, _table(["Comprobación", "Razón máx.", "Caso más desfavorable", "Cumplen", "No cumplen", "Sin resultado"], rows)]


# --- data ------------------------------------------------------------------------------------------------------------------

def _declared(member: MemberInput) -> list[tuple[str, str]]:
    """What the template states, with the names of its fields."""
    def text(value: Any, unit: str = "") -> str:
        return "no declarado" if value is None else f"{num(value)}{unit}"

    lengths, factors, etabs = member.lengths, member.factors, member.etabs
    flexure, tension = member.flexure, member.tension
    twisting = None if flexure is None else flexure.twisting_prevented
    lips = etabs.positive_M2_compresses if etabs else None
    analysis = etabs.analysis if etabs else None
    return [
        ("Longitudes Lx, Ly, Lz", ", ".join(text(v, " mm") for v in (lengths.Lx, lengths.Ly, lengths.Lz))),
        ("Factores Kx, Ky, Kt", ", ".join(num(v) for v in (factors.Kx, factors.Ky, factors.Kt))),
        ("Lm (distorsional)", text(member.buckling.Lm, " mm")),
        ("kφ del revestimiento", text(member.buckling.k_phi, " N·mm/mm/rad") if member.buckling.k_phi is not None else "no declarado: 0"),
        ("Cb", text(flexure.Cb) if flexure and flexure.Cb else "por tramo, con el diagrama de ETABS (Ec. 2.3.1-8)"),
        ("Torsión impedida", {None: "no declarado", True: "sí", False: "no"}[twisting]),
        *([("Cortante de la torsión, comprobado aparte", {None: "no declarado", True: "sí", False: "no"}[
            member.torsion.shear_checked if member.torsion else None]),
           ("Bimomentos", etabs.bimoments if etabs and etabs.bimoments else "no declarados")] if member.can_twist else []),
        ("Anet/Ag", text(tension.Anet_Ag if tension else None)), ("Perforaciones del alma", _holes_text(member)),
        ("M2 positivo comprime", {None: "no declarado", "lips": "los labios", "web": "el alma"}[lips]),
        ("Análisis de ETABS", {None: "no declarado", "second_order": "segundo orden, P-Δ y P-δ", "p_delta": "solo P-Δ"}[analysis])]


def _holes_text(member: MemberInput) -> str:
    holes = member.holes
    if holes is None:
        return "no declaradas: se calcula sin perforaciones"
    size = f"dh = {num(holes.dh)} mm" + ("" if holes.shape == "circular" else f", Lh = {num(holes.length)} mm")
    radius = "" if holes.corner_radius is None else f", radio de esquina {num(holes.corner_radius)} mm"
    place = "una sola" if holes.s is None else f"s = {num(holes.s)} mm entre centros"
    end = "no declarada" if holes.end_distance is None else f"{num(holes.end_distance)} mm"
    return f"{HOLE_SHAPES[holes.shape]}, {size}{radius}, centradas en el alma; {place}; distancia al extremo {end}"


def _bearing_blocks(member: MemberInput) -> list[Block]:
    if member.web_crippling is None:
        return [note("Puntos de apoyo sobre el ala: no declarados.")]
    if not member.web_crippling:
        return [note("Puntos de apoyo sobre el ala: la plantilla declara que no hay ninguno.")]
    rows: list[list[Any]] = [[p.x, p.N, LOAD_CASES[p.load_case], p.fastened, p.end_distance, *([p.hole_distance] if member.holes else [])]
                             for p in member.web_crippling]
    return [_h(3, "Puntos de apoyo sobre el ala"),
            _table(["x (mm)", "N (mm)", "Caso de carga", "Ala sujeta", "Distancia al extremo (mm)",
                    *(["Distancia a la perforación (mm)"] if member.holes else [])], rows)]


def _net_section(result: Result, hidden: tuple[str, ...]) -> list[Block]:
    """Net section at a web hole, and the average properties for global buckling."""
    section, buckling = result["section"], result["buckling"]
    if "net" not in section:
        return []
    net = section["net"]
    names = {"A": ("Área neta", "Aneta")}
    out = [_h(3, "Sección neta en la perforación, con espesor cero en su profundidad"),
           _table(["Propiedad", "Símbolo", "Valor", "Unidad"], [[*names.get(key, (name, f"{symbol},neta")), num(net[key]), unit]
                                                                 for key, symbol, unit, name in SECTION_PROPERTIES
                                                                 if key in net and key not in hidden])]
    if buckling and "holes" in buckling:
        out += [_h(3, "Propiedades promedio para el pandeo global"), *average_properties(section, buckling)]
    return out


def _data(member: MemberInput, result: Result) -> list[Block]:
    out = [_h(1, "2. Datos"), _h(2, "2.1 Plantilla"), {"kind": "kv", "items": _declared(member)}, *_bearing_blocks(member)]
    section, material = result["section"], result["material"]
    if section:
        d, e, p = section["dimensions"], section["elements"], section["properties"]
        hidden = ("Ixy",) if section["shape"] == "C_LIPPED" else ()       # zero by symmetry
        origin = "del catálogo Sections.xlsx" if section["source"] == "catalog" else "calculadas desde la geometría"
        out += [
            _h(2, "2.2 Sección"),
            _table(["H (mm)", "B (mm)", "D (mm)", "t (mm)", "R (mm)", "Ángulo del labio (°)", "h plano (mm)", "b plano (mm)",
                    "d plano (mm)"],
                   [[d["H"], d["B"], d["D"], d["t"], d["R"], d["lip_angle"], e["h"], e["b"], e["d"]]]),
            _h(3, f"Propiedades brutas, {origin}"),
            _table(["Propiedad", "Símbolo", "Valor", "Unidad"], [[name, symbol, num(p[key]), unit] for key, symbol, unit, name in
                                                                  SECTION_PROPERTIES if key in p and key not in hidden]),
            *_net_section(result, hidden)]
    out += [_h(2, "2.3 Acero"), {"kind": "kv", "items": [
        ("Norma y grado", f"{material['standard']}, {material['grade']}"), ("Fy", f"{num(material['Fy_MPa'])} MPa. {material['source']}"),
        ("Fu", "sin dato" if material["Fu_MPa"] is None else f"{num(material['Fu_MPa'])} MPa. {material['Fu_elongation_source']}")]}]
    return out


# --- elastic buckling --------------------------------------------------------------------------------------------------------

def _mode_row(case: str, mode: str, item: Mapping[str, Any]) -> list[Any]:
    name = {"global": "Global", "local": "Local", "distortional": "Distorsional"}[mode]
    axial = case == "compression"
    label = "Compresión" if axial else BENDING[case].capitalize()
    if "error" in item:
        by_case = item["error"]["details"].get("missing") == ["Cb"]
        return [label, name, "–", "–", "Depende del Cb de cada caso (capítulo 4)." if by_case else reason(item["error"])]
    if item.get("occurs") is False:
        return [label, name, "–", "–", NO_DISTORTIONAL]
    if "length_source" in item:
        length = (f"Lcrℓ = {num(item['Lcrl_mm'])} mm" if mode == "local"
                  else f"Lcrd = {num(item['Lcrd_mm'])} mm, Ld = {num(item['Ld_mm'])} mm")
        return [label, name, f"{num(item['value'])} {'kN' if axial else 'kN·m'}", num(item["stress_MPa"]),
                f"{length}; {HALF_WAVELENGTHS[item['length_source']]}"]
    if mode == "distortional" and "tr_mm" in item:
        detail = f"Lcrd = {num(item['Lcrd_mm'])} mm, Ld = {num(item['Ld_mm'])} mm, tr = {num(item['tr_mm'])} mm"
        return [label, name, f"{num(item['value'])} {'kN' if axial else 'kN·m'}", num(item["stress_MPa"]), detail]
    detail = {"global": lambda: MODES[item["mode"]] if axial else f"Cb = {num(item['Cb'])}",
              "local": lambda: f"{ELEMENTS[item['governing_element']]}, k = {num(item['elements'][item['governing_element']]['k'])}",
              "distortional": lambda: f"Lcrd = {num(item['Lcrd_mm'])} mm, Ld = {num(item['Ld_mm'])} mm"}[mode]()
    return [label, name, f"{num(item['value'])} {'kN' if axial else 'kN·m'}", num(item["stress_MPa"]), detail]


def _shear_at_hole(shear: Mapping[str, Any]) -> list[list[Any]]:
    item = shear.get("web_at_hole")
    if item is None:
        return []
    label = ["Cortante en la perforación", "Local"]
    if "error" in item:
        return [[*label, "–", "–", reason(item["error"])]]
    return [[*label, f"{num(item['value'])} kN", "–", f"kv = {num(item['kv'])}, αvh = {num(item['alpha_vh'])}"]]


def _mode_rows(case: str, mode: str, item: Mapping[str, Any]) -> list[list[Any]]:
    """The row of a mode; the local one of a member with web holes has another for the net section."""
    row = _mode_row(case, mode, item)
    if "net" not in item:
        return [row]
    net = _mode_row(case, mode, item["net"])
    return [[row[0], "Local, sección bruta", *row[2:]], [net[0], "Local, sección neta", *net[2:]]]


def _buckling(result: Result) -> list[Block]:
    b = result["buckling"]
    if b is None or "error" in b:
        return []
    cases = [c for c in ("compression", *BENDING) if c in b]
    finite_strip = "finite_strip" in b
    if result["section"]["shape"] != "C_LIPPED" and not finite_strip:
        cases = [c for c in cases if not c.startswith("flexure_y")]      # the Z about y is outside the scope (D8)
    rows = [row for c in cases for mode in ("global", "local", "distortional") for row in _mode_rows(c, mode, b[c][mode])]
    shear = b["shear"]
    rows += [["Cortante en el alma", "Local", f"{num(shear['web']['value'])} kN", "–", f"kv = {num(shear['web']['kv'])}"],
             *_shear_at_hole(shear),
             ["Cortante en un ala", "Local", f"{num(shear['one_flange']['value'])} kN", "–", f"kv = {num(shear['one_flange']['kv'])}"]]
    out = [_h(1, "3. Cargas críticas elásticas (Apéndice 2)"),
           _table(["Solicitación", "Pandeo", "Carga crítica", "Fcr (MPa)", "Detalle"], rows)]
    if finite_strip:
        out.append(note("Pandeo local y distorsional por franjas finitas (Apéndice 2, 2.2, p. 2-2), con las matrices de pyCUFSM y "
                         "extremos simplemente apoyados. El global y el cortante son analíticos (2.3)."))
        if b["k_phi"]["source"] != "input":
            out.append(note("kφ = 0: no se declaró rigidez rotacional del revestimiento."))
    elif b["k_phi"]["source"] != "input":
        out.append(note("kφ = 0 y β = 1.0 en el distorsional: valores conservadores que la norma permite (pp. 2-13 a 2-15)."))
    if any("D14" in b[c]["distortional"].get("Lm_source", "") for c in cases):
        out.append(note("Lm no se declaró: se toma Lm = Lcrd, el caso conservador (DC-12)."))
    if any("A2-1" in b[c]["distortional"].get("Lm_source", "") for c in cases):
        out.append(note("Aviso: el Lm declarado es menor que Lcrd y no se usa en el distorsional. Con rigidez rotacional continua "
                         "(kφ > 0), la norma define Lm = Lcrd (2.3.3, p. 2-14; decisión A2-1)."))
    return out


# --- development ---------------------------------------------------------------------------------------------------------------

def _forces(case: Mapping[str, Any]) -> Block:
    columns = {"Pu": "P (kN, + compresión)", "Mux": "Mx = M3 (kN·m)", "Muy": "My = M2 (kN·m)", "Vuy": "Vy = V2 (kN)", "Vux": "Vx = V3 (kN)",
               "Bu": "B (kN·m²)"}
    shown = {k: v for k in columns if (v := case["forces"][k]) is not None}
    return _table([columns[k] for k in shown], [[num(v) for v in shown.values()]])


def _development(member: MemberInput, result: Result, worst: Mapping[Key, Worst | None]) -> list[Block]:
    out = [_h(1, "4. Desarrollo del caso más desfavorable de cada comprobación")]
    number = 0
    for key, best in worst.items():
        number += 1
        out.append(_h(2, f"4.{number} {_name(key)}"))
        if best is None:
            out.append({"kind": "p", "text": "Ningún caso tiene resultado; los motivos están en el capítulo 6."})
            continue
        others = {c["check"]: c for c in best.case["checks"] if c["method"] in (key[1], None)}
        view = View(best.check, others, result["section"], result["buckling"], member.holes)
        out += [{"kind": "p", "text": f"Caso: {best.case['name']}"}, _forces(best.case), *limits(view), *DEVELOPMENTS[key[0]](view),
                {"kind": "p", "text": f"Demanda/capacidad = {best.check['ratio']:.3f}: {STATUS_TEXT[best.check['status']]}."}]
    return out


# --- combinations and cases without a result ------------------------------------------------------------------------------------

def _by_combination(result: Result) -> dict[tuple[str, str], list[Mapping[str, Any]]]:
    out: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for case in result["cases"]:
        out.setdefault((case["element"], case["combination"]), []).append(case)
    return out


def _combinations(result: Result) -> list[Block]:
    rows: list[list[Any]] = []
    for (element, combination), cases in _by_combination(result).items():
        found = [Worst(case, check) for case in cases for check in case["checks"] if check["ratio"] is not None]
        failing = sum(w.check["status"] == "FAIL" for w in found)
        missing = sum(case["status"] in WITHOUT_RESULT for case in cases)
        if found:
            best = max(found, key=lambda w: w.check["ratio"])
            where = [f"{best.check['ratio']:.3f}", _name((best.check["check"], best.check["method"])), f"{best.case['station_m']:.3f}"]
        else:
            where = ["–", "–", "–"]
        rows.append([element, combination, *where, failing, f"{missing} de {len(cases)}"])
    return [
        _h(1, "5. Razón máxima de cada combinación"),
        {"kind": "p", "text": "Cada fila de ETABS (combinación, Max o Min, y estación) se comprueba con sus propios valores; no se "
                              "combinan valores de filas distintas."},
        _table(["Elemento", "Combinación", "Razón máx.", "Comprobación", "x (m)", "No cumplen", "Casos sin resultado"], rows)]


def _missing_reason(check: Mapping[str, Any]) -> str:
    return " ".join(dict.fromkeys(reason(e) for e in check["errors"]))


def _without_result(result: Result) -> list[Block]:
    """The reasons, each with a letter, and the stations of every combination that has them."""
    reasons: dict[tuple[str, str], str] = {}                     # (status, text) -> letter
    checks: dict[str, set[Key]] = {}
    count: Counter[str] = Counter()
    where: dict[tuple[str, str], tuple[set[str], set[str], int]] = {}
    for case in result["cases"]:
        letters = set()
        for check in case["checks"]:
            if check["status"] in WITHOUT_RESULT:
                letter = reasons.setdefault((check["status"], _missing_reason(check)), f"R{len(reasons) + 1}")
                checks.setdefault(letter, set()).add((check["check"], check["method"]))
                letters.add(letter)
        count.update(letters)
        if letters:
            stations, found, n = where.get((case["element"], case["combination"]), (set(), set(), 0))
            where[(case["element"], case["combination"])] = (stations | {f"{case['station_m']:.3f}"}, found | letters, n + 1)
    out = [_h(1, "6. Casos sin resultado")]
    if not reasons:
        return [*out, {"kind": "p", "text": "Ninguno: todas las comprobaciones que exigen las cargas tienen resultado."}]
    order = list(checks)
    names = {letter: ", ".join(_name(k) for k in sorted(keys, key=lambda k: (list(CHECKS).index(k[0]), k[1] or "")))
             for letter, keys in checks.items()}
    totals = {pair: {f"{c['station_m']:.3f}" for c in cases} for pair, cases in _by_combination(result).items()}
    return [
        *out, _h(2, "6.1 Motivos"),
        _table(["Id", "Comprobación", "Estado", "Casos", "Motivo"],
               [[letter, names[letter], STATUS_TEXT[status], count[letter], text] for (status, text), letter in reasons.items()]),
        _h(2, "6.2 Casos por combinación"),
        _table(["Elemento", "Combinación", "Casos", "Estaciones x (m)", "Motivos"],
               [[element, combination, n, "todas" if stations == totals[(element, combination)] else ", ".join(sorted(stations, key=float)),
                 ", ".join(sorted(found, key=order.index))] for (element, combination), (stations, found, n) in where.items()])]


def _notices(member: MemberInput, result: Result) -> list[Block]:
    holes = ("La plantilla no declara perforaciones del alma (holes): compresión, flexión, cortante, torsión y web crippling se calculan "
             "con el alma llena.") if member.holes is None else (
        "Perforaciones: una línea de perforaciones iguales, centradas en el alma y sin rigidizar (M9-2). La plantilla no dice dónde está "
        "cada una, así que se supone que puede haber una en cualquier estación (M9-3).")
    return [
        _h(1, "7. Advertencias y alcance"), *(note(translate(w)) for w in result["etabs"]["warnings"]),
        *([note(Z_BIMOMENT)] if any("warning" in c["result"] for case in result["cases"] for c in case["checks"]
                                     if c["check"] == "torsion") else []),
        note(holes), note("La memoria no considera la resistencia de las conexiones."),
        note("El programa está pendiente de validación con un oráculo independiente (DC-10): estos resultados no reemplazan la revisión "
              "del ingeniero responsable.")]


def report_blocks(member: MemberInput, result: Result, source: str) -> list[Block]:
    """The report of the JSON-ready result of one template. `source`: name of the template."""
    worst = _worst(result)
    return [_title(member, result, source), *_summary(result, worst), *_data(member, result), *_buckling(result),
            *_development(member, result, worst), *_combinations(result), *_without_result(result), *_notices(member, result)]
