"""Load cases from the tables that ETABS exports to Excel (decisions ET-1 to ET-5, docs/etabs.md).

Every load of the repository comes from ETABS (ET-1): a template is a member without forces plus the block
etabs = {forces, combinations, unique_names, positive_M2_compresses, analysis, bimoments}. Every row of every chosen combination of every
listed element is a case: all the stations, and Max and Min as two cases. Axes and signs (ET-2):

| ETABS | case | note |
| --- | --- | --- |
| P (tension positive) | Pu = −P | compression positive |
| M3 | Mux | sign irrelevant (C and Z symmetric about x) |
| M2 | Muy = ±M2 | + if a positive M2 compresses the lips of the C (positive_M2_compresses = "lips") |
| V2, V3 | Vuy, Vux | shear along the web and along the flanges |
| T | not used | warning: G8.1 and H4 use the bimoment, which ETABS does not give |

Cb (ET-3): unless the template declares flexure.Cb, each case gets Cb of Eq. 2.3.1-8 (p. 2-4) for the unbraced segment
holding its station: about x from the M3 diagram with segments of min(Ly, Lz), about y from the M2 diagram with
segments of min(Lx, Lz), counted from station 0. Combinations (ET-4): only Tipo Última, Usar Sí, Condicion Última;
other project conditions (construction, fire, overstrength) are skipped with a warning.
Bearing points (M5-1): the template declares in `web_crippling` where a load or reaction bears on the flange. Pw is |V2| at
the first and last stations of the element and the jump of V2 between its two rows at an interior station; its sign is
not used. Each row gives its own Pw: combination by combination, Max with Max and Min with Min, never crossed (M6-2).
Bimoments (M8-7): for a member that can twist, `bimoments` names a workbook of the user with the sheet Bimomentos and one row
per element, combination, step and station. Each value joins only the ETABS rows with those four keys; nothing is interpolated or
crossed, and a row without its value keeps Bu = None, which leaves its torsion checks INCOMPLETE (M8-13).
The ETABS reader only builds load cases; capacities are computed by the engine.
"""
import math
import re
import unicodedata
from pathlib import Path
from typing import Any

import openpyxl

from .codes.aisi_s100_24.appendix_2 import cb_moment_gradient
from .errors import ValidationError
from .models import BearingDemand, CaseDemand, MemberInput, SegmentCb, WebCripplingInput

SHEETS = ("Element Forces - Beams", "Element Forces - Columns", "Element Forces - Braces")
COLUMNS = ("Unique Name", "Output Case", "Case Type", "Step Type", "Station", "P", "V2", "V3", "T", "M2", "M3")
UNITS = {"Station": "m", "P": "kN", "V2": "kN", "V3": "kN", "T": "kN-m", "M2": "kN-m", "M3": "kN-m"}
OTHER_CONDITIONS = ("sobrerresistencia", "construccion", "incendio")   # conditions of other StructureLab repositories
BIMOMENT_SHEET = "Bimomentos"
BIMOMENT_COLUMNS = ("Unique Name", "Output Case", "Step Type", "Station (m)", "B (kN·m²)")
TOLERANCE = 1e-9
STATION_TOLERANCE = 1e-3    # m, between a declared bearing point and its ETABS station
FORCE_TOLERANCE = 1e-3      # kN, for the warnings on undeclared concentrated forces
LENGTH_TOLERANCE = 0.01      # elements of one member: their last stations within 1 %


def _plain(text: object) -> str:
    """Accents, case and spaces do not matter in the combinations workbook."""
    decomposed = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode()
    return " ".join(decomposed.split()).lower()


def _rows(path: Path, sheet: str | None = None,
          code: str = "ETABS_COMBINATIONS_INVALID") -> list[tuple[Any, ...]] | dict[str, list[tuple[Any, ...]]]:
    if not path.is_file():
        raise ValidationError(f"ETABS workbook not found: {path}", code="ETABS_FILE_MISSING", details={"path": str(path)})
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        if sheet is not None:
            if sheet not in book.sheetnames:
                raise ValidationError(f"the workbook needs the sheet {sheet}", code=code, details={"path": str(path)})
            return list(book[sheet].iter_rows(values_only=True))
        return {name: list(book[name].iter_rows(values_only=True)) for name in SHEETS if name in book.sheetnames}
    finally:
        book.close()


