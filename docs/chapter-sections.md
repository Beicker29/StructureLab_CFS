# Secciones (M1)

Propiedades de sección de miembros C y Z con labio (DC-9). Código en `src/cfs_design/sections/`.

**Estado:** implementado y verificado contra el catálogo y un control en forma cerrada.
**Oráculo:** 10 casos, 5 C y 5 Z (`tests/oracles/sections.py`, DC-10).
**Pendiente:** el contraste con el AISI Cold-Formed Steel Design Manual.

## Base normativa (AISI S100-24)

| Disposición | Página | Uso |
| --- | --- | --- |
| B5 Member Properties | p. 28 | Propiedades por "conventional methods of structural design" sobre la sección completa. S100-24 no da fórmulas de A, I, J ni Cw: el método es la decisión D1 |
| A1.3 Thickness | p. 7 | t = espesor de acero base, sin recubrimiento (`t_design_mm`, DC-7) |
| A1.3 Flat Width | p. 5 | Ancho de un elemento sin las esquinas, medido en su plano |
| B4.1, Tabla B4.1-1 y notas a–f | pp. 25–26 | Definen w, b, bo, d, do, h y R. M1 calcula las relaciones; los límites se comprueban en M3 |
| Apéndice 2, Ec. 2.3.1-6 | p. 2-3 | j (propiedad de asimetría) |
| Apéndice 2, Ec. 2.3.1-7 | p. 2-4 | ro = √(rx² + ry² + xo² + yo²) |
| F2.1 (Sf, Sfc) | pp. 48, 49 | Por eso se reporta Sy en las dos fibras de la C |
| F2.2 (Zf) | p. 50 | Módulo plástico, para Mp = Zf·Fy |

## Decisiones (aprobadas por el usuario el 2026-11-03)

| Id | Decisión |
| --- | --- |
| D1 | Método de las propiedades brutas, el mismo del catálogo. A, centroide, Ix, Iy, Ixy, Zx y Zy sobre el sólido exacto (tramos rectos y esquinas como sectores de anillo de radios R y R + t). J = A·t²/3. Cw, xo y j con la coordenada sectorial de la línea media (pared delgada, esquinas como arcos de radio R + t/2), todo referido al centroide de la línea media; xo se reporta respecto al centroide del sólido. Con R = 0 la esquina es en inglete (cuadrado t × t a 90°) y la línea media tiene vértice agudo |
| D2 | Ejes. x perpendicular al alma (eje de simetría de la C), y a lo largo del alma, x positivo del alma hacia las puntas de las alas. En la C, xo < 0. En la Z, ala superior hacia +x, con Ixy > 0. θp es el ángulo antihorario desde +x al eje principal mayor |
| D3 | Ángulo de labio. `lip_angle` en grados: obligatorio en la Z; en la C es 90° por definición y otro valor se rechaza. Interpretación de D y B (ver abajo) |
| D4 | Coherencia del catálogo. Las 125 filas se comparan en pytest contra el motor geométrico (±0,5 %). Si una fila se sale, se corrige el Excel, no el código |

### Interpretación geométrica

Se determinó contra `Sections.xlsx`, porque no está definida en otro lado.

- **C_LIPPED.** Labios a 90° hacia el otro ala; D es la dimensión exterior vertical del labio; B va hasta la cara exterior del labio.
- **Z_LIPPED.** Labio inclinado **hacia afuera** (alejándose del alma), a `lip_angle` del plano del ala.
  - B se mide desde la cara exterior del alma hasta la esquina exterior aguda entre ala y labio.
  - D se mide a lo largo de la cara exterior del labio desde esa esquina.
  - **Por qué esta:** otras lecturas (labio hacia adentro, D sobre la línea media o proyectado, B hasta la punta) se apartan del Excel entre 0,5 y 47 %.
- **xcent.** En la C, distancia del centroide a la cara exterior del alma. En la Z, distancia a la fibra más alejada en x.
- **Sy.** En la C, Sy = Iy/(B − xcent), que es Sy_tip, y también se reporta Sy_web = Iy/xcent. En la Z, Sy = Iy/xcent.

## Origen de cada propiedad (DC-7)

| Propiedad | Perfil de catálogo | Sección por geometría |
| --- | --- | --- |
| A, xcent, xo, J, Cw, j_asym, Ix, Iy, Ixy, Sx, Sy, rx, ry, ro | Excel | Motor geométrico |
| Sy_web, Sy_tip (C); I1, I2, θp (Z) | Derivadas de Ix, Iy, Ixy y xcent del Excel | Derivadas de las calculadas |
| Zx, Zy, ωn,máx (M8-12), anchos planos y relaciones de B4.1-1 | Motor geométrico con `t_design_mm` | Motor geométrico |

La propiedad de asimetría j (Ec. 2.3.1-6) se reporta como `j_asym`, para que no choque con
`J` en lectores de JSON que no distinguen mayúsculas (p. ej. `ConvertFrom-Json` de PowerShell).
El resultado trae `section.source` = `catalog` o `geometry`. Un perfil de catálogo sin
`t_design_mm` o una forma fuera de DC-9 dejan el miembro `INCOMPLETE`. Un nombre que no está
en el catálogo es una entrada inválida y sale con código 2.

