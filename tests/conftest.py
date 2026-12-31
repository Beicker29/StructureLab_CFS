import dataclasses
from pathlib import Path

import openpyxl
import pytest

from cfs_design import engine
from cfs_design.etabs import BIMOMENT_COLUMNS
from cfs_design.execution import parse_member
from cfs_design.models import CaseDemand

ROOT = Path(__file__).resolve().parents[1]
TEST_DOUBLE = "TEST DOUBLE: invented values, not transcribed from any ASTM standard"
DEFAULT_CASES = [{"name": "c1", "Pu": 18.0, "Mux": 2.1}]
FORCE_HEADERS = ("Story", "Beam", "Unique Name", "Output Case", "Case Type", "Step Type", "Station", "P", "V2", "V3", "T",
                 "M2", "M3", "Element", "Elem Station", "Location")
FORCE_UNITS = (None, None, None, None, None, None, "m", "kN", "kN", "kN", "kN-m", "kN-m", "kN-m", None, "m", None)


def execute_payload(payload: dict) -> dict:
    """Run the engine on cases written in the test (`cases`, default DEFAULT_CASES).

    The public input reads its cases from the ETABS workbooks (ET-1, tests/test_etabs.py); the calculation tests feed
    the engine directly so that each one states its own demand.
    """
    data = dict(payload)
    cases = [CaseDemand(**c) for c in data.pop("cases", DEFAULT_CASES)]
    return engine.run_member(parse_member(data), cases).model_dump(mode="json")


def write_forces(path: Path, rows: list[dict], *, sheet: str = "Element Forces - Beams", units: tuple = FORCE_UNITS) -> Path:
    """A synthetic ETABS Element Forces workbook: title row, headers, units and one row per dict (missing forces are 0)."""
    book = openpyxl.Workbook()
    ws = book.active
    ws.title = sheet
    ws.append((f"TABLE:  {sheet}",))
    ws.append(FORCE_HEADERS)
    ws.append(units)
    for r in rows:
        ws.append(("Sintético", "B1", r.get("un", "9001"), r["case"], r.get("type", "Combination"), r.get("step"),
                   r["x"], r.get("P", 0.0), r.get("V2", 0.0), r.get("V3", 0.0), r.get("T", 0.0), r.get("M2", 0.0),
                   r.get("M3", 0.0), r.get("element"), r["x"], None))
    book.save(path)
    return path


def write_combinations(path: Path, rows: list[tuple]) -> Path:
    """Sheet Combinaciones: (Combinacion, Tipo, Usar, Condicion) per row."""
    book = openpyxl.Workbook()
    ws = book.active
    ws.title = "Combinaciones"
    ws.append(("Combinacion", "Tipo", "Usar", "Condicion"))
    for r in rows:
        ws.append(r)
    book.save(path)
    return path


def write_bimoments(path: Path, rows: list[tuple], *, sheet: str = "Bimomentos", headers: tuple = BIMOMENT_COLUMNS) -> Path:
    """Sheet Bimomentos: (Unique Name, Output Case, Step Type, Station, B) per row (M8-7)."""
    book = openpyxl.Workbook()
    ws = book.active
    ws.title = sheet
    ws.append(headers)
    for r in rows:
        ws.append(r)
    book.save(path)
    return path


@pytest.fixture
def validated_material(monkeypatch):
    """Catalog material with invented Fu and elongation so that the engine tests do not depend on Materiales.xlsx (D15)."""
    real = engine.get_material

    def fake(name: str):
        m = real(name)
        return dataclasses.replace(m, Fu=1.3 * m.Fy, elongation_pct=20.0, elongation_gage_mm=50, fu_elongation_source=TEST_DOUBLE)

    monkeypatch.setattr(engine, "get_material", fake)


@pytest.fixture
def member_payload() -> dict:
    """A member template; its `etabs` workbooks exist only where a test writes them (etabs_template)."""
    return {
        "section": {"shape": "C_LIPPED", "H": 203.2, "B": 63.5, "D": 15.9, "t": 1.519, "R": 3.2},
        "material": "ASTM A653 SS Grade 50 Class 1",
        "lengths": {"Lx": 3000, "Ly": 1000, "Lz": 1000},
        "etabs": {"forces": "forces.xlsx", "combinations": "combinations.xlsx", "unique_names": ["9001"],
                  "positive_M2_compresses": "lips"},
    }


@pytest.fixture
def etabs_template(tmp_path, member_payload) -> tuple[dict, Path]:
    """member_payload with synthetic workbooks in tmp_path: element 9001, one ultimate combination, three stations."""
    write_combinations(tmp_path / "combinations.xlsx", [("U1", "Última", "Sí", "Última")])
    write_forces(tmp_path / "forces.xlsx", [{"case": "U1", "x": x, "P": -18.0, "M3": m} for x, m in
                                            ((0.0, 0.0), (0.5, 2.1), (1.0, 0.0))])
    return member_payload, tmp_path
