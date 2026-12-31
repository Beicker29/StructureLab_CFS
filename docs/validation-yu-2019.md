# Validación con ejemplos de Yu, LaBoube y Chen (2019)

Contraste externo de los resultados del repositorio con los ejemplos resueltos de *Cold-Formed Steel Design*,
5.ª ed. (Wiley, 2019), que está en `references/`. **El libro sigue AISI S100-16 y el Manual AISI 2017, no
S100-24**, y no es un oráculo. Este archivo lo genera `tests/contrast/yu_2019.py`; no se edita a mano, salvo la
columna *Dictamen*, que se copia al regenerar.

**Reglas (usuario, 2026-11-06).**

- Si la formulación difiere, la diferencia se atribuye en primera instancia a esa diferencia de formulación. El
  usuario dirime cada caso en la columna *Dictamen*.
- De un ejemplo que use CUFSM (franjas finitas) solo se contrastan sus valores analíticos (M6-6, 2026-12-30). Un valor
  de franjas finitas se muestra como referencia: las franjas finitas del repo (M8a) se contrastan en chapter-appendix-2.md.

| Formulación | Significado |
| --- | --- |
| igual | Misma ecuación en S100-16 y S100-24 y mismo modelo |
| igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | Misma ecuación; el libro usa E = 29 500 ksi (203 395 MPa) y G = 11 300 ksi (77 911 MPa) |
| distinta: S100-16 vs S100-24 | La ecuación cambió de 2016 a 2024 |
| distinta: segunda iteración (libro) vs convergencia (repo) | Misma ecuación; el libro detiene la iteración del eje neutro antes de converger |
| distinta: método lineal (libro) vs D1 (repo) | Propiedades de sección: línea media con arcos (libro) frente a esquinas exactas (D1) |

Atribución preliminar: *coincide* si |dif| ≤ 0,5 %; *formulación distinta* si la formulación difiere; *sin
explicar; revisar* si la formulación es igual y la diferencia supera 0,5 %. Valores en las unidades del libro.

## Ejemplo 3.7, pp. 88-91

C 10 × 3,5 × 0,72 × 0,075 in, f = 33 ksi. Ancho efectivo del ala con labio y del labio (1.3 y 1.2.2 del Apéndice 1). El labio es totalmente efectivo (ρ = 1), así que ds no depende del gradiente de esfuerzos.

| Magnitud | Libro | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S (Ec. 1.3-7) | 38.27 | 38.23 | - | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ia (Ec. 1.3-8) | 0.004168 | 0.004171 | in⁴ | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Is (Ec. 1.3-10) | 0.001047 | 0.001047 | in⁴ | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| RI (Ec. 1.3-9) | 0.251 | 0.251 | - | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k del ala (Tabla 1.3-1) | 2.68 | 2.682 | - | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| λ del ala (Ec. 1.1-3) | 0.906 | 0.9067 | - | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b del ala (Ec. 1.1-1) | 2.643 | 2.642 | in | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b1 del ala (Ec. 1.3-4) | 0.332 | 0.3315 | in | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b2 del ala (Ec. 1.3-5) | 2.311 | 2.31 | in | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| ds del labio (Ec. 1.3-6) | 0.138 | 0.1384 | in | +0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |

## Ejemplo 3.8, pp. 111-113

C 10 × 3,5 × 0,72 × 0,075 in, R = 0,09375 in (de w = 3,1624 in, Ej. 4.5). Distorsional en flexión alrededor de x por las ecuaciones de S100-16 (Ecs. 3.106-3.116 del libro). La parte A del ejemplo (método simplificado del Commentary) no se contrasta: el repo no lo implementa.

