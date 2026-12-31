# Capítulo F: miembros en flexión (M4)

Flexión de miembros C y Z con labio, AISI S100-24, por DSM (M4) y EWM (M7). Este documento trata el DSM; F2.1, F3.1 y el ancho
efectivo están en [chapter-appendix-1.md](chapter-appendix-1.md).

| Qué | Dónde |
| --- | --- |
| Fórmulas | `codes/aisi_s100_24/flexure.py` |
| Comprobación | `domain/flexure.py` |
| Límites de la Tabla B4.1-1 | `domain/applicability.py` |
| Obligaciones de F1 | `domain/coverage.py` |

**Estado:** implementado (2026-12-30).
**Oráculo:** F2.1, F2.2, F3.1, F3.2 y F4 en verde, 77 casos (`tests/oracles/chapter_f.py`, DC-10). El revisor leyó por separado los αs de D-F4 y
coinciden. **Pendiente:** los ejemplos DSM del Manual.
**EWM (F2.1, F3.1):** implementado en M7, solo para flexión sobre x (M7-1). F2.1.1 y F3.1.1 no se implementan (M7-2). F4 es común a los dos métodos.

## Base normativa (transcrita de las imágenes de las páginas)

| Disposición | Ecuaciones | Página |
| --- | --- | --- |
| F (preámbulo) | Aplica a flexión sobre un eje principal, a la flexión restringida a un eje, o a la Z sobre el eje centroidal que pasa por el alma o es perpendicular a ella. Exige carga en un plano que pase por el centro de corte, restricción al giro o H4 | 48 |
| F1 | φbMn es el menor de F2 a F4 cuando aplican | 48 |
| F2 | φb = 0,90 | 48 |
| F2.1 | My = Sf·Fy (F2.1-2); Sf, módulo de la sección bruta en la fibra extrema de primera fluencia | 48, 49 |
| F2.2 | Mne = Mp·(1 − 0,25·Mp/Mcre) si Mcre > 0,5·Mp (F2.2-1); Mne = Mcre si no (F2.2-2); Mp = Zf·Fy (F2.2-3). Si Fy incluye el trabajo en frío, Mne ≤ My | 50, 51 |
| F3.2 | Mnℓ = ks·M̄ne·(1 + 0,10·αs·λℓ²)/(1 + 0,55·βs·λℓ²) ≤ My3, para λℓ ≤ 5 (F3.2-1); λℓ = √(M̄ne/Mcrℓ) (F3.2-2); M̄ne = menor de Mne y My; ks = Mp/My (F3.2-3); αs = 1 con esquinas en la fibra extrema comprimida, 0 en otro caso; βs = 2·yc/d ≥ 0,4 (F3.2-4); My3 = Mp − (Mp − My)/9 (F3.2-5); φb = 0,90 | 51, 52 |
| F4 | Mnd = Mp·(1 + 0,07·αs·λd²)/(1 + 0,60·βs·λd²) ≤ My3, para λd ≤ 5 (F4-1); λd = √(My/Mcrd) (F4-2); αs = 1 con una o más esquinas no trasladables en la fibra extrema comprimida; βs (F4-3); φb = 0,90. Aplica a C y Z con alas comprimidas con rigidizador de borde | 54, 55 |
| User Notes de αs | Figuras para el local (p. 53) y el distorsional (p. 55) | 53, 55 |
| B4.1, Tabla B4.1-1, columna DSM | w/t ≤ 500, b/t ≤ 160, d/t ≤ 60, h/t ≤ 300, R/t ≤ 20, do/bo ≤ 0,7, Fy ≤ 655 MPa | 25, 26 |

**Diferencia con ediciones anteriores:** en 2024 la reserva inelástica del DSM forma parte de las ecuaciones (Mp en F2.2-1; ks, αs, βs y My3 en F3.2-1 y F4-1). La "reserva inelástica" de la hoja de ruta no es una disposición aparte. F2.1.1 y F3.1.1 son solo del EWM y no se implementan (M7-2).

**No aplican:**
- F2.3 y F3.3 (tubos).
- Las variantes con agujeros (F3.2-6 a F3.2-9 y F4-4).
- El tope Mne ≤ My de F2.2 (p. 51), porque v1 no incluye el trabajo en frío (DC-6). Entra si se activa A3.3.2.

**Ecuaciones parecidas que no se fusionan:** F3.2-1 y F4-1 (coeficientes 0,10/0,55 frente a 0,07/0,60; base ks·M̄ne frente a Mp), ni con E3.2-1 y E4-1.

## Decisiones (aprobadas por el usuario el 2026-12-30)

