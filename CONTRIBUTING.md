# Pruebas y validación

```powershell
python -m pip install -e ".[dev]"
python -m ruff check .
python -m mypy
python -m pytest -q
python -m build            # opcional: comprueba el empaquetado
```

La CI (`.github/workflows/ci.yml`) ejecuta lo mismo en Windows y Ubuntu con Python 3.12,
vuelve a correr los oráculos exigiendo que `tests/fixtures` no cambie, y ejecuta la wheel
instalada fuera del repositorio.

## Suite

| Archivo | Garantía |
| --- | --- |
| `tests/test_inputs.py` | Rechazo de entradas inválidas o incompletas |
| `tests/test_materials.py` | Catálogo de aceros contra la Tabla A3.1.1-1 de S100-24; condiciones de A3.1.1; todo el catálogo cumple A3.1.1 con fuente citada; Fu faltante no se supone |
| `tests/test_engine.py` | Cada demanda va a su capítulo y método; precedencia de estados; material o sección bloqueados |
| `tests/test_design_examples.py` | Los informes de contraste (Yu 2019, Manual AISI 2013) y la comparación DSM–EWM coinciden con lo que calcula el código hoy |
| `tests/test_compression.py` | Capítulo E por DSM: ecuaciones a mano (forma 2024), capacidad φcPn, Tabla B4.1-1, λ > 5, `both` y bloqueos (con doble de prueba del material) |
| `tests/test_flexure.py` | Capítulo F por DSM: ecuaciones a mano (forma 2024: Mp, ks, αs, βs, My3), capacidad φbMn, signo de Muy, filas de la Tabla B4.1-1 por estado de esfuerzo, λ > 5, condición del capítulo F y bloqueos |
| `tests/test_effective_width.py` | Apéndice 1, E3.1, F2.1 y F3.1: ecuaciones a mano, sección efectiva contra una integración por franjas, equilibrio del eje neutro, estados y decisiones M7-1 a M7-5 |
| `tests/test_oracles.py` | El código coincide (10⁻¹²) con los valores congelados de los oráculos independientes: capítulos D a H, B1 de C1.2.1.1, Apéndices 1 y 2, propiedades de sección y perforaciones. Las diferencias van, valor por valor, declaradas con su motivo en `DIFFERENCES` (fallo esperado, estricto) y lo que el código no cubre, en `NOT_IMPLEMENTED`; nunca se cambia el valor de referencia |
| `tests/test_tension.py` | Capítulo D: D2 y D3 a mano, área neta declarada o `INCOMPLETE`, una sola comprobación para DSM y EWM |
| `tests/test_shear.py` | G2.1 y G2.3 a mano, φ de 2.3.4 como mínimo de kv, V2 y V3 (análisis racional, φ = 0,80), h/t ≤ 200 |
| `tests/test_torsion.py` | ωn,máx contra Yu (2019), el Commentary y un muestreo de la línea media; G8.1, H4 y el criterio P + M + B; tabla de bimomentos, bloqueos y advertencias |
| `tests/test_holes.py` | Perforaciones: entrada, sección neta a mano, decisiones M9-4 a M9-11, límites, bloqueos y los ejemplos II-14 del Manual y 4.11 de Yu por franjas finitas |
| `tests/test_web_crippling.py` | Tablas G5-2 y G5-3 contra una segunda transcripción, Pn a mano en las 16 filas, voladizo y tope de IOF, límites y declaración de los puntos |
| `tests/test_buckling.py` | Apéndice 2.3: identidades de la transcripción (Tabla 2.3.3-1 Z(90°) = C, ecuaciones no fusionadas), casos límite, selección del modo y bloqueos |
| `tests/test_fsm.py` | Franjas finitas: 11 curvas congeladas de MATLAB CUFSM y pyCUFSM, valores de la Guía DSM, del Commentary, del Manual y de Yu, base restringida contra la solución clásica, semiondas, kφ, Lm y bloqueos |
| `tests/test_sections.py` | Motor geométrico contra las 125 filas de `Sections.xlsx` (±0,5 %), control en forma cerrada (C de esquinas rectas), origen `catalog`/`geometry` y bloqueos |
| `tests/test_etabs.py` | Importación de ETABS con Excel sintéticos: ejes y signos, un caso por fila, Cb por tramo (Ec. 2.3.1-8 a mano), filtro de combinaciones, advertencias y errores, Cb del caso en Mcre, Pw en extremos, saltos y envolventes |
| `tests/test_reporting.py` | Memoria: cada sustitución da el valor del motor, páginas citadas iguales a las de `codes/`, un solo caso desarrollado por comprobación, razón por combinación sin cruzar, motivos de los casos sin resultado, mensajes traducidos, texto y PDF |
| `tests/test_interfaces.py` | CLI sin escritura por defecto, `--output`, `--report` y `--pdf`, errores con código 2, plantilla sin `etabs`; los ejemplos de cada forma corren sobre `examples/etabs` |

## Oráculo independiente

Desde M1, cada capítulo tiene `tests/oracles/<nombre>.py`, escrito directamente desde
S100-24, en Decimal, **sin importar `cfs_design`** y en una sesión distinta de la que escribe
la implementación. Las pruebas consumen el resultado congelado
`tests/fixtures/<nombre>/reference.json`. Para añadir un caso, editar el oráculo,
regenerarlo (`python tests/oracles/<nombre>.py`) y revisar el diff: un valor de referencia
solo cambia por una razón normativa documentada, nunca para que pase el software.

## Contraste externo

Ejemplos resueltos de Yu, LaBoube y Chen, *Cold-Formed Steel Design*, 5.ª ed. (2019; sigue S100-16) y del Manual AISI 2013
(sigue S100-12): `tests/contrast/yu_2019.py` y `tests/contrast/aisi_2013.py` calculan los valores del repo y generan
[docs/validation-yu-2019.md](docs/validation-yu-2019.md) y [docs/validation-aisi-2013.md](docs/validation-aisi-2013.md) junto a los de la referencia, con la formulación de cada
fila y una atribución preliminar. **El usuario dirime cada diferencia** en la columna *Dictamen*, que se
conserva al regenerar. Si la formulación difiere (S100-16 vs S100-24, método de propiedades, CUFSM), la
diferencia se atribuye en primera instancia a la formulación. De un ejemplo que use CUFSM solo se
contrastan los valores analíticos; los de franjas finitas se muestran como referencia (M6-6), porque el repo no tenía análisis
numérico cuando se escribieron; esos valores se comparan en `tests/test_fsm.py` y en [chapter-appendix-2](docs/chapter-appendix-2.md#franjas-finitas-m8a).
`tests/test_design_examples.py` exige que los
informes estén al día con el código. Las curvas de CUFSM están en `tests/fixtures/fsm/cufsm.json`; las extrae
`tests/oracles/_cufsm.py` de los dos repositorios clonados aparte, y la CI no lo corre. Nada de esto reemplaza al oráculo.

```powershell
python -m tests.contrast.yu_2019     # regeneran los informes tras un cambio de cálculo
python -m tests.contrast.aisi_2013
python -m tests.contrast.dsm_ewm     # DSM frente a EWM en el catálogo
```

## Reglas

- No declarar validación normativa a partir de pruebas que comparan el motor consigo mismo.
- Un dominio sin datos o sin decisión se bloquea (`INCOMPLETE`); nunca se supone un valor.
- Las salidas generadas (`results/`, temporales) no se versionan.
