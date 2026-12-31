# Capítulo G: cortante (G2) y web crippling (G5) (M5); torsión (G8) (M8b)

| Qué | Dónde |
| --- | --- |
| Fórmulas | `codes/aisi_s100_24/shear.py`, `web_crippling.py`, `torsion.py` y `appendix_2.py` (2.3.4) |
| Vcr | `buckling/analytical.py` (bloque `buckling.shear`) |
| Comprobaciones | `domain/shear.py`, `domain/web_crippling.py`, `domain/torsion.py` |
| Límites | `domain/applicability.py` (cortante), `domain/web_crippling.py` (tablas de G5) |
| Pw desde ETABS | `etabs.py` ([etabs.md](etabs.md)) |

**Estado:** implementado (2026-12-30). **Oráculo:** G2.1, G2.3 y G5, 83 casos, y G8.1, 6 casos (`tests/oracles/chapter_g.py`); 2.3.4, 12 casos (DC-10).

## Base normativa (transcrita de las imágenes de las páginas)

| Disposición | Contenido | Página |
| --- | --- | --- |
| A1.2.6(c), A1.2.7 | Análisis racional: φ = 0,80 en miembros, sin superar el φ de la norma para ese estado límite | 2 |
| B4.1(a) | Almas sin refuerzo a cortante: h/t ≤ 200. Web crippling: los límites de G5 | 25 |
| G1 | Cortante en el plano del alma por G2 o G3; cargas o reacciones concentradas sobre el alma, por G5 o G6 | 56 |
| G2 | φv = 0,90 si se cumple B4 | 56 |
| G2.1 | Vn = 1,2·Vy/(1 + 0,57·λv²) ≤ Vy (G2.1-1); λv = √(Vy/Vcr) (G2.1-2); Vy = 0,6·h·t·Fy (G2.1-3) | 56, 57 |
| G2.3 | Alma plana sola: Vcr = Aw·Fcr (G2.3-1 a -3), kv = 5,34 | 57 |
| 2.3.4 | Vcr de la sección completa (2.3.4-1); kv con la restricción del ala con labio (2.3.4-2 a -8), con Lv = 0,85h | 2-17, 2-18 |
| G5 | Pn (G5-1), con N ≥ 19 mm; voladizo Pnc = α·Pn ≤ Pn de IOF (G5-2) y α (G5-3); definición de los casos | 60, 61 |
| Tablas G5-2 y G5-3 | C, CR, CN, Ch, φw y límite de R/t para C y Z; h/t ≤ 200, N/t ≤ 210, N/h ≤ 2,0, θ = 90° | 62, 63 |

De las tablas se transcriben las filas de alas rigidizadas o parcialmente rigidizadas, las del alcance actual (DC-9).

**Casos de carga (p. 61):** EOF e IOF, una sola ala cargada (distancia libre entre apoyos opuestos ≥ 1,5h), en extremo o
interior; ETF e ITF, las dos alas (< 1,5h). Es extremo si el borde del apoyo está a 1,5h o menos del final del miembro.

## Decisiones (usuario, 2026-12-30)

| Id | Decisión |
| --- | --- |
| M5-1 | **Pw sale de V2.** La plantilla declara en `web_crippling` los puntos de apoyo o carga: `x` (estación, mm), `N`, `load_case`, `fastened` y `end_distance`. Pw = \|V2\| en los extremos del elemento y salto de V2 en una estación intermedia. Cada fila usa su propio V2: combinación a combinación, Max con Max y Min con Min, sin cruzar (M6-2; cambiado por el usuario el 2026-12-30, antes se tomaba la mayor diferencia posible) |
| M5-2 | **Puntos no declarados.** Sin `web_crippling`, todo caso con V2 ≠ 0 queda `INCOMPLETE`. `[]` declara que ninguna carga se apoya sobre el alma sin rigidizar (por ejemplo, conexiones del alma con clip): no se comprueba y el reporte lo dice. Las fuerzas concentradas que ETABS muestra y nadie declaró salen como advertencia |
| M5-4 | **kv de la Ec. 2.3.4-2** (sección completa, miembros dentro de B4.1). El resultado con kv = 5,34 se reporta en `flat_web_alone` |
| M5-5 | **Sin perforaciones (G3, G6) ni rigidizadores (G2.2, G4, G7).** Las perforaciones pasan a un hito propio que cubra todos los capítulos: desde M9, G3 y G6 están en [chapter-holes.md](chapter-holes.md) |
| M5-6 | **Cortante en el plano de las alas (V3): análisis racional.** G1 no lo cubre. Las dos alas trabajan como almas en G2.1, con su ancho plano b, kv = 5,34 y φ = 0,80 (A1.2.6(c)); los labios no aportan. kv = 5,34 supone que el labio sostiene el borde del ala |
| M5-7 | **Fuera de límites, `OUT_OF_METHOD_SCOPE`** con la variable y el límite. Cortante: h/t ≤ 200 y las filas de flexión x de la Tabla B4.1-1 (en V3: b/t, R/t, do/bo y Fy). Web crippling: los de las tablas de G5. Peralte mínimo de la C en ITF fijado: 114,3 mm (la tabla dice 4,5 in y, entre paréntesis, 110 mm; manda el mayor) |
| M5-8 | **Una sola comprobación para DSM y EWM**, con `method` nulo: D, G2 y G5 no dependen del método (matiza DC-1) |