| Id | Decisión |
| --- | --- |
| D-F1 | **Condición del capítulo F** (p. 48). El usuario la declara en `flexure.twisting_prevented`: `true` si la carga pasa por el centro de corte o el miembro está restringido contra el giro. Si falta, la comprobación queda `INCOMPLETE`. Si es `false`, el caso necesita su bimomento: con él la flexión se calcula y se completa con H4; sin él queda `INCOMPLETE` (M8-15, [chapter-g.md](chapter-g.md#torsión-g8-m8b)). Sin capacidad, los valores igual se reportan |
| D-F2 | **Signo de Muy en la C.** Con ETABS, Muy = ±M2 según `etabs.positive_M2_compresses` (ET-2; sin él, `INCOMPLETE`). Muy > 0 comprime los labios (casos `flexure_y_tips_compression`) y Muy < 0 comprime el alma (`flexure_y_web_compression`). Como el distorsional con el alma comprimida está fuera de 2.3.3.2 (D8), esa comprobación queda `INCOMPLETE` por F4. La Z alrededor de y queda `INCOMPLETE` (D8). El signo de Mux no importa (C simétrica respecto de x, Z antisimétrica) |
| D-F3 | **Se elimina `flexure.inelastic_reserve`.** En el DSM de 2024 la reserva siempre está incluida. En M7 se decidió no implementar F2.1.1 (EWM, M7-2) |
| D-F4 | **αs** según las User Notes (pp. 53, 55), reportado con su motivo: flexión x, 1 en local y en distorsional (esquinas ala–alma no trasladables en la fibra extrema). Flexión y de la C con los labios comprimidos: 1 en local (esquinas ala–labio sin traslación en el modo local) y 0 en distorsional (esas esquinas se trasladan). Flexión y con el alma comprimida: 1 |
| D-F5 | **Tabla B4.1-1 aplicada según el estado de esfuerzo de cada elemento** (extiende D12). Una fila con estado ("in compression", "in bending") entra solo si su elemento está en ese estado; R/t, do/bo y Fy no tienen estado y siempre aplican. Flexión x: h/t (alma a flexión), b/t (ala comprimida), d/t (labio comprimido). C sobre y con los labios comprimidos: b/t (ala parcialmente comprimida) y d/t; el alma está en tracción, así que no entran w/t ni h/t. C sobre y con el alma comprimida: w/t (alma en compresión uniforme) y b/t; los labios están en tracción, así que no entra d/t |
| D-F7 | **Cb** (2026-12-30, ET-3): si no se declara, cada caso lleva el Cb de la Ec. 2.3.1-8 (p. 2-4) de su tramo, desde el diagrama de ETABS; el pandeo se recalcula con él y `F2.Cb_segment` lo reporta |
| D-F6 | **Sin opción de "miembro arriostrado".** El usuario da Ly y Lz; con longitudes cortas, Mne tiende a Mp. El caso de correas con cubierta (I6) queda para después |

**Geometría de cada caso** (Sf para My, Zf para Mp, d e yc para βs):

| Caso | Sf | Zf | d | yc | Cargas críticas |
| --- | --- | --- | --- | --- | --- |
| Flexión x (C y Z) | Sx | Zx | H | H/2 (βs = 1) | `buckling.flexure_x` |
| C sobre y, labios comprimidos | min(Sy_web, Sy_tip) | Zy | B | B − xcent | `buckling.flexure_y_tips_compression` |
| C sobre y, alma comprimida | min(Sy_web, Sy_tip) | Zy | B | xcent | `buckling.flexure_y_web_compression` |

## Comprobación

1. **Método.** Una comprobación por método. Cambian F2 (F2.2 o F2.1), F3 (F3.2 o F3.1) y la columna de la Tabla B4.1-1.
2. **Caso de flexión.** Flexión x, o C sobre y según el signo de Muy (D-F2). La Z sobre y queda `INCOMPLETE` (D8).
3. **Tabla B4.1-1.** Las filas del caso (D-F5); si alguna se excede, `OUT_OF_METHOD_SCOPE`.
4. **F2.2, F3.2 y F4,** con Mcre, Mcrℓ y Mcrd del bloque `buckling` (M2).
   - Si a una obligación le falta un insumo (Cb, longitudes), se informan los demás valores y la comprobación queda `INCOMPLETE`.
   - Si λ > 5, `OUT_OF_METHOD_SCOPE` (D13).
5. **Condición del capítulo F** (D-F1). Sin declarar o con `false`, `INCOMPLETE`.
6. **Resultado.** φbMn con Mn = min(Mne, Mnℓ, Mnd); razón = |Mu|/φbMn; `PASS` si la razón es ≤ 1.

## Verificación propia

| Prueba | Qué comprueba |
| --- | --- |
| F2.2 a mano | Las dos ramas y la continuidad en Mcre = 0,5·Mp |
| F3.2 y F4 a mano | Coeficientes de 2024 con αs = 0 y 1; tope My3 cuando λ → 0 |
| βs | Piso de 0,4 |
| Capacidad | 0,90·min(Mne, Mnℓ, Mnd), modo que gobierna y razón; My, Mp, Mne, Mnℓ y Mnd recalculados a mano desde los valores reportados |
| Signo de Muy | Caso, αs y filas de B4.1-1 de cada lado; el alma comprimida queda `INCOMPLETE` por F4 |
| Bloqueos | Z sobre y (D8); condición del capítulo F sin declarar o `false`; Cb faltante; h/t > 300 solo en flexión x; λℓ > 5 (con Mcrℓ reducido artificialmente); flexión sobre y por EWM (M7-1) |

**Ejemplo C** (203,2 × 63,5 × 15,9 × 1,519, R = 3,2, Fy = 340 MPa, Ly = Lz = Lm = 1000 mm, Cb = 1):

| Caso | My | Mp | Mne | Mnℓ | Mnd | φbMn |
| --- | --- | --- | --- | --- | --- | --- |
| Flexión x | 10,87 | 12,81 | 11,95 | 8,65 | 8,07 | 7,27 kN·m (distorsional) |
| C sobre y, labios comprimidos | 1,92 | 2,86 | 2,74 | 2,47 | 1,65 | 1,48 kN·m (distorsional) |

Falta compararlos con el Manual y con CUFSM.

## Pendiente

- Ejemplos DSM del Manual.
- Distorsional de la C con el alma comprimida: con `fsm` no ocurre y F4 no limita (M8-10,
  [chapter-appendix-2](chapter-appendix-2.md#franjas-finitas-m8a)); con `analytical` sigue `INCOMPLETE` (D8). Global de la Z sobre y (D8): sin solución.
