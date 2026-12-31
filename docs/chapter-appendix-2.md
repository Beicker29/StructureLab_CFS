# Apéndice 2: pandeo elástico analítico (M2) y por franjas finitas (M8a)

Cargas críticas elásticas de miembros C y Z con labio por AISI S100-24, Apéndice 2.3.

| Qué | Dónde |
| --- | --- |
| Fórmulas | `codes/aisi_s100_24/appendix_2.py`; coeficientes k en `appendix_1.py` |
| Selección según forma y eje | `buckling/analytical.py` |
| Franjas finitas (`buckling.source: fsm`, extra `[fsm]`) | `buckling/fsm.py` |
| Salida | Bloque `buckling` del resultado, a nivel de miembro |

**Estado:** implementado (2026-11-03).
**Oráculo:** 2.3.1, 2.3.2, Tabla 2.3.3-1, 2.3.3 y 2.3.4 en verde, 111 casos (`tests/oracles/appendix_2.py`, DC-10). Las
franjas finitas (M8a) dan el contraste con CUFSM: [más abajo](#franjas-finitas-m8a).

## Base normativa

Las ecuaciones de 2.3.3 y las del Apéndice 1 salían ilegibles como texto, así que se transcribieron sobre imágenes de las páginas del PDF.

| Disposición | Ecuaciones | Página |
| --- | --- | --- |
| Constantes | E = 203 000 MPa, G = 78 000 MPa (2.3.1); μ = 0,30 (Symbols) | 2-3; xxxii |
| 2.1 Conversión | Pcr = Ag·Fcr (2.1-1); Mcr = Sfc·Fcr (2.1-2) | 2-1 |
| 2.3.1 Global | Pex, Pey, Pt, β (2.3.1-1 a -4) | 2-3 |
| 2.3.1.1 Compresión | Fcre (2.3.1.1-1); flexión (2.3.1.1.1-1); flexotorsión de la C (2.3.1.1.2-1); torsión de la Z (2.3.1.1.3) | 2-5, 2-6 |
| 2.3.1.2 Flexión | Fcre = Mcre/Sfc (2.3.1.2-1); C sobre x (2.3.1.2.1-1); C sobre y (2.3.1.2.2-1, con Cs·\|j\|); Z sobre x (2.3.1.2.3-1) | 2-7, 2-8 |
| 2.3.2 Local | Fcr de placa (2.3.2.1-2 / 2.3.2.2-2); Pcr (2.3.2.1-1); Mcr (2.3.2.2-1) | 2-10, 2-11 |
| Apéndice 1 | k = 4 (1.1); 0,43 (1.2.1); Ecs. 1.1.2-2 y 1.1.2-8; Ecs. 1.2.2-2 y 1.2.2-3 | 1-1, 1-4, 1-9, 1-10 |
| Tabla 2.3.3-1 | Columnas C y Z como funciones separadas | 2-12 |
| 2.3.3.1 Distorsional, compresión | 2.3.3.1-1 a -7 | 2-13, 2-14 |
| 2.3.3.2 Distorsional, flexión | Caso (a), eje ⟂ alma: 2.3.3.2-1 a -7. Caso (b), eje ∥ alma con alma en tracción: 2.3.3.2-8 a -11 | 2-14 a 2-16 |

**Ecuaciones parecidas que no se fusionan:**

- **k̃φfg:** la de compresión (2.3.3.1-5) tiene un término (x_of − x_hf)²(I_xyf/I_yf)² que la de flexión (2.3.3.2-6) no tiene.
- **k̄φwe:** la de compresión (2.3.3.1-4) no depende de L_d y la de flexión (2.3.3.2-5) sí.

## Decisiones (aprobadas por el usuario el 2026-11-03)

| Id | Decisión |
| --- | --- |
| D5 | Propiedades del ala. Tabla 2.3.3-1 con dimensiones de línea media (b_mid, d_mid, h_mid de `section.elements`, la línea media con esquinas agudas) y sin radio de esquinas; columnas C y Z como funciones separadas. ho = H (alma de fuera a fuera) |
| D6 | Coeficientes k del pandeo local. Ala k = 4; labio 0,43 o Ec. 1.2.2-2/-3 según el gradiente; alma 4 o Ec. 1.1.2-2. **Condición del usuario:** k = 4 en el ala supone que el labio la sostiene como un apoyo simple. Si el labio no alcanza para eso, la falla es distorsional y se calcula aparte (2.3.3); el pandeo local no la cubre |
| D7 | k̄φ = 0 y β = 1,0 si no se dan (2.3.3.1, 2.3.3.2 y Ec. 2.3.3.2-3 los permiten como valores conservadores), y se reportan siempre en el resultado. Cb es obligatorio (AGENTS.md). `Lm` va en `buckling` porque lo usa también el distorsional en compresión. Sin Lm se toma Lm = Lcrd y se reporta en `Lm_source`: por la definición de Lm en 2.3.3 si k̄φ > 0, o por D14/DC-12 (caso conservador) si no. Hasta M3, Lm era obligatorio |
| D8 | Quedan `INCOMPLETE`: la Z alrededor de y (global, local y distorsional) y el distorsional de la C alrededor de y con el alma comprimida. El distorsional de la Z alrededor de x sí se calcula (ver la verificación abajo) |
| D9 | Vcr pasa a M5, junto con G2.3 y la Ec. 2.3.4-2. Hecho: `buckling.shear`, ver [chapter-g.md](chapter-g.md) |
| D10 | Z en compresión: 2.3.1.1.3, mínimo entre Pt y el pandeo por flexión sobre x e y, más el pandeo sobre el eje principal menor (I2) con max(KxLx, KyLy), según 2.3.1.1.1 |
| D11 | Mcrl. Cada placa con su k según el gradiente de esfuerzos de la sección bruta, evaluado sobre la línea media en los extremos de cada tramo plano. Su Fcr en el punto más comprimido se extrapola linealmente a la fibra extrema comprimida (User Note de 2.3.2.2) y gobierna el menor. Un ala con una parte en tracción se trata con la Ec. 1.1.2-2. Un labio con tracción queda `INCOMPLETE` |

### Verificación pedida en D8: la columna Z de la Tabla 2.3.3-1 con labios a 45° y 60°

- **Specification:** la sección 2.3.3 y la Tabla 2.3.3-1 (pp. 2-11 a 2-16) no limitan el ángulo θ. La columna Z es general en θ.
- **Commentary:** el límite 45° ≤ θ ≤ 90° (pp. 2-43, 2-44) es solo del "Simplified Method", que no se usa.
- **Apéndice 1.3:** el límite 140° ≥ θ ≥ 40° es de EWM.
- **Convención de la tabla:** labio hacia afuera y θ medido desde el plano del ala, la misma geometría de M1. Desarrollar x_hf con esa convención da la fórmula de la tabla, y con θ = 90° la columna Z reproduce la columna C (prueba `test_z_column_of_table_2_3_3_1_at_90_degrees_equals_c_column`).

## Salida

```text
buckling.compression                 global (Pcre, modo), local (Pcrl, elemento que gobierna), distortional (Pcrd, Lcrd, Ld)
buckling.flexure_x                   global (Mcre), local (Mcrl), distortional (Mcrd, ξweb, β)
buckling.flexure_y_tips_compression  solo la C: labios comprimidos (Cs = −1; distorsional caso b)
buckling.flexure_y_web_compression   solo la C: alma comprimida (Cs = +1; distorsional INCOMPLETE)
```

- **Unidades:** fuerzas en kN, momentos en kN·m, esfuerzos en MPa y longitudes en mm.
- **Supuestos:** el resultado trae `k_phi` y `beta_distortional` con su origen.
- **Valores bloqueados:** si a un valor le falta un dato o está fuera del alcance, trae `error` en lugar de `value`; los demás valores se calculan igual.

## Lecturas del revisor independiente (2026-12-30)

El revisor leyó el PDF sin ver el código ni este documento. **Coincide** con D5 (línea media, sin radio, ho exterior), D8, D11 y el signo de Cs.
Además señaló:

| Punto | Página | Qué hace el repo |
| --- | --- | --- |
| Con rigidez continua (kφ > 0), Lm = Lcrd | 2-14 | Texto literal desde A2-1 (abajo). Antes, con kφ > 0 y Lm < Lcrd, usaba Lm |
| k̃φfg en flexión (2.3.3.2-6) no lleva el término (x_of − x_hf)²(I_xyf/I_yf)², que sí está en compresión | 2-15 | Texto literal. Con el término, Mcrd de las Z del catálogo bajaría entre 0,6 y 2,5 %, y la resistencia hasta 0,6 % |
| I_xyf de la columna Z omite el producto de inercia propio del labio inclinado | 2-12 | Texto literal. Con él, Pcrd y Mcrd de las Z del catálogo bajarían entre 1,5 y 3,5 %, y la resistencia hasta 1,4 % |
| Eje principal menor de la Z: longitud máxima entre arriostramientos adyacentes, en cualquier dirección | 2-6, 2-30 | max(KxLx, KyLy) (D10): igual o conservador |

**No comparado con el oráculo:** β de la Ec. 2.3.3.2-3 y Mcre de la Ec. 2.3.1.2.3-2, que el repo no usa (D7: β = 1,0).

## A2-1: Lm con rigidez rotacional continua (aprobada por el usuario el 2026-12-30)

- **Problema:** un miembro puede declarar a la vez kφ > 0 y restricciones discretas con Lm < Lcrd.
- **Norma (p. 2-14):** Ld es el mínimo entre Lcrd y Lm, y para alas con rigidez rotacional continua Lm = Lcrd.
- **Decisión:** texto literal. Con kφ > 0, Lm = Lcrd en compresión y en flexión, y un Lm declarado menor no se usa. `Lm_source` lo reporta y la
  memoria lo avisa.
- **Alternativas descartadas:** sumar los dos beneficios (lo que hacía el repo) y tomar el mayor de los dos cálculos por separado. Las dos son
  interpretaciones, no texto de la norma.

Efecto en los 125 perfiles del catálogo (DSM, Lx = 3000, Ly = Lz = 1000 mm), respecto al cálculo anterior:

| kφ (N·mm/mm/rad) | Lm (mm) | Mcrd media / peor | φMn media / peor |
| --- | --- | --- | --- |
| 400 | 300 | −33,3 / −78,4 % | −4,6 / −18,4 % |
| 1500 | 300 | −24,2 / −71,5 % | −2,3 / −15,7 % |
| 400 | 500 | −6,0 / −45,9 % | −0,9 / −11,4 % |

φPn no cambia en estos casos, aunque Pcrd sí baja: gobierna otro modo. En columnas cortas (Lx = Ly = Lz = 600 mm, kφ = 400, Lm = 0,5·Lcrd) baja
hasta 5,6 %.

**Limitaciones:**

- No es el mejor modelo físico: añadir rigidez no puede bajar la carga crítica, y sin embargo, con kφ = 400 y Lm = 300,
  98 de los 125 perfiles dan menos φMn que declarando solo Lm.
- **No es siempre conservadora.** La Lcrd de la norma no depende de kφ, y con kφ alto la semionda crítica real es más corta. Frente al mínimo de
  Fcrd en Ld entre 0,3·Lcrd y Lcrd, φMn queda por encima hasta 1,4 % (kφ = 400), 3,1 % (1500) y 3,6 % (4500); Mcrd, hasta 4, 27 y 76 %; φPn,
  hasta 0,4 %. Viene de la formulación de la norma y ocurre también sin declarar Lm. Con Lm poco menor que Lcrd (0,8·Lcrd), φMn puede quedar
  hasta 3,6 % por encima de la regla anterior.
- La norma no dice qué hacer si hay a la vez restricción continua y discreta; el Commentary (pp. 2-43 a 2-45) tampoco. El revisor lo señaló.
- Con kφ > 0 y Lm > Lcrd, el oráculo usa Lm = Lcrd también en β (Ec. 2.3.3.2-3; casos 2.3.3.2-30 y -31). No afecta al repo, que toma β = 1,0 (D7).
- Si hay revestimiento y se declara solo Lm (kφ = 0), el repo no puede detectarlo. Usar Lm < Lcrd en ese caso es criterio del ingeniero.

## Verificación propia

| Prueba | Qué comprueba |
| --- | --- |
| Tabla 2.3.3-1: Z con θ = 90° contra C | Coherencia de la transcripción (≤ 10⁻¹²) |
| Tabla 2.3.3-1, columna C | A_f, J_f, x_of, x_hf, y_of calculados a mano |
| 2.3.3.1-5 contra 2.3.3.2-6 | La diferencia es exactamente el término extra |
| Lcrd (2.3.3.1-7) | Fcrd(Lcrd) ≤ Fcrd(0,8·Lcrd) y Fcrd(1,25·Lcrd) |
| Pcre | Modo mínimo; Pey cerrado con Ly largo; Pft ≤ Pex en la C; eje principal menor en la Z |
| Local | k = 4 / 4 / 0,43 en compresión; k = 24 en el alma con flexión pura (ψ = 1) |
| Bloqueos | Lm, Cb o Lz faltantes bloquean solo su valor; D8 |

**Ejemplo C** (203,2 × 63,5 × 15,9 × 1,519, R = 3,2, Lm = 1000):

| Valor | Resultado |
| --- | --- |
| Fcrd en compresión | 127 MPa (Lcrd = 604 mm) |
| Fcrd en flexión x | 283 MPa (Lcrd = 546 mm) |
| Fcrl en compresión | 45 MPa (alma) |
| Fcrl en flexión x | 284 MPa (alma) |


## Franjas finitas (M8a)

Con `buckling.source: fsm`, los pandeos **local y distorsional** salen de la curva de pandeo por franjas finitas (Apéndice 2, 2.2, p. 2-2).
El global y el cortante siguen siendo analíticos: 2.1 (p. 2-1) permite combinar soluciones. Se instala con `pip install -e ".[fsm]"`.

### Decisiones (aprobadas por el usuario el 2026-12-30)

| Id | Decisión |
| --- | --- |
| M8-1 | pyCUFSM 0.2.0 como extra opcional `[fsm]`, con NumPy 2.2.6 y SciPy 1.15.3 fijados. Sin el extra, `fsm` da `INCOMPLETE` |
| M8-2 | Global y cortante, analíticos. El global de la Z sobre y sigue `INCOMPLETE` |
| M8-3 | Si la curva no tiene mínimo distorsional, la semionda sale del método restringido (cFSM) y la carga se lee en la curva completa (Commentary 2.2.3 y 2.2.4). Si tampoco hay, `INCOMPLETE`. Una semionda declarada solo se usa donde no hay mínimo |
| M8-4 | Esquinas redondeadas (D1). Agudas, solo para hallar la semionda de M8-3 |
| M8-5 | El usuario elige `analytical` o `fsm` por miembro; el motor nunca toma el más favorable |
| M8-6 | kφ, como resorte en la unión ala/alma. Con Lm < Lcrd, la carga se lee en Lm. A2-1 vale igual |

M8-10 está [más abajo](#la-c-con-el-alma-comprimida). M8-7 a M8-9 (bimomento Bu, G8.1 y H4) son de la torsión ([chapter-g.md](chapter-g.md#torsión-g8-m8b)).

### Cómo se calcula

- **Malla:** 4, 6, 12, 6 y 4 franjas en labio, ala, alma, ala y labio, y 4 por esquina (49 nodos). Refinarla cambia ≤ 0,5 %.
- **Extremos:** simplemente apoyados, con una semionda. Es la curva que usa la norma (Commentary 2.2.5, p. 2-14).
- **Local:** mínimo con semionda ≤ máx(H, B), sin contar kφ. Si no hay mínimo ahí, se toma la ordenada en máx(H, B), que es una cota
  inferior (`lower_bound`). Pasa en flexión en 10 perfiles robustos, donde el pandeo local casi no reduce.
- **Distorsional:** mínimo con semionda > máx(H, B); si no hay, M8-3 (`constrained`).
- `length_source` dice de dónde sale cada semionda, y la memoria lo escribe.

**Qué se usa de pyCUFSM: solo sus matrices de rigidez.** La versión 0.2.0 tiene errores en otras partes, y el repo no las usa:

| Función | Error | En el repo |
| --- | --- | --- |
| `y_dofs` | El alabeo unitario confunde el nodo 0 con «no visitado» y no avanza | Base propia del método restringido |
| `constr_xz_y` | Pierde el sentido de la segunda placa (`elem2 == 1` en vez de su bandera): desplaza mal las esquinas | Ídem |
| `cutwp` | Ixy | No se necesita |
| `spring_assemble` | Desfase de índices | Resorte propio, igual a MATLAB (1,4·10⁻⁷) |

La primera versión de este módulo usó `y_dofs` y `constr_xz_y` y dio semiondas restringidas equivocadas, con Pcrd hasta un 5 % menor. Se
detectó porque el modo puro del ejemplo del Commentary daba 17 en vez de 2,33. La base propia se comprueba con la solución clásica.

### Resultados contra las referencias

`tests/fixtures/fsm/cufsm.json` congela las curvas de los ejemplos de MATLAB CUFSM y de pyCUFSM (`tests/oracles/_cufsm.py`, con las
versiones). Ningún valor se ajustó.

| Referencia | Referencia → repo |
| --- | --- |
| 9 curvas de MATLAB CUFSM, mismos nodos y esfuerzos (una con resorte) | Diferencia relativa ≤ 2,6·10⁻⁷ |
| 2 ejemplos de pyCUFSM | ≤ 10⁻⁸. **No es independiente:** son las mismas matrices |
| Global puro (3 modos de columna) contra la solución clásica con E/(1 − μ²) | ≤ 0,5 % en flexión y flexotorsión con L = 60 y 120 in |
| Commentary, Fig. C-2.2.4-1 (600S137-54, P + M1 + M2) | LFℓ 1,08 → 1,08; LFd 1,45 → 1,455; mínimo del modo puro ≈ 2,33 → 2,32 |
| Guía DSM 2006, 9CS2.5×059, P | Local 0,12 → 0,124; distorsional 0,27 → **0,278** |
| Guía DSM 2006, 9CS2.5×059, Mx | Local 0,67 → 0,670; distorsional 0,85 → 0,852 |
| Guía DSM 2006, 8ZS2.25×059, P | Local 0,16 → 0,157; distorsional 0,29 → 0,286 |
| Guía DSM 2006, 8ZS2.25×059, Mx | Local 0,85 → 0,848; distorsional 0,77 → 0,769 |
| Manual 2013, Ej. II-5 y III-3, Fcrd por CUFSM (ksi) | 51,5 → 51,55; 55,5 → 55,4 |
| Manual 2013, Ej. II-15, Mcrℓ (kip·in) | 85,5 → 84,4 (−1,3 %) |
| Yu 2019, Pcrd por CUFSM (kip) | 62,07 → 61,6 (−0,8 %) |

**Diferencia por conocer:** el distorsional de la 9CS2.5×059 en compresión no tiene mínimo y depende de la semionda. La Guía lee 28,5 in y
ahí el repo da su mismo 0,27. El método restringido da 31,0 in y 0,278: 3 % más que la Guía y 7 % más que el 0,26 del Commentary (p. 2-5).

### Frente al Apéndice 2.3 analítico (125 perfiles)

Franjas finitas / analítico, mínimo – media – máximo:

| Carga | C | Z |
| --- | --- | --- |
| Pcrℓ | 1,06 – 1,24 – 1,36 | 1,19 – 1,28 – 1,36 |
| Pcrd | **0,85 – 0,94 – 1,03** | **0,85 – 0,95 – 1,04** |
| Mcrℓ, eje x | 0,53 – 0,97 – 1,18 | 0,65 – 1,01 – 1,18 |
| Mcrd, eje x | 1,06 – 1,10 – 1,13 | 1,02 – 1,05 – 1,07 |
| Mcrℓ y Mcrd sobre y, labios comprimidos | 0,51 – 0,77 – 1,12 y 1,07 – 1,12 – 1,16 | sin analítico |

- **El Pcrd analítico queda por encima del numérico** en la mayoría de los perfiles, hasta un 18 % (1/0,85). En esos perfiles la fórmula
  no es la opción conservadora.
- Los Mcrℓ bajos son de los perfiles más gruesos; en 10 de ellos es la cota inferior. No bajan φbMnx en ninguno.
- La semionda restringida se usa en compresión en 29 C y 22 Z.

En resistencia (SS Grade 50 Class 1, Lx = 3 m, Ly = Lz = 1 m, Cb = 1), φPn sube entre 0 y 13 % (media 7 %) y φbMnx, entre 0,5 y 6 % (media 2 %).
Con esas
longitudes casi nunca gobierna el distorsional en compresión. En columnas cortas (Lx = Ly = Lz = 600 mm) sí: φPn va de −3,6 % (PAG
Z254x67x18-1.5) a +12,5 %, y **en 10 de las 49 Z baja**, porque el Pcrd analítico es mayor que el numérico.

### La C con el alma comprimida

Los modos distorsionales puros no tienen carga crítica positiva en ninguna semionda: con el alma comprimida, el borde libre de las alas y
los labios están en tracción. La curva completa tampoco tiene ese mínimo en ninguno de los 76 perfiles C. El Commentary admite que «for some
members, distortional buckling may not occur» (p. 2-2).

**M8-10 (aprobada por el usuario el 2026-12-31):** si el factor de los modos distorsionales puros no es positivo en ninguna semionda del barrido
(0,25·B a 15 veces la mayor dimensión), el resultado dice `occurs: false`, F4 no limita y φbMn es el menor de F2 y F3. La memoria lo escribe.
Es una interpretación apoyada en el Commentary, no un artículo de la Specification.

- Si el modo existe pero no tiene mínimo, sigue `INCOMPLETE` (M8-3).
- Si se declara `distortional_half_wavelength`, se lee la curva en esa semionda, como en M8-3: sería la carga de otro modo, más conservadora.
- Con `analytical` el caso sigue `INCOMPLETE` (D8), porque ahí no se demuestra.

### Límites

- Solo C y Z con labio; las perforaciones, en [chapter-holes.md](chapter-holes.md) (M9-8). Sin gradiente de momento: β no se aplica a la carga por franjas finitas (conservador, D7).
- No predice el pandeo por cortante (Commentary 2.2.6, p. 2-15).

## Pendiente

- Global de la Z alrededor de y (2.3.1.2.5 biaxial).
- Labio con tracción en el pandeo local analítico (Ecs. 1.2.2-4/-5 y el caso del borde apoyado comprimido); con `fsm` sí se calcula.
- A2-1 con restricción continua y discreta a la vez: con `fsm`, el resorte ya acorta Lcrd, y leer además en Lm daría una carga mayor.