def _combinations(path: Path, warnings: list[str]) -> set[str]:
    """Sheet Combinaciones: the combinations with Tipo Última, Usar Sí and Condicion Última (ET-4)."""
    rows = _rows(path, "Combinaciones")
    assert isinstance(rows, list)
    headers = [_plain(h) for h in rows[0]] if rows else []
    missing = [h for h in ("combinacion", "tipo", "usar", "condicion") if h not in headers]
    if missing:
        raise ValidationError("the sheet Combinaciones needs Combinacion, Tipo, Usar and Condicion",
                              code="ETABS_COMBINATIONS_INVALID", details={"missing": missing})
    col = {h: headers.index(h) for h in ("combinacion", "tipo", "usar", "condicion")}
    chosen: set[str] = set()
    seen: set[str] = set()
    skipped: list[str] = []
    for number, row in enumerate(rows[1:], start=2):
        if row is None or row[col["combinacion"]] is None or not str(row[col["combinacion"]]).strip():
            continue
        name = str(row[col["combinacion"]]).strip()
        if name in seen:
            raise ValidationError(f"combination {name} repeats in the combinations workbook", code="ETABS_COMBINATIONS_INVALID",
                                  details={"row": number})
        seen.add(name)
        kind, use, condition = (_plain(row[col[h]]) for h in ("tipo", "usar", "condicion"))
        if kind not in ("ultima", "servicio") or use not in ("si", "no"):
            raise ValidationError("Tipo is Última or Servicio and Usar is Sí or No", code="ETABS_COMBINATIONS_INVALID",
                                  details={"row": number, "combination": name})
        if kind != "ultima" or use != "si":
            continue
        if condition == "ultima":
            chosen.add(name)
        elif condition in OTHER_CONDITIONS:
            skipped.append(name)
        else:
            raise ValidationError("Condicion of an ultimate combination is Última (or a condition of another StructureLab "
                                  "repository)", code="ETABS_COMBINATIONS_INVALID", details={"row": number, "combination": name})
    if skipped:
        warnings.append(f"Combinations with a Condicion that AISI S100-24 LRFD does not treat here are skipped: {', '.join(skipped)}.")
    if not chosen:
        raise ValidationError("the combinations workbook has no ultimate combination with Usar = Sí and Condicion Última",
                              code="ETABS_COMBINATIONS_INVALID")
    return chosen


def _force_rows(path: Path, unique_names: list[str]) -> list[dict[str, Any]]:
    """Rows of type Combination of the listed elements, from the sheets that have them, with the units checked."""
    sheets = _rows(path)
    assert isinstance(sheets, dict)
    if not sheets:
        raise ValidationError(f"the workbook has none of the tables {', '.join(SHEETS)}", code="ETABS_TABLE_INVALID",
                              details={"path": str(path)})
    found: list[dict[str, Any]] = []
    for sheet, table in sheets.items():
        if len(table) < 3:
            raise ValidationError(f"table {sheet} needs its header and units rows", code="ETABS_TABLE_INVALID")
        headers = [str(h).strip() if h is not None else "" for h in table[1]]
        units = table[2]
        missing = [c for c in COLUMNS if c not in headers]
        if missing:
            raise ValidationError(f"columns missing in table {sheet}", code="ETABS_TABLE_INVALID", details={"missing": missing})
        wrong = {c: units[headers.index(c)] for c, unit in UNITS.items() if str(units[headers.index(c)]).strip() != unit}
        if wrong:
            raise ValidationError("ETABS table units other than m, kN and kN-m", code="ETABS_TABLE_INVALID",
                                  details={"sheet": sheet, "units": wrong})
        for row in table[3:]:
            record = {c: row[headers.index(c)] for c in COLUMNS}
            record["Element"] = row[headers.index("Element")] if "Element" in headers else None
            if str(record["Unique Name"]).strip() in unique_names and str(record["Case Type"]).strip() == "Combination":
                found.append(record)
    return found


def _number(value: object) -> float:
    return float(value) if value not in (None, "") else 0.0   # type: ignore[arg-type]


