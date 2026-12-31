# Validación con ejemplos del Manual AISI 2013

Contraste externo con los ejemplos resueltos del *AISI Cold-Formed Steel Design Manual*, ed. 2013, vol. 1, que está en
`references/`. **El Manual sigue AISI S100-12, no S100-24**, y no es un oráculo. Este archivo lo genera
`tests/contrast/aisi_2013.py`; no se edita a mano, salvo la columna *Dictamen*, que se copia al regenerar.

Las reglas son las de [validation-yu-2019.md](validation-yu-2019.md): si la formulación difiere, la diferencia se atribuye en
primera instancia a eso, y el usuario dirime en *Dictamen*. Un valor de franjas finitas es una referencia (M6-6). El Manual
redondea a tres cifras. Tolerancia de *coincide*: 0,5 %.

## Tabla I-1, propiedades brutas de C con labio (pp. I-19 y I-20)

55 perfiles; cada fila es el de mayor diferencia. Diferencia media: Cw -6,02 %, j -4,27 %, m -0,86 %, xo -0,57 %, ro -0,11 %; las demás, entre -0,04 % (A) y +0,10 % (Iy). **Causa comprobada:** el Manual calcula m y Cw con esquinas rectas (pp. I-49 y I-50); el repo con R = 0 reproduce su Cw con diferencia máxima de 0,35 %. Su j integra β con esquinas rectas, pero respecto al centroide de la sección redondeada y dividido por el Iy de esta; con esa fórmula se reproduce su j con 0,22 %, y su xo con 0,40 %. El repo usa esquinas redondeadas en todas las propiedades (D1). La página I-21, con 7CS2.5, 6CS y 4CS, falta en el PDF.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A, 9CS2.5×070 | 1.05 | 1.046 | in² | -0.4 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Ix, 8CS2.5×105 | 13.6 | 13.65 | in⁴ | +0.4 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Sx, 8CS2×059 | 1.72 | 1.715 | in³ | -0.3 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| rx, 8CS2×065 | 3 | 2.995 | in | -0.2 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Iy, 8CS2.5×105 | 1.19 | 1.196 | in⁴ | +0.5 % | distinta: método lineal (Manual) vs D1 (repo) | formulación distinta (primera instancia) |  |
| Sy (labios), 7CS4×085 | 1.09 | 1.095 | in³ | +0.5 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| ry, 10CS4×065 | 1.43 | 1.425 | in | -0.4 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| x̄ (desde la cara del alma), 10CS4×065 | 1.13 | 1.125 | in | -0.5 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| m (centro de cortante a la línea media del alma), 10CS2.5×085 | 1.02 | 1.005 | in | -1.5 % | distinta: esquinas rectas (Manual) vs redondeadas (D1) | formulación distinta (primera instancia) | Aceptada: el repo mantiene esquinas redondeadas, D1 (usuario, 2026-12-31) |
| J, 8CS2×065 | 0.00118 | 0.001184 | in⁴ | +0.4 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Cw, 8CS2×105 | 9.95 | 9.212 | in⁶ | -7.4 % | distinta: esquinas rectas (Manual) vs redondeadas (D1) | formulación distinta (primera instancia) | Aceptada: el repo mantiene esquinas redondeadas, D1 (usuario, 2026-12-31) |
| j (Ec. 2.3.1-6), 10CS2×105 | 6.28 | 5.839 | in | -7.0 % | distinta: β de esquinas rectas con x̄c e Iy de la redondeada (Manual) vs D1 (repo) | formulación distinta (primera instancia) | Aceptada: el repo mantiene esquinas redondeadas, D1 (usuario, 2026-12-31) |
| ro, 8CS2×105 | 3.35 | 3.342 | in | -0.3 % | distinta: esquinas rectas (Manual) vs redondeadas (D1) | coincide (redondeo o constantes) |  |
| xo, 10CS2×065 | -1.21 | -1.195 | in | -1.3 % | distinta: esquinas rectas (Manual) vs redondeadas (D1) | formulación distinta (primera instancia) | Aceptada: el repo mantiene esquinas redondeadas, D1 (usuario, 2026-12-31) |

## Tabla I-4, propiedades brutas de Z con labio a 50° (pp. I-32 a I-34)

