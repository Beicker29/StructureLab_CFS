"""Utilidades compartidas de los oráculos: precisión, formato de números y escritura del JSON.

No contiene reglas normativas y no importa el paquete que se verifica.
Unidades coherentes N, mm, MPa (= N/mm²) y N·mm: ningún cálculo lleva factores de conversión.
"""

import json
from decimal import Decimal, getcontext, localcontext
from pathlib import Path

getcontext().prec = 50

PDF = "AISI S100-24, North American Specification for the Design of Cold-Formed Steel Structural Members, 2024 Edition"
UNITS = {"force": "N", "length": "mm", "stress": "MPa", "moment": "N·mm", "ratio": "1"}
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SIGNIFICANT_DIGITS = 20
GUARD_DIGITS = 15  # cifras extra en las series de pi, seno y coseno


def text(value: Decimal) -> str:
    """Número en notación decimal con 20 cifras significativas; los valores exactos salen sin ceros de relleno."""
    rounded = Decimal(f"{value:.{SIGNIFICANT_DIGITS - 1}e}")
    plain = f"{rounded:f}"
    if "." in plain:
        plain = plain.rstrip("0").rstrip(".")
    return "0" if plain == "-0" else plain


def pi() -> Decimal:
    """Número pi por la fórmula de Machin: pi = 16 arctan(1/5) - 4 arctan(1/239)."""

    def arctan_inverse(n):
        term = Decimal(1) / n
        total, k = term, 1
        while abs(term) > epsilon:
            term = -term / (n * n)
            k += 2
            total += term / k
        return total

    with localcontext() as context:
        context.prec += GUARD_DIGITS
        epsilon = Decimal(10) ** -context.prec
        value = 16 * arctan_inverse(5) - 4 * arctan_inverse(239)
    return +value


def sin_cos(degrees: Decimal):
    """Seno y coseno de un ángulo en grados, por sus series de Taylor."""
    with localcontext() as context:
        context.prec += GUARD_DIGITS
        epsilon = Decimal(10) ** -context.prec
        x = degrees * pi() / 180
        term, k = Decimal(1), 0
        sums = [Decimal(0), Decimal(0)]  # [coseno, seno]
        while abs(term) > epsilon:
            sums[k % 2] += term if k % 4 < 2 else -term
            k += 1
            term = term * x / k
    # Se redondea a prec decimales absolutos: cos(90°) = 0 y cos(60°) = 0.5 salen exactos.
    quantum = Decimal(1).scaleb(-(getcontext().prec - 1))
    return sums[1].quantize(quantum), sums[0].quantize(quantum)


def _serialize(value):
    if isinstance(value, Decimal):
        return text(value)
    if isinstance(value, dict):
        return {key: _serialize(item) for key, item in value.items()}
    return value


def case(case_id, provision, equations, pages, inputs, expected, note):
    """Un caso del fixture; `pages` son páginas impresas de la norma (cuerpo principal: índice del PDF = página + 44)."""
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
