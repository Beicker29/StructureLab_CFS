"""Tables of effective properties of the AISI Manual 2013 (Fy = 55 ksi) against domain/effective_width.py.

Transcribed: Se of Tables II-1 (C with lips, p. II-6) and II-4 (Z with lips, p. II-12), Pn at f = Fy of Table III-1 (C, p. III-4).
Dimensions from Tables I-1 (pp. I-19, I-20) and I-4 (pp. I-32 to I-34); R = 0.1875 in, Z lips at 50 degrees. Page I-21, with the
dimensions of 7CS2.5, 6CS and 4CS, is missing in the scan: those sections are not used.
"""
from collections.abc import Callable

from tests.contrast import report
from tests.contrast.report import IN3, KIP, KSI, Example, Row

FY, R = 55.0, 0.1875
THICKNESSES = (0.105, 0.085, 0.070, 0.065, 0.059)
LIP_C = dict(zip(THICKNESSES, (0.885, 0.836, 0.800, 0.788, 0.773), strict=True))
LIP_Z = dict(zip(THICKNESSES, (0.990, 0.960, 0.930, 0.920, 0.910), strict=True))
LIP_Z_1_5 = {0.070: 0.680, 0.065: 0.670, 0.059: 0.660}        # 3.5ZS1.5

# (H, B) -> values in the order of THICKNESSES; the deep families stop at 0.070 or 0.065 in
SE_C = {
    (12, 4): (6.70, 4.79, 3.44), (12, 3.5): (6.51, 4.74, 3.42), (12, 2.5): (5.62, 4.22, 3.07), (10, 4): (5.19, 4.01, 2.87, 2.54),
    (10, 3.5): (5.04, 3.89, 2.86, 2.53), (10, 2.5): (4.66, 3.70, 2.78, 2.43), (10, 2): (4.02, 3.13, 2.47, 2.26),
    (9, 2.5): (4.02, 3.19, 2.47, 2.21, 1.89), (8, 4): (3.83, 2.95, 2.31, 2.03, 1.73), (8, 3.5): (3.72, 2.86, 2.26, 2.04, 1.74),
    (8, 2.5): (3.41, 2.71, 2.10, 1.91, 1.69), (8, 2): (3.00, 2.45, 2.03, 1.89, 1.70), (7, 4): (3.21, 2.46, 1.93, 1.76, 1.51),
}
PNO_C = {
    (12, 4): (64.4, 45.6, 33.3), (12, 3.5): (63.5, 44.9, 33.0), (12, 2.5): (62.0, 44.8, 31.8), (10, 4): (63.9, 45.3, 33.1, 29.4),
    (10, 3.5): (63.0, 44.7, 32.9, 29.3), (10, 2.5): (61.5, 44.6, 31.7, 28.0), (10, 2): (55.7, 41.6, 32.0, 29.0),
    (9, 2.5): (61.1, 44.4, 31.6, 28.0, 24.3), (8, 4): (63.1, 44.9, 32.9, 29.2, 25.0), (8, 3.5): (62.2, 44.3, 32.7, 29.1, 25.0),
    (8, 2.5): (60.7, 44.2, 31.4, 27.9, 24.2), (8, 2): (54.9, 41.2, 31.8, 28.8, 25.1), (7, 4): (62.5, 44.6, 32.7, 29.1, 24.9),
}
SE_Z = {
    (12, 3.25): (6.61, 4.84, 3.54), (12, 2.75): (6.16, 4.38, 3.28), (12, 2.25): (5.62, 4.35, 3.34),
    (10, 3.25): (5.13, 3.95, 2.97, 2.64, 2.28), (10, 2.75): (5.12, 3.87, 2.93, 2.61, 2.26), (10, 2.25): (4.53, 3.53, 2.73, 2.38, 2.08),
    (9, 2.25): (4.01, 3.27, 2.64, 2.36, 2.01), (8, 3.25): (3.79, 2.91, 2.33, 2.13, 1.83), (8, 2.75): (3.78, 2.84, 2.25, 2.07, 1.82),
    (8, 2.25): (3.41, 2.77, 2.25, 2.01, 1.80), (7, 2.25): (2.83, 2.31, 1.87, 1.67, 1.49), (6, 2.25): (2.30, 1.88, 1.52, 1.36, 1.21),
}
SE_Z_4 = {(4, 2.25): (0.892, 0.794, 0.708)}                  # t = 0.070, 0.065 and 0.059 in
SE_Z_3_5 = {(3.5, 1.5): (0.563, 0.525, 0.479)}