60 perfiles; cada fila es el de mayor diferencia. Diferencia media: Cw -1,70 %; las demás, entre -0,10 % y +0,09 %. **Causa comprobada de Cw:** el Manual usa esquinas rectas (p. I-55); el repo con R = 0 lo reproduce con diferencia máxima de 0,59 %. **Hipótesis del resto:** el labio impreso está redondeado a 0,01 in; se agrupa por espesor y es mayor en t = 0,085 in (labio impreso 0,960 in). La convención de medidas de la figura 3.3.4-1 (p. I-53) es la del repo: B y el labio se miden hasta el vértice exterior.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A, 6ZS2.25×085 | 1.02 | 1.015 | in² | -0.5 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Ix, 9ZS2.25×070 | 12.2 | 12.15 | in⁴ | -0.4 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Sx, 6ZS2.25×070 | 1.55 | 1.555 | in³ | +0.3 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| rx, 3.5ZS1.5×070 | 1.38 | 1.376 | in | -0.3 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Iy, 12ZS2.25×085 | 1.57 | 1.578 | in⁴ | +0.5 % | distinta: método lineal (Manual) vs D1 (repo) | formulación distinta (primera instancia) |  |
| Sy (labios), 12ZS2.25×085 | 0.557 | 0.5587 | in³ | +0.3 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| ry, 9ZS2.25×059 | 1.11 | 1.105 | in | -0.4 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Ixy, 4ZS2.25×065 | 1.09 | 1.085 | in⁴ | -0.5 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Ix2 (menor), 12ZS2.25×105 | 1.03 | 1.036 | in⁴ | +0.6 % | distinta: método lineal (Manual) vs D1 (repo) | formulación distinta (primera instancia) |  |
| Iy2 (mayor), 3.5ZS1.5×059 | 1.06 | 1.056 | in⁴ | -0.4 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| r mínimo, 10ZS3.25×070 | 1.02 | 1.024 | in | +0.4 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| θ (de x al eje menor), 6ZS2.25×085 | 66.3 | 66.22 | ° | -0.1 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| J, 6ZS2.25×070 | 0.00136 | 0.001365 | in⁴ | +0.4 % | distinta: método lineal (Manual) vs D1 (repo) | coincide (redondeo o constantes) |  |
| Cw, 3.5ZS1.5×065 | 0.769 | 0.7385 | in⁶ | -4.0 % | distinta: esquinas rectas (Manual) vs redondeadas (D1) | formulación distinta (primera instancia) | Aceptada: el repo mantiene esquinas redondeadas, D1 (usuario, 2026-12-31) |

## Ejemplo I-8, pp. I-84 a I-90

C 9CS2.5×059 (9 × 2,5 × 0,773 × 0,059 in, R = 0,1875 in), Fy = 55 ksi. Sección efectiva a flexión y en compresión uniforme. Ia varía con el cubo de (w/t)/S, así que RI y ds amplifican la diferencia de E y el redondeo del Manual: con E = 29 500 ksi el repo da RI = 0,6338 a 37,25 ksi.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S (Ec. 1.3-7), a 55 ksi | 29.64 | 29.62 | - | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ia (Ec. 1.3-8), a 55 ksi | 0.00166 | 0.001661 | in⁴ | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Is (Ec. 1.3-10), a 55 ksi | 0.00072 | 0.0007176 | in⁴ | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| RI (Ec. 1.3-9), a 55 ksi | 0.434 | 0.432 | - | -0.5 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k del ala (Tabla 1.3-1), a 55 ksi | 2.62 | 2.618 | - | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b del ala (Ec. 1.1-1), a 55 ksi | 1.618 | 1.616 | in | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Eje neutro desde la fibra comprimida, convergido | 4.859 | 4.861 | in | +0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ixe, convergido | 9.18 | 9.177 | in⁴ | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se en la fibra comprimida, convergido | 1.89 | 1.888 | in³ | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ia (Ec. 1.3-8), a 37,25 ksi | 0.00113 | 0.001137 | in⁴ | +0.6 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | sin explicar por E, G; revisar |  |
| RI (Ec. 1.3-9), a 37,25 ksi | 0.637 | 0.631 | - | -0.9 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | sin explicar por E, G; revisar |  |
| k del ala (Tabla 1.3-1), a 37,25 ksi | 2.906 | 2.898 | - | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b del ala (Ec. 1.1-1), a 37,25 ksi | 1.897 | 1.895 | in | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| ds del labio (Ec. 1.3-6), a 37,25 ksi | 0.336 | 0.3322 | in | -1.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | sin explicar por E, G; revisar |  |
| b del alma, a 37,25 ksi | 2.901 | 2.897 | in | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ae, a 37,25 ksi | 0.515 | 0.5141 | in² | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |

## Ejemplo I-10, pp. I-94 a I-100

