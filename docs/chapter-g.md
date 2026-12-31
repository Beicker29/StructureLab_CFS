# Capítulo G: cortante (G2) y web crippling (G5) (M5)

| Qué | Dónde |
| --- | --- |
| Fórmulas | `codes/aisi_s100_24/shear.py`, `web_crippling.py` y `appendix_2.py` (2.3.4) |
| Vcr | `buckling/analytical.py` (bloque `buckling.shear`) |
| Comprobaciones | `domain/shear.py`, `domain/web_crippling.py` |
| Límites | `domain/applicability.py` (cortante), `domain/web_crippling.py` (tablas de G5) |
| Pw desde ETABS | `etabs.py` ([etabs.md](etabs.md)) |

**Estado:** implementado (2026-12-30). **Oráculo:** G2.1, G2.3 y G5, 83 casos (`tests/oracles/chapter_g.py`), y 2.3.4, 12 casos (DC-10).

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
| M5-5 | **Sin perforaciones (G3, G6) ni rigidizadores (G2.2, G4, G7).** Las perforaciones pasan a un hito propio que cubra todos los capítulos |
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