def _moment_at(xs: list[float], ms: list[float], x: float) -> float:
    """|M| at x by linear interpolation between stations."""
    if x <= xs[0]:
        return abs(ms[0])
    for i in range(1, len(xs)):
        if x <= xs[i]:
            x0, x1 = xs[i - 1], xs[i]
            m = ms[i - 1] if x1 == x0 else ms[i - 1] + (ms[i] - ms[i - 1]) * (x - x0) / (x1 - x0)
            return abs(m)
    return abs(ms[-1])


def segment_cb(stations: list[float], moments: list[float], start: float, end: float, lb: float) -> SegmentCb | None:
    """Cb of Eq. 2.3.1-8 (p. 2-4) for the unbraced segment [start, end] (m) of a moment diagram given at stations.

    Mmax is the largest |M| at the stations inside the segment and at its ends; MA, MB and MC are |M| at its quarter
    points, interpolated linearly. None when the segment has no moment.
    """
    order = sorted(range(len(stations)), key=lambda i: stations[i])
    xs, ms = [stations[i] for i in order], [moments[i] for i in order]
    start, end = max(start, xs[0]), min(end, xs[-1])
    inside = [abs(m) for x, m in zip(xs, ms, strict=True) if start <= x <= end]
    m_max = max(inside + [_moment_at(xs, ms, start), _moment_at(xs, ms, end)])
    if m_max <= TOLERANCE:
        return None
    m_a, m_b, m_c = (_moment_at(xs, ms, start + f * (end - start)) for f in (0.25, 0.5, 0.75))
    return SegmentCb(Cb=cb_moment_gradient(m_max, m_a, m_b, m_c), Mmax=m_max, MA=m_a, MB=m_b, MC=m_c,
                     segment_start_m=start, segment_end_m=end, unbraced_length_m=lb)


def _unbraced_lengths_m(member: MemberInput) -> dict[str, float | None]:
    """Segment length for Cb (ET-3): the lengths in Mcre of each axis, min(Ly, Lz) about x and min(Lx, Lz) about y, in m."""
    lengths = member.lengths

    def smallest(*values: float | None) -> float | None:
        given = [v for v in values if v is not None]
        return min(given) / 1000 if given else None

    return {"x": smallest(lengths.Ly, lengths.Lz), "y": smallest(lengths.Lx, lengths.Lz)}


def _segment_cbs(rows: list[dict[str, Any]], column: str, lb: float | None) -> list[SegmentCb | None]:
    """Cb of each row for the moment of `column`, over the diagram of its element, combination and step."""
    if not lb:
        return [None] * len(rows)
    diagrams: dict[tuple[str, str, str], tuple[list[float], list[float]]] = {}
    for row in rows:
        stations, moments = diagrams.setdefault(_diagram_key(row), ([], []))
        stations.append(_number(row["Station"]))
        moments.append(_number(row[column]))
    cache: dict[tuple[tuple[str, str, str], int], SegmentCb | None] = {}
    out: list[SegmentCb | None] = []
    for row in rows:
        key = _diagram_key(row)
        stations, moments = diagrams[key]
        x, last = _number(row["Station"]), max(stations)
        k = min(math.floor(x / lb + 1e-12), math.floor((last - 1e-9) / lb)) if last > 0 else 0
        if (key, k) not in cache:
            cache[(key, k)] = segment_cb(stations, moments, k * lb, (k + 1) * lb, lb)
        out.append(cache[(key, k)])
    return out


def _diagram_key(row: dict[str, Any]) -> tuple[str, str, str]:
    return str(row["Unique Name"]).strip(), str(row["Output Case"]).strip(), str(row["Step Type"] or "").strip()


def _by_station(rows: list[dict[str, Any]]) -> dict[tuple[str, str, str], dict[float, list[dict[str, Any]]]]:
    """Rows of each element, combination and step grouped by station."""
    out: dict[tuple[str, str, str], dict[float, list[dict[str, Any]]]] = {}
    for row in rows:
        out.setdefault(_diagram_key(row), {}).setdefault(_number(row["Station"]), []).append(row)
    return out