| Magnitud | Libro | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Af (Tabla 2.3.3-1) | 0.308 | 0.3081 | in² | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Ixf (Tabla 2.3.3-1) | 0.00708 | 0.007078 | in⁴ | -0.0 % | igual | coincide (redondeo o constantes) |  |
| Iyf (Tabla 2.3.3-1) | 0.376 | 0.3763 | in⁴ | +0.1 % | igual | coincide (redondeo o constantes) |  |
| Ixyf (Tabla 2.3.3-1) | 0.0249 | 0.02494 | in⁴ | +0.2 % | igual | coincide (redondeo o constantes) |  |
| xof (Tabla 2.3.3-1) | 1.428 | 1.428 | in | -0.0 % | igual | coincide (redondeo o constantes) |  |
| yof (Tabla 2.3.3-1) | -0.0567 | -0.0567 | in | +0.0 % | igual | coincide (redondeo o constantes) |  |
| xhf (Tabla 2.3.3-1) | -1.997 | -1.997 | in | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Jf (Tabla 2.3.3-1) | 0.000578 | 0.0005776 | in⁴ | -0.1 % | igual | coincide (redondeo o constantes) |  |
| Lcrd flexión x (Ec. 2.3.3.2-4) | 27.07 | 27.06 | in | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̄φfe (Ec. 2.3.3.1-3) | 0.429 | 0.4285 | kip | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̄φwe (Ec. 2.3.3.2-5) | 0.391 | 0.4034 | kip | +3.2 % | distinta: S100-16 vs S100-24 | formulación distinta (primera instancia) |  |
| k̃φfg (Ec. 2.3.3.2-6) | 0.022 | 0.02185 | in² | -0.7 % | distinta: S100-16 vs S100-24 | formulación distinta (primera instancia) |  |
| k̃φwg (Ec. 2.3.3.2-7) | 0.00286 | 0.002865 | in² | +0.2 % | distinta: S100-16 vs S100-24 | coincide (redondeo o constantes) |  |
| Fcrd flexión x | 32.98 | 33.66 | ksi | +2.1 % | distinta: S100-16 vs S100-24 | formulación distinta (primera instancia) |  |
| Sf = Sx | 4.11 | 4.107 | in³ | -0.1 % | distinta: método lineal (libro) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Mcrd flexión x | 135.6 | 138.2 | kip·in | +2.0 % | distinta: S100-16 vs S100-24 | formulación distinta (primera instancia) |  |

## Ejemplo 4.5, pp. 137-142

La C del Ejemplo 3.7 a flexión, Fy = 50 ksi, arriostrada. El libro se detiene en la segunda iteración del eje neutro; el repo itera hasta que converge.

| Magnitud | Libro | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S (Ec. 1.3-7) | 31.09 | 31.06 | - | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ia (Ec. 1.3-8) | 0.005093 | 0.005098 | in⁴ | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Is (Ec. 1.3-10) | 0.001047 | 0.001047 | in⁴ | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| RI (Ec. 1.3-9) | 0.206 | 0.2054 | - | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k del ala (Tabla 1.3-1) | 2.54 | 2.536 | - | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b del ala (Ec. 1.1-1) | 2.23 | 2.227 | in | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b1 del ala (Ec. 1.3-4) | 0.23 | 0.2287 | in | -0.6 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | sin explicar por E, G; revisar |  |
| b2 del ala (Ec. 1.3-5) | 2 | 1.999 | in | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| ds del labio (Ec. 1.3-6) | 0.113 | 0.1132 | in | +0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| ψ del alma (Ec. 1.1.2-1) | 0.819 | 0.8153 | - | -0.5 % | distinta: segunda iteración (libro) vs convergencia (repo) | coincide (redondeo o constantes) |  |
| k del alma (Ec. 1.1.2-2) | 19.68 | 19.59 | - | -0.4 % | distinta: segunda iteración (libro) vs convergencia (repo) | coincide (redondeo o constantes) |  |
| b1 del alma (Ec. 1.1.2-3) | 1.68 | 1.678 | in | -0.1 % | distinta: segunda iteración (libro) vs convergencia (repo) | coincide (redondeo o constantes) |  |
| b2 del alma (Ec. 1.1.2-4) | 3.208 | 3.201 | in | -0.2 % | distinta: segunda iteración (libro) vs convergencia (repo) | coincide (redondeo o constantes) |  |
| Eje neutro desde la fibra comprimida | 5.481 | 5.492 | in | +0.2 % | distinta: segunda iteración (libro) vs convergencia (repo) | coincide (redondeo o constantes) |  |
| Ixe | 17.6 | 17.56 | in⁴ | -0.2 % | distinta: segunda iteración (libro) vs convergencia (repo) | coincide (redondeo o constantes) |  |
| Se en la fibra comprimida | 3.211 | 3.198 | in³ | -0.4 % | distinta: segunda iteración (libro) vs convergencia (repo) | coincide (redondeo o constantes) |  |
| Mnℓo = Se·Fy (Ec. F3.1-1) | 160.6 | 159.9 | kip·in | -0.4 % | distinta: segunda iteración (libro) vs convergencia (repo) | coincide (redondeo o constantes) |  |

