# Arquitectura

Las capas repiten las de StructureLab_HFS y añaden dos propias del acero formado en frío:
`sections/` lee las propiedades brutas del catálogo `data/Sections.xlsx` y calcula desde la
geometría las que faltan, o todas si la sección no está en el catálogo (DC-7), y `buckling/` produce
las cargas críticas elásticas (global, local, distorsional) que DSM y EWM consumen.

Marcado: **[M0]** existe hoy; el resto entra en el hito indicado.

```text
src/cfs_design/
├── models.py              [M0] entrada (CfsCase, MemberInput) y resultado (DesignResult)
├── errors.py              [M0] errores estructurados
├── materials.py           [M0] catálogo data/Materiales.xlsx (Fy, Fu, grupo de alargamiento)
├── workbooks.py           lectura común de los libros de Excel de data/
├── engine.py              [M0] una comprobación por demanda → PASS / FAIL / INCOMPLETE
├── etabs.py               casos de carga desde las tablas de ETABS (DC-13); Cb por tramo (Ec. 2.3.1-8)
├── execution.py           [M0] plantilla → casos de ETABS → motor (CLI y web)
├── run.py                 [M0] CLI: JSON a stdout; archivos solo con --output, --report y --pdf
├── data/                  [M0] Materiales.xlsx; Sections.xlsx (dimensiones y propiedades, C y Z)
├── sections/              [M1] resolve_section (catálogo o geometría), catalog, geometry,
│                               thin_walled, elements  ·  [M7] effective (sección sin las franjas no efectivas)
├── codes/aisi_s100_24/    fórmulas puras con id de ecuación y φ
│   ├── appendix_1.py      [M2] coeficientes k de placa  ·  [M7] anchos efectivos 1.1, 1.1.2, 1.2 y 1.3
│   ├── appendix_2.py      [M2] Pcre/Mcre, Fcr local, Tabla 2.3.3-1, distorsional  ·  [M5] Vcr 2.3.4
│   ├── compression.py     [M3] E2, E3.2, E4  ·  [M7] E3.1
│   ├── flexure.py         [M4] F2.2, F3.2, F4  ·  [M7] F2.1, F3.1
│   ├── tension.py         [M5] D2, D3
│   ├── shear.py           [M5] G2.1, G2.3
│   ├── web_crippling.py   [M5] G5 con las Tablas G5-2 y G5-3
│   ├── interaction.py     [M6] H1, H2, H3  ·  [M8b] H4
│   ├── stability.py       [M6] B1, Pe1 y τb de C1
│   └── torsion.py         [M8b] G8.1 (G8.2 está reservado en la norma)
├── buckling/              [M2] member_buckling, analytical.py  ·  [M8a] fsm.py (extra [fsm])
├── domain/                [M3] DesignContext, compression, applicability (B4.1-1), coverage
│                               ·  [M4] flexure  ·  [M5] tension, shear, web_crippling
│                               ·  [M6] stability (momentos requeridos), interaction
│                               ·  [M7] effective_width (Ae, Sec, Set y eje neutro)
│                               ·  [M9] holes (límites de las perforaciones)
│                               ·  evaluation (partes comunes: carga crítica, límite λ ≤ 5, PASS / FAIL)
└── reporting/             [M6] document, development, text, pdf (extra [pdf]), glossary (nunca recalcula)
```

## Flujo

1. `execution.execute_template` valida la plantilla y `etabs.load_cases` lee sus casos de ETABS (DC-13);
   `engine.run_member(member, cases)` resuelve el material del catálogo.
2. [M1] `sections/` toma del catálogo las propiedades brutas y `t_design_mm`, o las calcula
   desde la geometría si la sección no está en el catálogo, y calcula anchos planos, ejes
   principales, Sy en ambas fibras y Zx, Zy. Reporta el origen (`catalog` o `geometry`).
3. [M3] `domain/applicability.py` comprueba la Tabla B4.1-1 para el método pedido; fuera de
   límites → `INCOMPLETE` con la variable y el límite.