Dimensions = tuple[float, float, float, float]      # H, B, D, t
Values = list[tuple[str, Dimensions, float]]        # family, dimensions, Manual value


def _values(table: dict[tuple[float, float], tuple[float, ...]], letters: str, lips: dict[float, float]) -> Values:
    """Values of a table; each family starts at the first thickness of `lips`."""
    return [(f"{h:g}{letters}{b:g}", (h, b, lip, t), value) for (h, b), values in table.items()
            for (t, lip), value in zip(lips.items(), values, strict=False)]


def _se(shape: str, lip_angle: float) -> Callable[[Dimensions], float]:
    def compute(d: Dimensions) -> float:
        section = report.section(shape, *d, R, lip_angle)
        return report.flexure_effective(section, FY)["Sec_mm3"] / IN3
    return compute


def _pno(d: Dimensions) -> float:
    return report.compression_effective(report.section("C_LIPPED", *d, R), FY)["Ae_mm2"] * FY * KSI / KIP


def _rows(values: Values, compute: Callable[[Dimensions], float], label: str, unit: str, formulation: str) -> tuple[list[Row], str]:
    """One row per family, the section with the largest difference, and the summary of all of them."""
    families: dict[str, list[tuple[float, float, float, float]]] = {}
    for family, dimensions, book in values:
        repo = compute(dimensions)
        families.setdefault(family, []).append((abs(repo / book - 1), dimensions[3], book, repo))
    rows: list[Row] = []
    for family, results in families.items():
        _, t, book, repo = max(results)
        rows.append((f"{label}, {family} (peor de {len(results)}: t = {report.comma(t, 3)} in)", book, repo, unit, formulation))
    differences = [r[0] for results in families.values() for r in results]
    return rows, (f"{len(differences)} perfiles: diferencia media {report.comma(100 * sum(differences) / len(differences), 2)} %, "
                  f"máxima {report.comma(100 * max(differences), 2)} %")


def tables_c(formulation: str) -> Example:
    se, se_summary = _rows(_values(SE_C, "CS", LIP_C), _se("C_LIPPED", 90.0), "Se", "in³", formulation)
    pno, pno_summary = _rows(_values(PNO_C, "CS", LIP_C), _pno, "Pn a f = Fy", "kip", formulation)
    return ("Tablas II-1 y III-1, C con labio (pp. II-6 y III-4)", "Se a primera fluencia y Pn = Ae·Fy con Fy = 55 ksi. "
            f"Se, {se_summary}. Pn, {pno_summary}. Cada fila es el perfil de la familia con la mayor diferencia. La página I-21, con las "
            "dimensiones de 7CS2.5, 6CS y 4CS, falta en el PDF, así que esas familias no se contrastan.", se + pno)


def table_z(formulation: str) -> Example:
    thin = {t: LIP_Z[t] for t in THICKNESSES[2:]}
    values = _values(SE_Z, "ZS", LIP_Z) + _values(SE_Z_4, "ZS", thin) + _values(SE_Z_3_5, "ZS", LIP_Z_1_5)
    rows, summary = _rows(values, _se("Z_LIPPED", 50.0), "Se", "in³", formulation)
    return ("Tabla II-4, Z con labio a 50° (p. II-12)", f"Se a primera fluencia con Fy = 55 ksi. {summary}. Cada fila es el perfil de la "
            "familia con la mayor diferencia. En 6ZS2.25×065 la diferencia es redondeo: su Mnxo = 74,5 kip·in equivale a Se = 1,355 in³.",
            rows)