**Consecuencia de M5-4.** En los 125 perfiles del catálogo con espesor de diseño (Fy = 340 MPa), kv va de 7,66 a 8,23, casi
un borde empotrado, frente a 5,34. φvVn sube un 21 % de mediana y hasta un 40 % en las almas más esbeltas; en las robustas no
cambia, porque gobierna Vy. Con estas cifras a la vista, el usuario confirmó mantener la Ec. 2.3.4-2.

**Dato en contra (Manual AISI 2013, Ej. II-15).** Para la 9CS2.5×059, el Manual obtiene Vcr = 4,06 kip por franjas finitas
(kv ≈ 6,3); la Ec. 2.3.4-2 da 5,25 kip (kv = 8,2) y un Vn 19 % mayor. La transcripción se revisó otra vez contra la p. 2-18.
El Commentary (p. 2-47) llama a 2.3.4 el cálculo más refinado y advierte que Lv = 0,85h es aproximado. El usuario la mantuvo con
este dato (2026-12-30). Las franjas finitas de M8 no lo pueden revisar: el método convencional solo cuenta los esfuerzos longitudinales
y no predice el pandeo por cortante (Commentary 2.2.6, p. 2-15).

**Detalles de web crippling:**
- `load_case` y `end_distance` deben concordar (1,5h, p. 61); si no, la plantilla se rechaza.
- ITF con alas fijadas exige además `end_distance` ≥ 2,5h.
- α se aplica solo en EOF, a partir de `end_distance` (Lo). Vale 1 fuera de 0,5 ≤ Lo/h ≤ 1,5 o con h/t > 154.
- El signo de Pw no se usa: ETABS no dice qué ala recibe la fuerza. Se revisa como aplastamiento aunque la fuerza tire
  del ala, lo que es conservador.
- La reacción en un extremo es la de ese elemento. Si el miembro continúa en otro elemento de ETABS, la reacción total del
  apoyo es la suma de los dos y no se calcula aquí.

**Ecuaciones iguales que no se fusionan:** G2.3-1 y 2.3.4-1 (alma sola frente a sección completa).

## Comparación con el oráculo (2026-12-30)

Coinciden (10⁻¹²) Vn, Vcr, kv y los coeficientes, φw y límites de las Tablas G5-2 y G5-3. Diferencias, declaradas en `DIFFERENCES` de
`tests/test_oracles.py`:

| Caso | Oráculo | Repo | Alcance |
| --- | --- | --- | --- |
| G5-50, G5-52 | C fijada en ITF: peralte ≥ 110 mm, el valor SI impreso (p. 62) | ≥ 114,3 mm = 4,5 in (M5-7): `OUT_OF_METHOD_SCOPE` | Ninguna C del catálogo mide entre 110 y 114,3 mm |
| G5-60 | EOF con voladizo > 1,5h: α = 1 | Lo rechaza: a más de 1,5h la carga es interior (p. 61) | Dato de entrada contradictorio |

**Lectura distinta sin caso en el oráculo:** G5-2 no dice si la fila IOF debe cumplir su propio R/t para servir de tope. El revisor no lo exige; el
repo toma α = 1 si no lo cumple, que es conservador. Ninguna C del catálogo tiene 5 < R/t ≤ 9.

**Casos sin código:** rigidizadores transversales (2.3.4-11) y almas inclinadas (G5-45).

