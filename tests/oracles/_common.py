"""Utilidades compartidas de los oráculos: precisión, formato de números y escritura del JSON.

No contiene reglas normativas y no importa el paquete que se verifica.
Unidades coherentes N, mm, MPa (= N/mm²) y N·mm: ningún cálculo lleva factores de conversión.
"""

import json
from decimal import Decimal, getcontext
from pathlib import Path

getcontext().prec = 50

PDF = "AISI S100-24, North American Specification for the Design of Cold-Formed Steel Structural Members, 2024 Edition"
UNITS = {"force": "N", "length": "mm", "stress": "MPa", "moment": "N·mm", "ratio": "1"}
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SIGNIFICANT_DIGITS = 20


def text(value: Decimal) -> str:
    """Número en notación decimal con 20 cifras significativas; los valores exactos salen sin ceros de relleno."""
    rounded = Decimal(f"{value:.{SIGNIFICANT_DIGITS - 1}e}")
    plain = f"{rounded:f}"
    if "." in plain:
        plain = plain.rstrip("0").rstrip(".")
    return "0" if plain == "-0" else plain


def _serialize(value):
    if isinstance(value, Decimal):
        return text(value)
    if isinstance(value, dict):
        return {key: _serialize(item) for key, item in value.items()}
    return value


def case(case_id, provision, equations, pages, inputs, expected, note):
    """Un caso del fixture; `pages` son páginas impresas de la norma (índice del PDF = página + 44)."""
    return {
        "id": case_id,
        "provision": provision,
        "equations": equations,
        "pages": pages,
        "inputs": _serialize(inputs),
        "expected": _serialize(expected),
        "note": note,
    }


def write_reference(name, sections, cases):
    """Escribe tests/fixtures/<name>/reference.json con salida determinista (UTF-8, LF, indent=2)."""
    ids = [item["id"] for item in cases]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{name}: identificadores de caso repetidos")
    payload = {"source": f"{PDF}. {sections}. Solo LRFD.", "units": UNITS, "cases": cases}
    target = FIXTURES / name / "reference.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    target.write_bytes(content.encode("utf-8"))
    print(f"{name}: {len(cases)} casos")