## Ejemplo 4.22, pp. 190-191

C del Ejemplo 4.5 (la del 3.8), cortante en el alma, Fy = 50 ksi. El libro usa las tres ramas de S100-16 (aquí Vn = Vcr) y kv = 5,34. **Errata aparente del libro en Vy:** escribe 0,6(9,6625)(0,075)(50) = 36,23 kip, pero ese producto da 21,74 kip (36,23 es sin el 0,6), y en λ usa 26,23. No cambia su Vn: con 21,74, λ = 1,87 > 1,227.

| Magnitud | Libro | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| h | 9.662 | 9.662 | in | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Vcr, alma sola, kv = 5,34 (Ecs. G2.3-1 a -3) | 6.217 | 6.204 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Vy (Ec. G2.1-3) | 36.23 | 21.74 | kip | -40.0 % | igual | sin explicar; revisar |  |
| Vn con el Vcr del alma sola (Ec. G2.1-1) | 6.217 | 8.704 | kip | +40.0 % | distinta: S100-16 vs S100-24 | formulación distinta (primera instancia) |  |
| Vn con el Vcr de 2.3.4 (el que usa el repo, M5-4) | 6.217 | 11.3 | kip | +81.7 % | distinta: S100-16 vs S100-24 | formulación distinta (primera instancia) |  |

## Ejemplo 4.24, pp. 206-207

C 10 × 3,5 × 0,90 × 0,105 in, R = 3/16 in, Fy = 50 ksi, ala fijada al apoyo. Web crippling con una sola ala cargada. En el caso interior el enunciado pide N = 5 in, pero el libro lo resuelve con N/t = 33,33 (N = 3,5 in); se contrasta lo que resuelve. La parte 3 (interacción con flexión) usa ASD: se contrasta el lado izquierdo de la ecuación, con ΩP/Pn = 0,363 y M en su máximo.

| Magnitud | Libro | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| h/t | 89.67 | 89.67 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |
| Pn, EOF, N = 3,5 in (Ec. G5-1) | 4.39 | 4.389 | kip | -0.0 % | igual | coincide (redondeo o constantes) |  |
| Pn, IOF, N = 3,5 in (Ec. G5-1) | 8.13 | 8.126 | kip | -0.1 % | igual | coincide (redondeo o constantes) |  |
| 0,91(P/Pn) + M/Mnℓo, parte 3 (Ec. H3-1) | 1.33 | 1.33 | - | +0.0 % | igual | coincide (redondeo o constantes) |  |

## Ejemplo 6.3, pp. 278-283

C 8 × 3 × 0,81 × 0,105 in, R = 3/16 in, KL = 14 ft, Fy = 50 ksi, compresión excéntrica con flexión sobre y. El libro toma Pcrℓ y Mcrd de CUFSM; aquí van sus valores analíticos. Cw del libro es de esquinas rectas: el repo da 24,1 in⁶ con R = 0; de ahí la diferencia en la flexotorsión. El j del libro no se explica así: con R = 0 el repo da 4,29 in, igual que una integración directa aparte de la Ec. 2.3.1-6. La fórmula del Manual AISI 2013 (p. I-50; β con esquinas rectas, centroide e Iy de la redondeada) da 4,50 in: explica la mayor parte, no toda. **Errata aparente del libro en Pe1:** calcula π²(29500)(0,844)/168² con Sy = 0,844 en lugar de Iy = 1,794; con Iy da 18,5 kip. El libro no reduce la rigidez (método de la longitud efectiva); el repo usa además 0,90τb (M6-1), que aquí se omite para comparar.