## Torsión (G8, M8b)

**Estado:** implementado (2026-12-31). La interacción con flexión (H4) está en [chapter-h.md](chapter-h.md) y la tabla de bimomentos, en
[etabs.md](etabs.md#tabla-de-bimomentos-m8-7).

| Disposición | Contenido | Página |
| --- | --- | --- |
| G8.1 | C, Z y otras secciones con esfuerzos longitudinales de alabeo. Bn = By (G8.1-1); By = Fy·Cw/ωn,máx (G8.1-2); φb = 0,90 | 67, 68 |
| G8.1, alternativa | «Is permitted»: Bn con reserva inelástica y pandeo (G8.1-3 a G8.1-6). No se usa (M8-8) | 68 |
| G8.2 | Resistencia a cortante por torsión: «(Reserved)» | 68 |
| A1.2.6 | Lo que la norma no da se establece por ensayos o análisis racional | 2 |
| Commentary G8.1 | ωn = ωo − (1/A)·∫ωo·t·ds, con el polo en el centro de corte; fórmulas cerradas de ωn,máx con esquinas rectas | 104 |

### Decisiones (usuario, 2026-12-31)

| Id | Decisión |
| --- | --- |
| M8-7 | **Bu sale de una tabla del usuario** (`etabs.bimoments`), por elemento, combinación, paso y estación, sin cruzar. ETABS no da el bimomento |
| M8-8 | **Bn = By**, la ecuación literal. En la Z, el resultado y la memoria llevan una advertencia |
| M8-12 | **ωn,máx con esquinas redondeadas**, el mismo modelo de línea media que Cw (D1) |
| M8-13 | **Una fila sin B queda `INCOMPLETE`.** Un bimomento nulo se escribe como 0; una celda vacía no es cero |
| M8-15 | **`twisting_prevented: false`** habilita la torsión. Con la tabla, la flexión se calcula por el capítulo F y se completa con H4; sin ella, `INCOMPLETE`. La tabla con `true` se rechaza |
| M8-16 | **El cortante de la torsión se declara comprobado aparte** (`torsion.shear_checked: true`). Si no, `INCOMPLETE` |

**Advertencia de M8-8.** By no considera el pandeo. En un estudio preliminar, **no verificado con un oráculo** (Fy = 340 MPa), la alternativa de
G8.1-3 a G8.1-6 dio menos que By en 21 de las 49 Z del catálogo cuando el bimomento comprime los labios, hasta 31 % menos. En las C, y en las Z
con los labios traccionados, By fue el menor. El usuario eligió la ecuación literal con esos datos a la vista.

**Detalles:**
- Un miembro que puede girar lleva la comprobación `torsion` en **todos** sus casos, también con B = 0: el cortante de la torsión puede ser
  máximo donde B se anula, como en un extremo articulado.
- Es una sola comprobación para DSM y EWM, con `method` nulo (M5-8).
- Tabla B4.1-1: filas h/t, b/t, d/t, R/t, do/bo y Fy de la columna DSM, según los elementos que el alabeo comprime (D12).
- Con perforaciones (M9), Cw y ωn,máx son de la sección neta (p. 68).

### Verificación

- **Oráculo:** los 6 casos de G8.1 y la ωn,máx de las 10 secciones de `sections.py` coinciden (10⁻¹²), sin diferencias nuevas.
- **Commentary:** C-G8.1-5 (C) y C-G8.1-9 (Z) se reproducen con esquinas rectas (10⁻¹²).
- **Yu (2019), Ejemplo B.1:** coinciden ωn = 3,550 in² y Cw = 1,817 in⁶. Sus cortantes de torsión no se comparan: el repo no los calcula.
- **MATLAB CUFSM (`cutwp_prop2.m`):** su algoritmo, reescrito en Python y aplicado a los 125 perfiles del catálogo, da la misma ωn,máx con
  diferencia ≤ 1,3·10⁻⁵ (40 segmentos por esquina; 2,0·10⁻⁴ con 10).
- **pyCUFSM 0.2.0 no sirve para este contraste:** su `cutwp.prop2` da siempre alabeo cero, por un índice de nudo repetido. El repo no lo usa.
- **Cw del catálogo y ωn,máx calculada** son del mismo modelo: el Cw del Excel y el propio difieren ≤ 2,1·10⁻⁵.