def _concentrated_force(rows: list[dict[str, Any]], is_end: bool) -> tuple[float | None, str]:
    """Pw (kN) at one station of an element, combination and step, and how it was read (M5-1)."""
    values = [_number(r["V2"]) for r in rows]
    if is_end:
        return max(abs(v) for v in values), "|V2| at the end of the element"
    if len(values) < 2:                              # one row per sub-element, one at each side of the station
        return None, "the ETABS table has a single row at this interior station, so the jump of V2 is not known"
    return max(values) - min(values), "jump of V2 between the two rows at the station"


def _bearings(member: MemberInput, rows: list[dict[str, Any]], warnings: list[str]) -> list[BearingDemand | None]:
    """The bearing point and Pw of each row at a declared station (M5-1); warns of concentrated forces not declared (M5-2)."""
    points = member.web_crippling or []
    grouped = _by_station(rows)
    found: dict[tuple[tuple[str, str, str], float], BearingDemand] = {}
    undeclared: dict[float, float] = {}
    matched: dict[str, set[float]] = {}
    for key, stations in grouped.items():
        first, last = min(stations), max(stations)
        for x, at in stations.items():
            force, source = _concentrated_force(at, x in (first, last))
            point: WebCripplingInput | None = next((p for p in points if abs(p.x / 1000 - x) <= STATION_TOLERANCE), None)
            if point is not None:
                matched.setdefault(key[0], set()).add(point.x)
                found[(key, x)] = BearingDemand(point=point, Pw=force, source=source)
                continue
            force = force or 0.0
            if force > FORCE_TOLERANCE:
                undeclared[round(x, 3)] = max(force, undeclared.get(round(x, 3), 0.0))
    absent = {name: sorted({p.x for p in points} - matched.get(name, set())) for name in {k[0] for k in grouped}}
    if any(absent.values()):
        raise ValidationError("web_crippling declares points without an ETABS station", code="ETABS_STATION_MISSING",
                              details={"x_mm": {k: v for k, v in absent.items() if v}})
    if undeclared:
        text = ", ".join(f"x = {x:.3f} m ({force:.3f} kN)" for x, force in sorted(undeclared.items()))
        warnings.append(f"ETABS shows concentrated loads or reactions along the web that web_crippling does not declare: {text}. "
                        "Declare them if they bear on the flange (G1, p. 56).")
    return [found.get((_diagram_key(row), _number(row["Station"]))) for row in rows]


def _finite(value: object) -> float | None:
    """The number of a cell; None if it is not a finite number (a blank is not zero)."""
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _bimoment_table(path: Path) -> dict[tuple[str, str, str], list[tuple[float, float]]]:
    """Station (m) and B (kN·m²) of every row of the sheet Bimomentos by element, combination and step. A blank B counts as absent."""
    def invalid(message: str, **details: Any) -> ValidationError:
        return ValidationError(message, code="BIMOMENT_TABLE_INVALID", details=details)

    def key(text: object) -> str:
        return re.sub("[^a-z0-9]", "", _plain(text))

    rows = _rows(path, BIMOMENT_SHEET, code="BIMOMENT_TABLE_INVALID")
    assert isinstance(rows, list)
    headers = [key(h) for h in rows[0]] if rows else []
    missing = [c for c in BIMOMENT_COLUMNS if key(c) not in headers]
    if missing:
        raise invalid(f"the sheet {BIMOMENT_SHEET} needs the columns {', '.join(BIMOMENT_COLUMNS)}", missing=missing)
    col = {c: headers.index(key(c)) for c in BIMOMENT_COLUMNS}
    table: dict[tuple[str, str, str], list[tuple[float, float]]] = {}
    for number, row in enumerate(rows[1:], start=2):
        if all(v is None or not str(v).strip() for v in row):
            continue
        record = {c: row[i] for c, i in col.items()}
        name, station, value = _diagram_key(record), _finite(record["Station (m)"]), record["B (kN·m²)"]
        if not name[0] or not name[1] or station is None:
            raise invalid("a row of the bimoment table needs Unique Name, Output Case and Station", row=number)
        if value is None or not str(value).strip():
            continue
        bimoment = _finite(value)
        if bimoment is None:
            raise invalid("B is not a number", row=number)
        values = table.setdefault(name, [])
        if any(abs(station - x) <= STATION_TOLERANCE for x, _ in values):
            raise invalid("repeated element, combination, step and station in the bimoment table", row=number)
        values.append((station, bimoment))
    return table