Z 8ZS2.25×059 (8 × 2,25 × 0,91 × 0,059 in, labio a 50°, R = 0,1875 in), Fy = 55 ksi. Único contraste de resistencia de la Z con labio. Se se toma de 7,394/4,119 = 1,795 in³; el Manual lo redondea a 1,80, y su Mn = 99,0 kip·in sale de ese redondeo.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| w del ala | 1.889 | 1.889 | in | -0.0 % | igual | coincide (redondeo o constantes) |  |
| d del labio | 0.795 | 0.7951 | in | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Ag | 0.822 | 0.8221 | in² | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Ix | 7.76 | 7.762 | in⁴ | +0.0 % | igual | coincide (redondeo o constantes) |  |
| S (Ec. 1.3-7), a 55 ksi | 29.64 | 29.62 | - | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ia (Ec. 1.3-8), a 55 ksi | 0.00156 | 0.001567 | in⁴ | +0.4 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Is (Ec. 1.3-10), a 55 ksi | 0.00145 | 0.00145 | in⁴ | +0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| RI (Ec. 1.3-9), a 55 ksi | 0.929 | 0.9255 | - | -0.4 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k del ala (Tabla 1.3-1), a 55 ksi | 2.78 | 2.779 | - | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| λ del ala (Ec. 1.1-3), a 55 ksi | 0.872 | 0.8729 | - | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b del ala (Ec. 1.1-1), a 55 ksi | 1.619 | 1.618 | in | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| ds del labio (Ec. 1.3-6), a 55 ksi | 0.635 | 0.6334 | in | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| ψ del alma (Ec. 1.1.2-1), a 55 ksi | 0.939 | 0.9383 | - | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| k del alma (Ec. 1.1.2-2), a 55 ksi | 22.46 | 22.44 | - | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b1 del alma (Ec. 1.1.2-3), a 55 ksi | 1.313 | 1.311 | in | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b2 del alma (Ec. 1.1.2-4), a 55 ksi | 2.586 | 2.581 | in | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Eje neutro desde la fibra comprimida, a 55 ksi | 4.119 | 4.12 | in | +0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ixe, a 55 ksi | 7.394 | 7.392 | in⁴ | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se en la fibra comprimida, a 55 ksi | 1.795 | 1.794 | in³ | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Mnℓo = Se·Fy (Ec. F3.1-1) | 99 | 98.69 | kip·in | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b del alma, a 25,9 ksi | 3.371 | 3.363 | in | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ae, a 25,9 ksi | 0.578 | 0.5777 | in² | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |

## Tablas II-1 y III-1, C con labio (pp. II-6 y III-4)

Se a primera fluencia y Pn = Ae·Fy con Fy = 55 ksi. Se, 55 perfiles: diferencia media 0,09 %, máxima 0,34 %. Pn, 55 perfiles: diferencia media 0,09 %, máxima 0,31 %. Cada fila es el perfil de la familia con la mayor diferencia. La página I-21, con las dimensiones de 7CS2.5, 6CS y 4CS, falta en el PDF, así que esas familias no se contrastan.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Se, 12CS4 (peor de 3: t = 0,070 in) | 3.44 | 3.436 | in³ | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 12CS3.5 (peor de 3: t = 0,070 in) | 3.42 | 3.414 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 12CS2.5 (peor de 3: t = 0,105 in) | 5.62 | 5.625 | in³ | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 10CS4 (peor de 4: t = 0,065 in) | 2.54 | 2.535 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 10CS3.5 (peor de 4: t = 0,070 in) | 2.86 | 2.862 | in³ | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 10CS2.5 (peor de 4: t = 0,065 in) | 2.43 | 2.433 | in³ | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 10CS2 (peor de 4: t = 0,070 in) | 2.47 | 2.473 | in³ | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 9CS2.5 (peor de 5: t = 0,065 in) | 2.21 | 2.207 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 8CS4 (peor de 5: t = 0,085 in) | 2.95 | 2.945 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 8CS3.5 (peor de 5: t = 0,059 in) | 1.74 | 1.734 | in³ | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 8CS2.5 (peor de 5: t = 0,070 in) | 2.1 | 2.095 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 8CS2 (peor de 5: t = 0,059 in) | 1.7 | 1.695 | in³ | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 7CS4 (peor de 5: t = 0,070 in) | 1.93 | 1.927 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 12CS4 (peor de 3: t = 0,070 in) | 33.3 | 33.23 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 12CS3.5 (peor de 3: t = 0,105 in) | 63.5 | 63.47 | kip | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 12CS2.5 (peor de 3: t = 0,105 in) | 62 | 61.97 | kip | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 10CS4 (peor de 4: t = 0,105 in) | 63.9 | 63.81 | kip | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 10CS3.5 (peor de 4: t = 0,065 in) | 29.3 | 29.25 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 10CS2.5 (peor de 4: t = 0,070 in) | 31.7 | 31.64 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 10CS2 (peor de 4: t = 0,085 in) | 41.6 | 41.59 | kip | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 9CS2.5 (peor de 5: t = 0,059 in) | 24.3 | 24.25 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 8CS4 (peor de 5: t = 0,070 in) | 32.9 | 32.85 | kip | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 8CS3.5 (peor de 5: t = 0,070 in) | 32.7 | 32.63 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 8CS2.5 (peor de 5: t = 0,065 in) | 27.9 | 27.85 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 8CS2 (peor de 5: t = 0,059 in) | 25.1 | 25.02 | kip | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn a f = Fy, 7CS4 (peor de 5: t = 0,065 in) | 29.1 | 29.05 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |

