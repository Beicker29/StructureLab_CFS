# Capítulo H: esfuerzos combinados (H1, H2, H3) (M6)

Interacción de miembros C y Z con labio, AISI S100-24, LRFD.

| Qué | Dónde |
| --- | --- |
| Fórmulas del capítulo H | `codes/aisi_s100_24/interaction.py` |
| B1, Pe1 y τb (C1) | `codes/aisi_s100_24/stability.py` |
| Momentos requeridos (M6-1) | `domain/stability.py` |
| Comprobaciones | `domain/interaction.py`; Maℓo en `domain/flexure.py` (`globally_braced_strength`) |
| Memoria (M6-5) | `reporting/`: `document.py` (contenido), `development.py` (desarrollo de cada comprobación), `text.py`, `pdf.py`, `glossary.py` |

**Estado:** interacción y memoria implementadas (2026-12-30).
**Oráculo:** H1.1, H1.2, H2, H3 y B1 (C1.2.1.1), 46 casos (`tests/oracles/chapter_h.py`, DC-10).

## Base normativa (transcrita de las imágenes de las páginas)

| Disposición | Contenido | Página |
| --- | --- | --- |
| C1, C1.1.1.1 | Segundo orden (P-Δ y P-δ) en las resistencias requeridas; si el análisis solo capta P-Δ, el momento se amplifica por B1 | 30, 31 |
| C1.1.1.3 | Rigidez reducida: 0,90 (a) y τb (C1.1.1.3-1, -2) (b); Py = Fy·Ag (C1.1.1.3-3) | 32 |
| C1.2.1.1 | B1 = Cm/(1 − αP/Pe1) ≥ 1 (C1.2.1.1-3); Cm = 1,0 conservador con carga transversal; Pe1 = π²kf/(K1L)² (C1.2.1.1-5); α = 1,00 en LRFD | 34 |
| H1.1 | Tracción y flexión: Mx/Maxt + My/Mayt + T/Ta ≤ 1 (H1.1-1); Mx/Max + My/May − T/Ta ≤ 1 (H1.1-2); Maxt = φb·Sft·Fy (H1.1-3b), φb = 0,90 | 69, 70 |
| H1.2 | Compresión y flexión: P/Pa + Mx/Max + My/May ≤ 1 (H1.2-1) | 70 |
| H2 | √[(M/Maℓo)² + (V/Va)²] ≤ 1 (H2-1), sin rigidizadores de cortante; Maℓo por F3 con Mne = My | 70, 71 |
| H3 | M ≤ Maℓo, P ≤ Pa y, con una sola alma, 0,91(P/Pn) + M/Mnℓo ≤ 1,33φ (H3-1b), φ = 0,90 | 71, 73 |

**No aplican:** H2-2 (rigidizadores de cortante), H3-2 (almas múltiples), H3-3 (dos Z anidadas) y el momento adicional de los
ángulos de H1.2. **H4** (flexión y torsión) llega con M8. El Apéndice 3, alternativa permitida a H1, no se usa.

## Decisiones (usuario, 2026-12-30)

| Id | Decisión |
| --- | --- |
| M6-1 | **Tipo de análisis declarado** en `etabs.analysis`, porque ETABS no lo exporta. `second_order`: P-Δ y P-δ ya están en los momentos. `p_delta`: solo P-Δ, y el repo amplifica M por B1, con Cm = 1,0, K1 = 1,0, la longitud del plano de flexión (Lx para Mx, Ly para My) y la rigidez 0,90·τb·EI. Si falta y hay compresión con flexión, H1 queda `INCOMPLETE`. Un análisis de primer orden no se admite: B2 necesita datos del piso |
| M6-2 | **Combinación a combinación, sin cruzar.** Cada fila de ETABS se comprueba con sus propios P, M y V. Max y Min no ocurren a la vez, así que no se mezclan sus valores |
| M6-3 | **H2 por planos.** M3 con V2 según la norma. M2 con V3 por análisis racional (A1.2.6(c)), con el Va de M5-6 |
| M6-4 | **H3-1b siempre.** No se usa la excepción para apoyos interiores de vigas continuas con almas múltiples |
| M6-5 | **Contenido de la memoria:** desarrollo completo solo del caso más desfavorable de cada comprobación, con ecuaciones, valores y página de la norma; tabla con la razón máxima de cada combinación; lista de los casos sin resultado y su motivo |
| M6-6 | **Contraste con ejemplos que usan CUFSM:** se comparan sus valores analíticos; los de franjas finitas se muestran como referencia |

**Límite de M6-2.** ETABS forma cada envolvente fuerza por fuerza: los P, M y V de una misma fila Max o Min tampoco tienen
que ser simultáneos. El resultado lo advierte. Para comprobar valores simultáneos hay que exportar las combinaciones sin envolver.