def _bimoments(path: Path | None, rows: list[dict[str, Any]], warnings: list[str]) -> list[float | None]:
    """B of each ETABS row, or None (M8-7, M8-13). A value of an evaluated element and combination that joins no row is an error."""
    if path is None:
        return [None] * len(rows)
    table = _bimoment_table(path)
    used: set[tuple[tuple[str, str, str], float]] = set()
    out: list[float | None] = []
    for row in rows:
        key, x = _diagram_key(row), _number(row["Station"])
        found = min(table.get(key, []), key=lambda item: abs(item[0] - x), default=None)
        if found is None or abs(found[0] - x) > STATION_TOLERANCE:
            out.append(None)
            continue
        used.add((key, found[0]))
        out.append(found[1])
    evaluated = {_diagram_key(row)[:2] for row in rows}
    loose = [f"{key[0]} · {' '.join(k for k in key[1:] if k)} · x = {x:g} m" for key, values in table.items() for x, _ in values
             if key[:2] in evaluated and (key, x) not in used]
    if loose:
        raise ValidationError("bimoments that match no ETABS row of their element, combination, step and station",
                              code="BIMOMENT_ROW_UNMATCHED", details={"rows": loose})
    elements = {e for e, _ in evaluated}
    others = sorted({key[1] for key in table if key[0] in elements and key[:2] not in evaluated})
    if others:
        warnings.append(f"The bimoment table has combinations that are not evaluated: {', '.join(others)}.")
    absent = out.count(None)
    if absent:
        warnings.append(f"{absent} of {len(out)} ETABS rows have no bimoment in the table: their torsion checks are INCOMPLETE. "
                        "A null bimoment is written as 0 (M8-13).")
    return out


def _torsion_warning(member: MemberInput, rows: list[dict[str, Any]]) -> list[str]:
    """ETABS gives the torque T, which no check uses: H4 needs the bimoment and G8.2 is reserved."""
    torques = [t for row in rows if (t := abs(_number(row["T"]))) > TOLERANCE]
    if not torques:
        return []
    text = f"{len(torques)} ETABS rows carry torsion T (max |T| = {max(torques):.4f} kN·m), which no check uses: "
    if member.can_twist:
        return [text + "torsion enters with the bimoment, and its shear is the one the template declares as checked separately (M8-16)."]
    return [text + "the template does not state that the member can twist (flexure.twisting_prevented: false; M8-15)."]