## Tabla II-4, Z con labio a 50° (p. II-12)

Se a primera fluencia con Fy = 55 ksi. 60 perfiles: diferencia media 0,12 %, máxima 0,53 %. Cada fila es el perfil de la familia con la mayor diferencia. En 6ZS2.25×065 la diferencia es redondeo: su Mnxo = 74,5 kip·in equivale a Se = 1,355 in³.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Se, 12ZS3.25 (peor de 3: t = 0,070 in) | 3.54 | 3.537 | in³ | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 12ZS2.75 (peor de 3: t = 0,070 in) | 3.28 | 3.274 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 12ZS2.25 (peor de 3: t = 0,070 in) | 3.34 | 3.337 | in³ | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 10ZS3.25 (peor de 5: t = 0,059 in) | 2.28 | 2.272 | in³ | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 10ZS2.75 (peor de 5: t = 0,059 in) | 2.26 | 2.254 | in³ | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 10ZS2.25 (peor de 5: t = 0,065 in) | 2.38 | 2.375 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 9ZS2.25 (peor de 5: t = 0,065 in) | 2.36 | 2.351 | in³ | -0.4 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 8ZS3.25 (peor de 5: t = 0,059 in) | 1.83 | 1.826 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 8ZS2.75 (peor de 5: t = 0,085 in) | 2.84 | 2.845 | in³ | +0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 8ZS2.25 (peor de 5: t = 0,065 in) | 2.01 | 2.002 | in³ | -0.4 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 7ZS2.25 (peor de 5: t = 0,065 in) | 1.67 | 1.666 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 6ZS2.25 (peor de 5: t = 0,065 in) | 1.36 | 1.353 | in³ | -0.5 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | sin explicar por E, G; revisar |  |
| Se, 4ZS2.25 (peor de 3: t = 0,065 in) | 0.794 | 0.7922 | in³ | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Se, 3.5ZS1.5 (peor de 3: t = 0,059 in) | 0.479 | 0.4786 | in³ | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |

## Ejemplo II-1, pp. II-104 a II-107

Correas C 9CS2.5×070 y 9CS2.5×059 traslapadas, Fy = 55 ksi, LRFD, N = 5 in. Las ecuaciones de interacción se contrastan con los M, V, P y resistencias que da el Manual (φv = 0,95 en 2012). Mn es del EWM.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Vcr del alma sola, t = 0,070 in (Ecs. G2.3-1 a -3) | 5.76 | 5.744 | kip | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn, IOF, t = 0,070 in (Ec. G5-1) | 4.24 | 4.245 | kip | +0.1 % | igual | coincide (redondeo o constantes) |  |
| Mn, t = 0,070 in (Ec. F3.1-1, Fn = Fy) | 11.3 | 11.33 | kip·ft | +0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn, EOF, t = 0,070 in (Ec. G5-1) | 2.56 | 2.565 | kip | +0.2 % | igual | coincide (redondeo o constantes) |  |
| Vcr del alma sola, t = 0,059 in (Ecs. G2.3-1 a -3) | 3.44 | 3.431 | kip | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn, IOF, t = 0,059 in (Ec. G5-1) | 2.96 | 2.957 | kip | -0.1 % | igual | coincide (redondeo o constantes) |  |
| Mn, t = 0,059 in (Ec. F3.1-1, Fn = Fy) | 8.66 | 8.653 | kip·ft | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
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