**ωn,máx** (G8.1, p. 68) es el mayor |ωn| de la línea media de D1, con el polo en el centro de corte y media nula sobre el área. Se busca en los
extremos de cada tramo y arco y donde ω es estacionaria dentro de un arco. En los 125 perfiles gobierna la punta del labio. Contrastes en
[chapter-g.md](chapter-g.md#verificación).

## Verificación

| Prueba | Resultado (2026-11-03) |
| --- | --- |
| Motor geométrico contra las 125 filas del Excel | Máxima diferencia relativa: j 9,0·10⁻⁴; Cw 2,1·10⁻⁵; las demás ≤ 6,8·10⁻⁶ (redondeo a 6 cifras del Excel) |
| C de esquinas rectas (100 × 50 × 15 × 2), a mano con rectángulos | A, Ix, J, Zx, Zy, h, b y d exactos (≤ 10⁻⁹) |

- **Las 125 filas no son una validación normativa.** El Excel se calculó con el mismo método D1; la comparación solo muestra que el catálogo y el motor son coherentes entre sí.
- **Hipótesis sobre la diferencia en j (0,09 %):** el Excel podría haber integrado x³ y x·y² de otra forma. Con integrales sobre el sólido exacto la diferencia baja a 3,5·10⁻⁴, pero se conservó D1.
- **Hipótesis sobre Cw:** la de 2·10⁻⁵ podría venir de una discretización de las esquinas en el Excel.
- **El catálogo manda:** para perfiles de catálogo el motor usa los valores del Excel, así que estas diferencias no afectan el diseño.

## Comparación con el oráculo (2026-12-30)

El revisor recibió las definiciones D1 a D3, no los resultados. Coinciden (10⁻¹²) A, centroide, I, Ixy, S, r, xo, ro, J, Cw, j, Zx, ejes principales
de la Z, anchos planos y dimensiones de línea media. La única diferencia es numérica:

- **Zy**, hasta 2,7·10⁻¹¹ en 7 de las 10 secciones, cuando el eje plástico y corta una esquina: el repo integra esa parte por cuadratura.

**Lecturas del revisor:**

- Ninguna de las definiciones contradice la norma. B5 no da fórmulas; el oráculo verifica el cálculo con D1 a D3, no que D1 sea la única opción válida.
- Con esquinas agudas en la línea media, Cw cambiaría entre 0,7 y 14,6 %; xo, hasta 1,05 %, y j, hasta 0,85 %. El repo usa esquinas en arco (D1).
- j sobre el sólido en vez de la línea media cambia 0,03 % como máximo.
- La norma no fija el sentido de x, del que depende el signo de xo y j. En 2.3.1.2.2-1 no importa (usa |j|); en 2.3.1.2.5-1, que el repo no usa, sí.
- Sfc está definido en la p. 48.

**Sin caso en el oráculo:** R = 0 (esquina en inglete). Solo lo cubre el control a mano de la verificación.

## Contraste con el Manual AISI 2013 (2026-12-30)

Las 115 secciones legibles de las Tablas I-1 (55 C) e I-4 (60 Z), en [validation-aisi-2013.md](validation-aisi-2013.md). No se cambió
ninguna fórmula ni ningún valor por este contraste.

- **Coinciden** A, I, Ixy, S, r, x̄, J, ejes principales y θ: diferencia media ≤ 0,10 % y máxima 0,61 %, con tres cifras impresas.
- **Difieren** Cw (media −6,0 % en C y −1,7 % en Z), j (−4,3 %), m (−0,9 %) y xo (−0,6 %).
- **Causa en la C:** el Manual usa esquinas rectas en m y Cw, y en j las combina con el centroide y el Iy de la sección redondeada
  (pp. I-49 y I-50). Con sus fórmulas se reproducen sus valores (Cw 0,35 %, j 0,22 %, xo 0,40 % como máximo). El repo redondea (D1).
- **Causa en la Z:** esquinas rectas en Cw (p. I-55). El resto de la diferencia (≤ 0,6 %) se atribuye, como hipótesis, al labio impreso
  con dos decimales: con 0,9555 in en vez de 0,960 in en las fórmulas del Manual, los valores de t = 0,085 in fuera del redondeo bajan de 79 a 12 de 168.
- **Medidas de la Z:** la figura 3.3.4-1 (p. I-53) mide B y el labio hasta el vértice exterior, como el repo.

Efecto en el pandeo global elástico de usar D1 en vez de Cw, j, xo y ro del Manual, con longitudes no arriostradas iguales de 1 a 5 m:

| Magnitud | Repo respecto al Manual |
| --- | --- |
| C, Pcre por flexotorsión | −6,9 a −3,6 % |
| C, Mcre sobre x | −3,7 a −2,1 % |
| C, Mcre sobre y, alma comprimida | −7,0 a −2,1 % |
| C, Mcre sobre y, labios comprimidos | −3,4 a **+2,4 %** |
| Z, Mcre sobre x | −1,9 a −0,4 % |

**Dictamen del usuario (2026-12-31):** se mantienen las esquinas redondeadas (D1) y las diferencias en Cw, m, xo y j quedan aceptadas como
explicadas. Con esto M1 se cierra.

D1 da menos resistencia elástica que el Manual, salvo con los labios comprimidos y longitudes grandes. S100-24 no fija la geometría de
las esquinas.

## Pendiente

- Página I-21 del Manual (7CS2.5, 6CS y 4CS), que falta en el PDF; Tabla I-2 (C de entramado), sin transcribir.
- Hoja Notas del Excel: sigue citando la hoja `Acesco_publicado`, que no existe, y el "Pendiente de criterio" del espesor de los PAG. Es informativa y no afecta el cálculo.