4. [M2] `buckling/` obtiene Pcre/Mcre, Pcrl/Mcrl y Pcrd/Mcrd.
5. `domain/<capítulo>.py` convierte cada carga crítica en resistencia nominal con
   `codes/aisi_s100_24/`, conserva todos los modos y aplica φ al menor.
6. `domain/coverage.py` enumera desde el texto normativo los estados límite obligatorios; si
   falta alguno, el estado es `INCOMPLETE`; si no, `PASS` o `FAIL` según demanda / capacidad.

Hoy (M9) la sección se resuelve, las cargas críticas elásticas se reportan en `buckling`, el
material se valida contra A3.1.1 y la compresión (M3) y la flexión (M4) se calculan por DSM y por EWM (M7; flexión sobre y, solo DSM). Tracción, cortante y web
crippling (M5) dan una sola comprobación, común a DSM y EWM. La interacción (H1, H2 y H3, M6) corre después y usa las comprobaciones del mismo caso. Un miembro que puede girar lleva además la torsión (G8.1), H4 y el
criterio propio P + M + B, con los bimomentos de una tabla del usuario (M8b). Con el bloque `holes` (M9), la sección lleva además su sección neta (`net`)
y cada capítulo añade sus ecuaciones para miembros con perforaciones; sin él, nada cambia. Si la sección queda
bloqueada (sin `t_design_mm` o con una forma fuera de DC-9), todas las comprobaciones quedan
`INCOMPLETE` con ese motivo.

## Responsabilidades (una fuente de verdad por concepto)

| Concepto | Propietario |
| --- | --- |
| Ecuaciones y φ de cada capítulo | `codes/aisi_s100_24/<capítulo>.py` |
| Propiedades de pared delgada | `sections/thin_walled.py` (geometría en `sections/geometry.py`) |
| Catálogo de perfiles | `sections/catalog.py` + `data/Sections.xlsx` |
| Anchos planos y relaciones de B4.1-1 | `sections/elements.py` |
| Sección efectiva (EWM) | `domain/effective_width.py` + `sections/effective.py` (fórmulas en `codes/aisi_s100_24/appendix_1.py`) |
| Cargas críticas elásticas | `buckling/`: `analytical.py` y, para local y distorsional con `source: fsm`, `fsm.py` (fórmulas en `codes/aisi_s100_24/appendix_2.py`) |
| Límites de las perforaciones del alma | `domain/holes.py` |
| Si DSM o EWM aplican al miembro | `domain/applicability.py` |
| Estados límite obligatorios | `domain/coverage.py` |
| Fy, Fu y grupo de alargamiento | `materials.py` + `data/Materiales.xlsx` |
| Qué capítulo cubre cada demanda | `engine.py` (`DEMAND_CHAPTERS`) |
| Casos de carga, ejes y signos de ETABS, Cb por tramo, Pw en los puntos de apoyo | `etabs.py` |
| Lectura de los Excel de `data/` | `workbooks.py` |
| Carga crítica, límite λ ≤ 5, errores por estado límite y PASS / FAIL de una comprobación | `domain/evaluation.py` |
| Estado global del caso y del miembro | `engine.py` |
| Presentación (memoria en texto y PDF) | `reporting/`; los valores intermedios los da el motor |

Ninguna interfaz (CLI, futura web) calcula capacidades: todas llaman a `engine`.

## Cómo añadir o modificar una disposición

1. Leer la sección en el PDF de S100-24; anotar edición, ecuación, página, condiciones y
   unidades. Distinguir Specification, User Note y Commentary.
2. Escribir los casos en el oráculo independiente (`tests/oracles/<capítulo>.py`), en otra
   sesión o con el subagente `revisor-normativo`.
3. Añadir la fórmula como función pura en `codes/aisi_s100_24/<capítulo>.py`, devolviendo el
   identificador de ecuación. Una función por formulación.
4. Seleccionarla en `domain/<capítulo>.py` (forma, método, datos requeridos). Si faltan datos
   o una decisión, bloquear con error estructurado.
5. Si cambia qué es obligatorio, actualizar `domain/coverage.py` desde el texto normativo, no
   desde la selección.
6. Regenerar `tests/fixtures/<capítulo>/reference.json`, correr la verificación completa y
   actualizar `docs/chapter-<x>.md`.