def load_cases(member: MemberInput, folder: Path) -> tuple[list[CaseDemand], dict[str, Any]]:
    """The load cases of the member from its ETABS workbooks (paths relative to `folder`) and the import summary."""
    etabs = member.etabs
    assert etabs is not None, "execution.execute_template requires the etabs block"
    warnings: list[str] = []
    combinations = _combinations(folder / etabs.combinations, warnings)
    rows = _force_rows(folder / etabs.forces, etabs.unique_names)
    absent = [n for n in etabs.unique_names if not any(str(r["Unique Name"]).strip() == n for r in rows)]
    if absent:
        raise ValidationError("Unique Names without forces in the ETABS table", code="ETABS_ELEMENT_MISSING",
                              details={"unique_names": absent})
    in_table = {str(r["Output Case"]).strip() for r in rows}
    per_element = {n: {str(r["Output Case"]).strip() for r in rows if str(r["Unique Name"]).strip() == n}
                   for n in etabs.unique_names}
    partial = sorted(c for c in combinations & in_table if any(c not in found for found in per_element.values()))
    if partial:
        raise ValidationError("combinations that some of the declared Unique Names have and others do not",
                              code="ETABS_COMBINATION_MISSING", details={"combinations": partial})
    absent_combinations = combinations - in_table
    if absent_combinations:
        warnings.append(f"{len(absent_combinations)} chosen combinations have no rows of the declared Unique Names "
                        "(they belong to other members): skipped.")
    used = combinations & in_table
    if not used:
        raise ValidationError("no chosen combination has rows of the declared Unique Names", code="ETABS_COMBINATION_MISSING",
                              details={"unique_names": etabs.unique_names})
    ignored = sorted(in_table - combinations)
    if ignored:
        warnings.append(f"ETABS combinations not chosen (not Última with Usar Sí and Condicion Última): {', '.join(ignored)}.")
    lengths = {n: max(_number(r["Station"]) for r in rows if str(r["Unique Name"]).strip() == n) for n in etabs.unique_names}
    if max(lengths.values()) - min(lengths.values()) > LENGTH_TOLERANCE * max(lengths.values()):
        warnings.append("The declared Unique Names do not have the same length in ETABS (last station: "
                        + ", ".join(f"{n} = {v:.3f} m" for n, v in lengths.items())
                        + "); the analyst guarantees they make up one member with the same characteristics.")
    rows = [r for r in rows if str(r["Output Case"]).strip() in used]
    declared_cb = member.flexure is not None and member.flexure.Cb is not None      # a declared Cb rules (ET-3)
    lb = _unbraced_lengths_m(member)
    cb_x = [None] * len(rows) if declared_cb else _segment_cbs(rows, "M3", lb["x"])
    cb_y = [None] * len(rows) if declared_cb else _segment_cbs(rows, "M2", lb["y"])
    bearings = _bearings(member, rows, warnings)
    bimoments = _bimoments(folder / etabs.bimoments if etabs.bimoments else None, rows, warnings)
    m2_sign = -1.0 if etabs.positive_M2_compresses == "web" else 1.0
    cases: list[CaseDemand] = []
    names: set[str] = set()
    for row, cbx, cby, bearing, bimoment in zip(rows, cb_x, cb_y, bearings, bimoments, strict=True):
        step = str(row["Step Type"] or "").strip()
        step = "" if step == "None" else step
        piece = f" ({row['Element']})" if row["Element"] else ""      # a station shared by two sub-elements appears twice
        element, combination = str(row["Unique Name"]).strip(), str(row["Output Case"]).strip() + (f" {step}" if step else "")
        name = f"{element} · {combination} · x = {_number(row['Station']):.3f} m{piece}"
        if name in names:
            raise ValidationError(f"repeated row in the ETABS table: {name}", code="ETABS_TABLE_INVALID")
        names.add(name)
        cases.append(CaseDemand(name=name, element=element, combination=combination, station_m=_number(row["Station"]),
                                Pu=-_number(row["P"]), Mux=_number(row["M3"]), Muy=m2_sign * _number(row["M2"]),
                                Vuy=_number(row["V2"]), Vux=_number(row["V3"]), Bu=bimoment, Cb_x=cbx, Cb_y=cby, bearing=bearing))
    warnings += _torsion_warning(member, rows)
    envelopes = {str(r["Output Case"]).strip() for r in rows if str(r["Step Type"] or "").strip() in ("Max", "Min")}
    if envelopes:
        warnings.append(f"{len(envelopes)} combinations come as Max and Min envelopes: each row is checked with its own P, M and V, "
                        "never crossed (M6-2). ETABS envelopes each force on its own, so the values of one row may not be simultaneous.")
    summary = {"forces": etabs.forces, "combinations": etabs.combinations, "unique_names": etabs.unique_names,
               "positive_M2_compresses": etabs.positive_M2_compresses, "analysis": etabs.analysis, "bimoments": etabs.bimoments,
               "cases": len(cases),
               "Cb": "declared in flexure.Cb" if declared_cb else "Eq. 2.3.1-8 per unbraced segment (ET-3)",
               "bearing_points": _bearing_statement(member), "warnings": warnings}
    return cases, summary


def _bearing_statement(member: MemberInput) -> str:
    """What the template states about web crippling (M5-2)."""
    if member.web_crippling is None:
        return "not declared: web crippling is INCOMPLETE where V2 is not zero (M5-2)"
    if not member.web_crippling:
        return "declared []: no load or reaction bears on the unstiffened web; web crippling is not checked (M5-2)"
    return "declared at x = " + ", ".join(f"{p.x:g}" for p in member.web_crippling) + " mm (M5-1)"