| Magnitud | Libro | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 1.553 | 1.553 | in² | -0.0 % | distinta: método lineal (libro) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Ix | 15.12 | 15.13 | in⁴ | +0.0 % | distinta: método lineal (libro) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Iy | 1.794 | 1.796 | in⁴ | +0.1 % | distinta: método lineal (libro) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Sy (labios) | 0.844 | 0.8453 | in³ | +0.1 % | distinta: método lineal (libro) vs D1 (repo) | coincide (redondeo o constantes) |  |
| J | 0.00571 | 0.005706 | in⁴ | -0.1 % | distinta: método lineal (libro) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Cw | 24.1 | 22.52 | in⁶ | -6.6 % | distinta: esquinas rectas (libro) vs redondeadas (D1) | formulación distinta (primera instancia) |  |
| j | 4.56 | 4.32 | in | -5.3 % | igual | sin explicar; revisar |  |
| Fcre, flexión y (Ec. 2.3.1-2) | 11.92 | 11.91 | ksi | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Fcre, flexotorsión (Ec. 2.3.1.1.2-1; Lt = Lx) | 12.27 | 11.9 | ksi | -3.0 % | distinta: esquinas rectas (libro) vs redondeadas (D1) | formulación distinta (primera instancia) |  |
| Fn (Ec. E2-3) | 10.46 | 10.44 | ksi | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pne (Ec. E2-1) | 16.24 | 16.21 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̄φfe (Ec. 2.3.3.1-3) | 1.069 | 1.069 | kip | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̄φwe (Ec. 2.3.3.1-4) | 0.782 | 0.7803 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̃φfg (Ec. 2.3.3.1-5) | 0.0286 | 0.02861 | in² | +0.0 % | distinta: S100-16 vs S100-24 | coincide (redondeo o constantes) |  |
| k̃φwg (Ec. 2.3.3.1-6) | 0.0162 | 0.01621 | in² | +0.1 % | distinta: S100-16 vs S100-24 | coincide (redondeo o constantes) |  |
| Fcrd, compresión (Ec. 2.3.3.1-2) | 41.32 | 41.25 | ksi | -0.2 % | distinta: S100-16 vs S100-24 | coincide (redondeo o constantes) |  |
| Pcrd por CUFSM (referencia) | 62.07 | 64.05 | kip | +3.2 % | distinta: franjas finitas (referencia) vs fórmula (repo) | formulación distinta (primera instancia) |  |
| Pnd con Py y Pcrd del libro (Ec. E4-1) | 53.81 | 54.57 | kip | +1.4 % | distinta: S100-16 vs S100-24 | formulación distinta (primera instancia) |  |
| Fcre, flexión y, labios comprimidos (Ec. 2.3.1.2.2-1) | 39.74 | 39.6 | ksi | -0.4 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pe1 con la rigidez EIy (Ec. C1.2.1.1-5) | 8.707 | 18.49 | kip | +112.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | sin explicar por E, G; revisar |  |

## Resumen

| Atribución preliminar | Filas |
| --- | --- |
| coincide (redondeo o constantes) | 58 |
| formulación distinta (primera instancia) | 10 |
| sin explicar por E, G; revisar | 2 |
| sin explicar; revisar | 2 |

## Ejemplos con CUFSM que no se contrastan

| Ejemplo | Motivo |
| --- | --- |
| Ejemplo 3.9, pp. 113-114 | 9CS2.5×059: Pcrd y Mcrd por CUFSM (además de las tablas del Manual) |
| Ejemplo 3.10, pp. 114-115 | C/U con labios 8 × 8 × 1,34: Mcrℓ, Mcrd, eje neutro e inercia por CUFSM |
| Ejemplo 4.12, pp. 160-162 | Vigueta 800S200-97: Mcrℓ y Mcrd por CUFSM |
| Ejemplo 5.3, pp. 245-247 | Canal sin labio 8 × 3 × 0,135: Pcrℓ por CUFSM (además, forma fuera de DC-9) |
