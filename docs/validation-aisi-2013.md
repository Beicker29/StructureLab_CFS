# Validación con ejemplos del Manual AISI 2013

Contraste externo con los ejemplos resueltos del *AISI Cold-Formed Steel Design Manual*, ed. 2013, vol. 1, que está en
`references/`. **El Manual sigue AISI S100-12, no S100-24**, y no es un oráculo. Este archivo lo genera
`tests/contrast/aisi_2013.py`; no se edita a mano, salvo la columna *Dictamen*, que se copia al regenerar.

Las reglas son las de [validation-yu-2019.md](validation-yu-2019.md): si la formulación difiere, la diferencia se atribuye en
primera instancia a eso, y el usuario dirime en *Dictamen*. Un valor de franjas finitas es una referencia (M6-6). El Manual
redondea a tres cifras. Tolerancia de *coincide*: 0,5 %.

## Ejemplo II-1, pp. II-104 a II-107

Correas C 9CS2.5×070 y 9CS2.5×059 traslapadas, Fy = 55 ksi, LRFD, N = 5 in. Las ecuaciones de interacción se contrastan con los M, V, P y resistencias que da el Manual (φv = 0,95 en 2012), porque su Mn es del EWM.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Vcr del alma sola, t = 0,070 in (Ecs. G2.3-1 a -3) | 5.76 | 5.744 | kip | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn, IOF, t = 0,070 in (Ec. G5-1) | 4.24 | 4.245 | kip | +0.1 % | igual | coincide (redondeo o constantes) |  |
| Pn, EOF, t = 0,070 in (Ec. G5-1) | 2.56 | 2.565 | kip | +0.2 % | igual | coincide (redondeo o constantes) |  |
| Vcr del alma sola, t = 0,059 in (Ecs. G2.3-1 a -3) | 3.44 | 3.431 | kip | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn, IOF, t = 0,059 in (Ec. G5-1) | 2.96 | 2.957 | kip | -0.1 % | igual | coincide (redondeo o constantes) |  |
| H2-1, traslapo derecho, vano extremo | 0.824 | 0.8244 | - | +0.0 % | igual | coincide (redondeo o constantes) |  |
| H2-1, primer apoyo interior | 0.727 | 0.7267 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |
| H2-1, traslapo, vano interior | 1 | 1 | - | +0.0 % | igual | coincide (redondeo o constantes) |  |
| H2-1, apoyo central | 0.539 | 0.5387 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |
| H3-1b, primer apoyo interior | 1.2 | 1.2 | - | +0.0 % | igual | coincide (redondeo o constantes) |  |
| H3-1b, apoyo central | 0.976 | 0.976 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |
| Límite 1,33φ de H3-1b | 1.2 | 1.197 | - | -0.2 % | igual | coincide (redondeo o constantes) |  |

## Ejemplo II-5, pp. II-135 a II-143

C 800S200-54 (8 × 2 × 0,625 × 0,0566 in), Fy = 50 ksi. Distorsional en flexión sobre x por las ecuaciones, sin y con la rigidez de la cubierta. No se contrasta el método simplificado del Commentary.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Af (Tabla 2.3.3-1) | 0.144 | 0.1438 | in² | -0.2 % | igual | coincide (redondeo o constantes) |  |
| Ixf (Tabla 2.3.3-1) | 0.00334 | 0.003331 | in⁴ | -0.3 % | igual | coincide (redondeo o constantes) |  |
| Iyf (Tabla 2.3.3-1) | 0.059 | 0.05902 | in⁴ | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Ixyf (Tabla 2.3.3-1) | 0.0075 | 0.007491 | in⁴ | -0.1 % | igual | coincide (redondeo o constantes) |  |
| xof (Tabla 2.3.3-1) | 0.743 | 0.7434 | in | +0.1 % | igual | coincide (redondeo o constantes) |  |
| yof (Tabla 2.3.3-1) | -0.0702 | -0.07009 | in | -0.2 % | igual | coincide (redondeo o constantes) |  |
| xhf (Tabla 2.3.3-1) | -1.2 | -1.2 | in | -0.0 % | igual | coincide (redondeo o constantes) |  |
| Jf (Tabla 2.3.3-1) | 0.000154 | 0.0001535 | in⁴ | -0.3 % | igual | coincide (redondeo o constantes) |  |
| Sx | 1.64 | 1.643 | in³ | +0.2 % | igual | coincide (redondeo o constantes) |  |
| Lcrd (Ec. 2.3.3.2-4) | 19.4 | 19.39 | in | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̄φfe (Ec. 2.3.3.1-3) | 0.228 | 0.2282 | kip | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̄φwe (Ec. 2.3.3.2-5) | 0.217 | 0.2251 | kip | +3.8 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| k̃φfg (Ec. 2.3.3.2-6) | 0.00745 | 0.007224 | in² | -3.0 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| k̃φwg (Ec. 2.3.3.2-7) | 0.00213 | 0.002135 | in² | +0.2 % | distinta: S100-12 vs S100-24 | coincide (redondeo o constantes) |  |
| Fcrd sin cubierta | 46.5 | 48.45 | ksi | +4.2 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Fcrd con kφ = 0,0957 kip | 56.4 | 58.67 | ksi | +4.0 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Fcrd sin cubierta, CUFSM (referencia) | 51.5 | 48.45 | ksi | -5.9 % | distinta: franjas finitas (referencia) vs fórmula (repo) | formulación distinta (primera instancia) |  |
| Mnd con My y Mcrd del Manual (Ec. F4-1) | 66.7 | 68.18 | kip·in | +2.2 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |

## Ejemplo II-15, pp. II-189 a II-191

C 9CS2.5×059, Fy = 55 ksi. El Manual obtiene Vcr y Mcrℓ por franjas finitas: son referencias, no valores que el repo deba igualar. Su Vcr equivale a kv = 6,32; la Ec. 2.3.4-2 da kv = 8,17, y con él Vn es un 19 % mayor que con el Vcr del Manual en la misma Ec. G2.1-1. El usuario mantuvo la Ec. 2.3.4-2 con este dato (2026-12-30).

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Vy (Ec. G2.1-3) | 16.6 | 16.56 | kip | -0.2 % | igual | coincide (redondeo o constantes) |  |
| My | 126 | 125.9 | kip·in | -0.1 % | igual | coincide (redondeo o constantes) |  |
| Vcr con kv de la Ec. 2.3.4-2 (el que usa el repo, M5-4) | 4.06 | 5.248 | kip | +29.3 % | distinta: franjas finitas (referencia) vs fórmula (repo) | formulación distinta (primera instancia) |  |
| Vcr del alma sola, kv = 5,34 | 4.06 | 3.431 | kip | -15.5 % | distinta: franjas finitas (referencia) vs fórmula (repo) | formulación distinta (primera instancia) |  |
| Vn con el Vcr del repo (Ec. G2.1-1) | 4.06 | 7.101 | kip | +74.9 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Vn con el Vcr del Manual (Ec. G2.1-1) | 4.06 | 5.977 | kip | +47.2 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Mcrℓ | 85.5 | 74.41 | kip·in | -13.0 % | distinta: franjas finitas (referencia) vs fórmula (repo) | formulación distinta (primera instancia) |  |
| Mnℓo con el Mcrℓ del Manual (Ec. F3.2-1, Mne = My) | 94 | 95.08 | kip·in | +1.2 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Mnℓo con el Mcrℓ del repo | 94 | 90.84 | kip·in | -3.4 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| H2-1 con las resistencias del Manual | 1.04 | 1.036 | - | -0.4 % | igual | coincide (redondeo o constantes) |  |

## Ejemplo III-1, pp. III-32 a III-35

C 9CS2.5×059, Fy = 55 ksi, L = 240 in, Pu = 3,80 kip, Mux = 55,2 kip·in. Pn = 19,2 kip y Mn = 104 kip·in son del EWM: se contrasta la interacción, no las resistencias. En 2012 la amplificación va dentro de la ecuación (αx); en 2024, en el momento (B1), y con la rigidez reducida de C1.1.1.3.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ag | 0.881 | 0.8813 | in² | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Ix | 10.3 | 10.3 | in⁴ | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Fcre, flexión x (Ec. 2.3.1-1) | 59.12 | 58.98 | ksi | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Fn (Ec. E2-2) | 37.25 | 37.23 | ksi | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| PEx con la rigidez EIx (Ec. C1.2.1.1-5) | 52.1 | 51.98 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| B1 = 1/αx con la rigidez EIx (Ec. C1.2.1.1-3) | 1.079 | 1.079 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |
| B1 con la rigidez reducida 0,90EIx (M6-1) | 1.079 | 1.088 | - | +0.9 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| H1.2-1 con B1 sin reducir y las resistencias del Manual | 0.869 | 0.869 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |
| H1.2-1 con B1 reducido y las resistencias del Manual | 0.869 | 0.8746 | - | +0.6 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Segunda ecuación de 2012 (Pno, sin amplificar) | 0.774 | 0.7737 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |

## Ejemplo III-3, pp. III-42 a III-48

C 362S162-54 (3,625 × 1,625 × 0,5 × 0,0566 in), Fy = 50 ksi, Lx = 120 in, Ly = Lt = 60 in. En 2024 β lleva el factor (KtLt/KxLx)² (Ec. 2.3.1-4, p. 2-3), que en 2012 no existía: con Lt/Lx = 0,5 sube Fcre. El Manual calcula Cw con esquinas rectas; el repo da 0,457 in⁶ con R = 0. En σex, el Manual redondea rx a 1,44 in.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 0.422 | 0.4219 | in² | -0.0 % | igual | coincide (redondeo o constantes) |  |
| rx | 1.44 | 1.438 | in | -0.1 % | igual | coincide (redondeo o constantes) |  |
| ry | 0.605 | 0.6048 | in | -0.0 % | igual | coincide (redondeo o constantes) |  |
| J | 0.000451 | 0.0004505 | in⁴ | -0.1 % | igual | coincide (redondeo o constantes) |  |
| xo | -1.28 | -1.28 | in | -0.0 % | igual | coincide (redondeo o constantes) |  |
| ro | 2.02 | 2.018 | in | -0.1 % | igual | coincide (redondeo o constantes) |  |
| Cw | 0.457 | 0.4326 | in⁶ | -5.3 % | distinta: esquinas rectas (Manual) vs redondeadas (D1) | formulación distinta (primera instancia) |  |
| σex (Ec. 2.3.1-1) | 42 | 41.76 | ksi | -0.6 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | sin explicar por E, G; revisar |  |
| Fcre, flexión y (Ec. 2.3.1-2) | 29.6 | 29.53 | ksi | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| σt (Ec. 2.3.1-3) | 24.4 | 23.28 | ksi | -4.6 % | distinta: esquinas rectas (Manual) vs redondeadas (D1) | formulación distinta (primera instancia) |  |
| Fcre, flexotorsión, con el β de 2012 | 18.5 | 17.89 | ksi | -3.3 % | distinta: esquinas rectas (Manual) vs redondeadas (D1) | formulación distinta (primera instancia) |  |
| Fcre, flexotorsión, con el β de 2024 (Ec. 2.3.1-4) | 18.5 | 21.11 | ksi | +14.1 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Lcrd (Ec. 2.3.3.1-7) | 13.3 | 13.29 | in | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̄φfe (Ec. 2.3.3.1-3) | 0.348 | 0.3477 | kip | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̄φwe (Ec. 2.3.3.1-4) | 0.27 | 0.2697 | kip | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k̃φfg (Ec. 2.3.3.1-5) | 0.00823 | 0.008225 | in² | -0.1 % | distinta: S100-12 vs S100-24 | coincide (redondeo o constantes) |  |
| k̃φwg (Ec. 2.3.3.1-6) | 0.00251 | 0.002511 | in² | +0.0 % | distinta: S100-12 vs S100-24 | coincide (redondeo o constantes) |  |
| Fcrd con kφ = 0,0957 kip | 66.5 | 66.42 | ksi | -0.1 % | distinta: S100-12 vs S100-24 | coincide (redondeo o constantes) |  |
| Fcrd sin cubierta, CUFSM (referencia) | 55.5 | 57.51 | ksi | +3.6 % | distinta: franjas finitas (referencia) vs fórmula (repo) | formulación distinta (primera instancia) |  |
| Pnd con Py y Pcrd del Manual (Ec. E4-1) | 17.6 | 17.48 | kip | -0.7 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |

## Resumen

| Atribución preliminar | Filas |
| --- | --- |
| coincide (redondeo o constantes) | 48 |
| formulación distinta (primera instancia) | 21 |
| sin explicar por E, G; revisar | 1 |
