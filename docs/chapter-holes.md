# Perforaciones del alma (M9)

Miembros C y Z con labio y una línea de perforaciones en el alma, en todos los capítulos a la vez.

| Qué | Dónde |
| --- | --- |
| Entrada | bloque `holes` y `web_crippling[].hole_distance` (`models.py`) |
| Sección neta | `sections/` (`SectionProperties.net`) |
| Fórmulas | `codes/aisi_s100_24/`: `appendix_1.py`, `appendix_2.py`, `compression.py`, `flexure.py`, `shear.py`, `web_crippling.py` |
| Cargas críticas | `buckling/analytical.py` y `buckling/fsm.py` |
| Límites de las perforaciones | `domain/holes.py` |
| Pruebas | `tests/test_holes.py`; oráculo `tests/oracles/holes.py` |

**Estado:** implementado (2026-12-31). **Oráculo:** 117 casos; el código coincide por completo en 97 y las diferencias de los otros 20 están
[declaradas](#comparación-con-el-oráculo).

## Base normativa (transcrita de las imágenes de las páginas)

| Disposición | Contenido | Página |
| --- | --- | --- |
| 2.3.1 | Pandeo global con propiedades promedio: X,prom = [Xg·(s − Lh) + Xneta·Lh]/s (2.3.1-9 a -16), y Cw de la sección neta. Con una sola perforación, s es la mitad de la longitud no arriostrada | 2-4, 2-5 |
| 2.3.2 | Pandeo local de la sección bruta y de la neta. Junto a la perforación, el alma es un elemento no rigidizado, y su esfuerzo se multiplica por Aneta/Ag o por Sfc,neta/Sfc | 2-10, 2-11 |
| 2.3.3.3 | Distorsional con el alma de espesor tr = t·(1 − Lh/Ldh)^(1/3), o 0 si Lh > Ldh; Ldh = mín(Lcrd, Lm, s) | 2-17 |
| E3.2 | Pnℓ, el menor de E3.2-1 con el menor Pcrℓ y de E3.2-3 con el Pcrℓ neto. Py,neta (E3.2-4) | 45 |
| E4 | Pnd por E4-4 | 47 |
| F3.2 | Mnℓ, el menor de F3.2-1 con el menor Mcrℓ y de F3.2-6 con el Mcrℓ neto. Mp,neta, My3,neta y My,neta (F3.2-7 a -9) | 53 |
| F4 | Mnd por F4-4 | 55 |
| E3.1, F3.1 | EWM: el Fn de la sección efectiva sale de Fcre·Ag/Aneta o de Fcre·Sfc/Sfc,neta | 45, 52 |
| 1.1.1 | Alma en compresión uniforme: circular por 1.1.1-1 y -2; las demás, dos franjas con k = 0,43 | 1-3 |
| 1.1.3 | Alma de la C con gradiente: dh/h < 0,38, como si no hubiera perforación; si no, la franja comprimida es no rigidizada (1.2.2(a)) | 1-6 |
| G3 | Cortante de la C: G2.1 con Vyh (G3-1 a -5) y Vcrh = αvh·Vcr (G3-6 a -8); dimensiones equivalentes en circulares y alargadas (G3-9, -10) | 58, 59 |
| G6 | Web crippling de la C sobre un ala: Rc·Pn, con Rc de G6-1 (extremo) o G6-2 (interior) | 65 |
| G8.1 | Torsión con Cw y ωn,máx de la sección neta | 68 |
| Commentary 2.2.7 | Franjas finitas con perforaciones | 2-17 a 2-20 |

## Decisiones

Todas aprobadas por el usuario (2026-12-31).

| Id | Decisión |
| --- | --- |
| M9-1 | **La Z solo donde la norma la cubre:** compresión y flexión por DSM, compresión por EWM, tracción y torsión. G3, G6 y 1.1.3 son de la C: en la Z, cortante, web crippling y flexión por EWM quedan `INCOMPLETE` |
| M9-2 | **Una línea de perforaciones iguales, centradas en el alma y sin rigidizar.** Fuera de los límites de cada disposición, `OUT_OF_METHOD_SCOPE` con la variable |
| M9-3 | **Puede haber una perforación en cualquier estación:** la plantilla no dice dónde está cada una |
| M9-4 | **1.1.3 literal:** con dh/h < 0,38 no se descuenta la perforación en flexión por EWM |
| M9-5 | **Propiedades promedio en los dos métodos.** No se usa el permiso de 2.3.1 (p. 2-5) de tomar la sección bruta en el EWM: da más resistencia y separaría la Fcre de los dos métodos |
| M9-6 | No se usa el permiso de E3.1 (p. 45) de ignorar las perforaciones en Ae cuando su longitud total no pasa de 0,015 de la longitud efectiva |
| M9-7 | **D3 toma la menor de las áreas:** la declarada en `tension.Anet_Ag` o la que deja la perforación |
| M9-8 | **Franjas finitas** según el Commentary 2.2.7: sección neta hasta la semionda Lh en el local, y tr en el distorsional |

**Lo que la norma no resuelve y apareció al implementar:**

| Id | Qué hace el código | Efecto |
| --- | --- | --- |
| M9-9 | **`a` de G3-8 en una fila de perforaciones.** La norma lo define como dos veces la distancia del extremo al centro de la perforación (p. 58). Para las del interior crece, y kv puede bajar: se toma el menor entre el de la primera y el límite a → ∞. Con `single: true`, solo el de la primera | Conservador. Con el punzonado típico, kv queda entre 0,65 y 0,97 del de la primera en los 125 perfiles del catálogo |
| M9-10 | **Pe1 de B1 con la inercia promedio.** C1.2.1.1 no habla de perforaciones; se usa la misma inercia que en 2.3.1 | En la C del ejemplo, Pe1 baja un 0,04 % sobre x y un 1 % sobre y |
| M9-11 | **tr puede subir Fcrd por encima del valor sin perforaciones.** tr reduce la rigidez elástica del alma y también la geométrica, que divide. La Ec. 2.3.3.3-1 no pone tope. **Fcrd se limita al valor sin perforaciones**, y la memoria avisa donde el tope actúa. El resultado reporta los dos: `reduced_web_MPa` y `without_holes_MPa` | Conservador. Actúa con `Lm` corto; tabla abajo |

**Alcance de M9-11.** Fcrd con tr entre Fcrd con t, antes del tope y por el método analítico, en los 125 perfiles del catálogo con perforaciones de 38,1 × 101,6 mm cada 609,6 mm:

| `Lm` | Compresión | Flexión sobre x | Perfiles en que sube (compresión; flexión) |
| --- | --- | --- | --- |
| no declarado (Lm = Lcrd) | 0,88 a 0,97 | 0,83 a 0,93 | 0; 0 |
| 300 mm | 0,88 a 1,08 | 0,83 a 1,02 | 93; 19 |
| 150 mm | 1,02 a 1,24 | 0,92 a 1,07 | 125; 90 |
| 100 mm (tr = 0) | 1,21 a 2,69 | 0,99 a 1,31 | 125; 123 |

El tope no está en el texto de la norma. El motivo es físico: una perforación no debe aumentar la carga crítica del miembro. La misma regla vale con
franjas finitas, aunque no actuó en las 24 combinaciones probadas (2 secciones C, 6 valores de `Lm`, compresión y flexión sobre x).

**Detalles de M9-8:**
- El Commentary pide restringir las deformaciones de la sección neta al pandeo local, sin decir cómo. **El código no añade ninguna restricción**:
  la carga solo puede salir menor, y es lo que hacen el Manual 2013 y Yu en los ejemplos de abajo.
- Si tr = 0, las franjas finitas no tienen alma: `INCOMPLETE`. El método analítico sí da resultado.

**Límites impresos en pulgadas y milímetros:** se cumplen si se cumple cualquiera de los dos valores (por ejemplo, 4,5 in = 114,3 mm y 114 mm).

**Vyh** no pasa de Vy. Las Ecs. G3-1 a G3-5 dan 1 hasta dh/h = 0,10; en circulares y alargadas se entra con la dimensión equivalente.

## Entrada

`holes`: `shape` (`circular`, `slotted` o `rectangular`), `dh`, `Lh` (no en circulares), `corner_radius` (solo rectangulares), `s` entre centros o
`single: true`, y `end_distance`, del extremo del miembro al borde de la primera perforación, en el extremo donde sea menor. En cada punto de
`web_crippling`, `hole_distance`: del borde del apoyo a la perforación más cercana. Vale 0 si se tocan y es negativa si la perforación entra en el
apoyo, caso que exige un rigidizador de apoyo (G6, p. 65) y queda `INCOMPLETE` (M5-5).

El ejemplo `viga_c_perforada_etabs.json` es la viga C de siempre con un punzonado de 38,1 × 101,6 mm cada 610 mm, medidas típicas de catálogos
norteamericanos: es un supuesto del ejemplo, no un dato del fabricante de `Sections.xlsx`. Frente a la viga sin perforar, la razón máxima en flexión
sobre x pasa de 0,164 a 0,251 y en cortante de 0,063 a 0,119.

## Comparación con el oráculo

Coinciden (10⁻¹²) todas las ecuaciones de la tabla de arriba, salvo el tope de M9-11. Diferencias, declaradas en `DIFFERENCES` de `tests/test_oracles.py`:

| Casos | Diferencia | Alcance |
| --- | --- | --- |
| section-01 a -08 | Zy: 10⁻¹⁰ o menos | Precisión numérica: el eje plástico cae dentro de una esquina |
| F3.1-02 a -04 | f2 del alma y lo que sale de él: 10⁻¹² | Precisión numérica: iteración del eje neutro |
| distortional-02 y -03 | M9-11: el oráculo aplica 2.3.3.3-1 literal, 470 y 628 MPa; el código limita a 451 y 387 MPa | `Lm` de 300 y 250 mm; el código da menos |
| local-01 a -07 | k del ala: 4 en el código (D6); el k de 1.3 en el oráculo, entre 15 y 37 % menor | Solo cambia el resultado en local-07, una Z con labio a 50° en la que el ala gobierna la sección bruta: Fcrℓ 7,3 % mayor en el código |

local-07 es una consecuencia de D6, que es anterior a M9 y no depende de las perforaciones.

**Lectura corregida por el oráculo:** el código trataba x = 0 en G6 como perforación dentro del apoyo. La norma mide x hasta el borde del apoyo, así
que 0 es válido (caso G6-04); ahora el código lo acepta.

## Contraste externo

| Ejemplo | Magnitud | Publicado | Repo |
| --- | --- | --- | --- |
| Manual 2013, III-2 | Ae a 23,85 ksi, in² | 0,192 | 0,1922 |
| Manual 2013, II-14 (franjas finitas) | Mcrℓ bruta; neta, kip·in | 17,6; 9,60 | 17,53; 9,54 |
| | Mcrd, kip·in; Lcrd, in; tr, in | 20,5; 16,6; 0,0311 | 20,89; 17,5; 0,0313 |
| Yu 2019, 4.11 (franjas finitas) | Mcrℓ bruta; neta, kip·in | 37,2; 19,9 | 37,06; 19,75 |
| | Mcrd, kip·in; tr, in | 37,4; 0,04016 | 37,35; 0,04015 |

III-2 está en [validation-aisi-2013.md](validation-aisi-2013.md), donde el usuario dirime. Con las reglas de 2024, su Pn sube 4,4 % (4,78 kip frente
a 4,58), porque Fn sale de Fcre·Ag/Aneta.

**Analítico frente a franjas finitas.** En la sección neta, el método analítico trata la franja junto a la perforación como una placa aislada y da
mucho menos que las franjas finitas: en II-14, Mcrℓ,neta = 4,54 kip·in frente a 9,54. Las dos vías son de la norma; la analítica es conservadora.

## Fuera de alcance

- Perforaciones en alas o labios, descentradas, rigidizadas, de varios tamaños o en varias líneas.
- G3 con rigidizadores transversales, G6 sobre dos alas (la norma no da Rc) y G7.