**Pw en envolventes (M5-1)** sigue la misma regla: el salto Max con Max y el Min con Min. En un apoyo intermedio de una
envolvente ese salto puede ser menor que la reacción real, porque los dos lados tampoco tienen que ser simultáneos. En los
extremos del elemento no hay salto y Pw es el |V2| de la fila.

## Comprobaciones

| Comprobación | Cuándo | Valor que decide |
| --- | --- | --- |
| `interaction_H1` | Axial con flexión, o flexión sobre los dos ejes | H1.1-1 y H1.1-2 con tracción; H1.2-1 en los demás casos |
| `interaction_H2_web` | M3 y V2 | H2-1 |
| `interaction_H2_flanges` | M2 y V3 | H2-1 (M6-3) |
| `interaction_H3` | M3 en un punto de apoyo declarado | El mayor de H3-1b y M/Maℓo |
| `interaction_H4` | Bu y flexión | `INCOMPLETE` (M8) |

- `demand` es el lado izquierdo de la ecuación que gobierna y `capacity` su límite. `result.expressions` trae todas.
- H1 usa las razones de las comprobaciones de compresión, tracción y flexión del mismo caso y método. Si una no tiene
  capacidad, H1 toma su estado (`INCOMPLETE` u `OUT_OF_METHOD_SCOPE`) y la nombra. Así se aplica la unión de filas de B4.1-1 (D12).
- H2 y H3 solo necesitan F3 (Maℓo): se calculan aunque la flexión quede `INCOMPLETE` por el distorsional (D8).
- B1 también amplifica el momento de la comprobación del capítulo F, de H2 y de H3 (C1.1.1.1).
- Si Pu alcanza Pe1 o Py, B1 no existe: H1 da `FAIL` con la razón Pu/Pe1 (o Pu/Py).
- Sft de H1.1-3b es el módulo de la fibra traccionada: Sx; en la C sobre y, el lado del alma si se comprimen los labios, y al revés.

**Responsabilidad del analista:** reducción de rigidez e imperfecciones (o cargas nocionales) en el modelo de ETABS (C1.1.1.2 y C1.1.1.3).

## Verificación propia

- Pruebas en `tests/test_interaction.py`: ecuaciones a mano, H1.1 cuando gobierna cada ecuación, B1 en los dos ejes,
  inestabilidad y bloqueos.
- Contraste con el Manual AISI 2013: H2 y H3 (II-1), H2 (II-15) y B1 con H1.2 (III-1) coinciden ([informe](validation-aisi-2013.md)).
- Contraste con Yu (2019): H3 en el Ejemplo 4.24 ([informe](validation-yu-2019.md)).

## Memoria de cálculo (M6-5)

`python -m cfs_design.run plantilla.json --report memoria.txt --pdf memoria.pdf`. El PDF necesita `fpdf2` (extra `[pdf]`).

- **No recalcula.** Cada paso muestra la ecuación, la sustitución y el valor que calculó el motor. Para eso el resultado trae ahora
  los valores intermedios: `terms` en `buckling`, `F2.elastic` en flexión y los datos de Mnℓo en `Malo`.
- **Sin sustitución (–):** Lcrd, las rigideces kφ del distorsional, kv de 2.3.4 y α del voladizo. La memoria da su valor, ecuación y página.
- **El estado no esconde fallas.** Si hay comprobaciones que no cumplen y además casos sin resultado, la memoria lo avisa al principio.
- **Pruebas** (`tests/test_reporting.py`): evalúan cada sustitución y la comparan con el valor del motor (0,1 %), y comparan la página
  de cada ecuación con la que cita `codes/`.
- **Idioma.** El motor escribe sus mensajes en inglés y `glossary.py` los traduce. Un mensaje sin traducción sale tal cual.

## Comparación con el oráculo (2026-12-30)

H1.1, H1.2, H2 y H3 coinciden (10⁻¹²). En B1 coinciden τb, la rigidez y Pe1. Diferencias, declaradas en `DIFFERENCES` de `tests/test_oracles.py`:

| Caso | Oráculo | Repo |
| --- | --- | --- |
| C1.2.1.1-02 | Cm = 0,4 por los momentos en los extremos: B1 = 1,000 | Cm = 1,0 (M6-1): B1 = 1,050 |
| C1.2.1.1-04 | Cm = 0,88: B1 = 1,087 | Cm = 1,0 (M6-1): B1 = 1,235 |

Con Cm = 1,0 el momento amplificado es igual o mayor, así que M6-1 es conservadora. **Casos sin código:** B2 y longitud efectiva (M6-1).