C 9CS2.5×059, Fy = 55 ksi, L = 240 in, Pu = 3,80 kip, Mux = 55,2 kip·in. Pn, Pno y Mn son del EWM. La interacción se contrasta con las resistencias del Manual. En 2012 la amplificación va dentro de la ecuación (αx); en 2024, en el momento (B1), y con la rigidez reducida de C1.1.1.3.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ag | 0.881 | 0.8813 | in² | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Ix | 10.3 | 10.3 | in⁴ | +0.0 % | igual | coincide (redondeo o constantes) |  |
| Fcre, flexión x (Ec. 2.3.1-1) | 59.12 | 58.98 | ksi | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Fn (Ec. E2-2) | 37.25 | 37.23 | ksi | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn = Ae·Fn (Ec. E3.1-1) | 19.2 | 19.15 | kip | -0.3 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pno = Ae·Fy (Ec. E3.1-1, Fn = Fy) | 24.3 | 24.25 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Mn = Se·Fy (Ec. F3.1-1) | 104 | 103.8 | kip·in | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| PEx con la rigidez EIx (Ec. C1.2.1.1-5) | 52.1 | 51.98 | kip | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| B1 = 1/αx con la rigidez EIx (Ec. C1.2.1.1-3) | 1.079 | 1.079 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |
| B1 con la rigidez reducida 0,90EIx (M6-1) | 1.079 | 1.088 | - | +0.9 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| H1.2-1 con B1 sin reducir y las resistencias del Manual | 0.869 | 0.869 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |
| H1.2-1 con B1 reducido y las resistencias del Manual | 0.869 | 0.8746 | - | +0.6 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Segunda ecuación de 2012 (Pno, sin amplificar) | 0.774 | 0.7737 | - | -0.0 % | igual | coincide (redondeo o constantes) |  |

## Ejemplo III-2, pp. III-36 a III-40

C 550S162-33 (5,5 × 1,625 × 0,5 × 0,0346 in, R = 0,0765 in) con perforaciones de 1,5 × 4,5 in cada 24 in, Fy = 33 ksi, Lx = 96 in, Ly = Lt = 48 in. Único ejemplo analítico del Manual con perforaciones. En 2012 el pandeo global usaba la sección bruta; en 2024, las propiedades promedio (2.3.1, p. 2-4), y Fn sale de Fcre·Ag/Anet.

| Magnitud | Manual | Repo | Unidad | Dif. | Formulación | Atribución preliminar | Dictamen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 0.327 | 0.327 | in² | -0.0 % | igual | coincide (redondeo o constantes) |  |
| w de la franja de alma | 1.889 | 1.889 | in | -0.0 % | igual | coincide (redondeo o constantes) |  |
| Fcrℓ de la franja, k = 0,43 (Ec. 1.1-4) | 3.846 | 3.839 | ksi | -0.2 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| λ de la franja (Ec. 1.1-3) | 2.49 | 2.492 | - | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| ρ de la franja (Ec. 1.1-2) | 0.366 | 0.3658 | - | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| b de la franja (Ec. 1.1-1) | 0.691 | 0.691 | in | -0.0 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Ae a 23,85 ksi (E3.1, 1.1.1) | 0.192 | 0.1922 | in² | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn = Ae·Fn con el Fn del Manual (Ec. E3.1-1) | 4.58 | 4.584 | kip | +0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Fcre, flexotorsión, propiedades promedio y β de 2024 | 42.52 | 41.96 | ksi | -1.3 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Fn con ese Fcre | 23.85 | 23.74 | ksi | -0.4 % | distinta: S100-12 vs S100-24 | coincide (redondeo o constantes) |  |
| Fn con Fcre·Ag/Anet (E3.1, p. 45) | 23.85 | 25.02 | ksi | +4.9 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |
| Pn de 2024 = Ae·Fn (Ec. E3.1-1) | 4.58 | 4.782 | kip | +4.4 % | distinta: S100-12 vs S100-24 | formulación distinta (primera instancia) |  |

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
| Ae a 16,3 ksi (E3.1) | 0.414 | 0.4137 | in² | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
| Pn = Ae·Fn con el Fn del Manual (Ec. E3.1-1) | 6.75 | 6.743 | kip | -0.1 % | igual salvo E, G (29 500 / 11 300 ksi vs 203 000 / 78 000 MPa) | coincide (redondeo o constantes) |  |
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
| coincide (redondeo o constantes) | 158 |
| formulación distinta (primera instancia) | 32 |
| sin explicar por E, G; revisar | 5 |
