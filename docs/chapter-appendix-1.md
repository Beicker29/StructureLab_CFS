# Apéndice 1: ancho efectivo (EWM) (M7)

Resistencia con pandeo local de la C y la Z con labio por el Método del Ancho Efectivo, AISI S100-24.

| Qué | Dónde |
| --- | --- |
| Fórmulas del Apéndice 1 | `codes/aisi_s100_24/appendix_1.py` |
| Pnℓ (E3.1) y Mne, Mnℓ (F2.1, F3.1) | `codes/aisi_s100_24/compression.py`, `codes/aisi_s100_24/flexure.py` |
| Propiedades de la sección efectiva | `sections/effective.py` |
| Ancho efectivo de cada elemento e iteración del eje neutro | `domain/effective_width.py` |
| Comprobaciones | `domain/compression.py`, `domain/flexure.py` |
| Límites de la Tabla B4.1-1, columna EWM | `domain/applicability.py` |

**Estado:** implementado (2026-12-30).
**Oráculo:** 67 casos del Apéndice 1 (`tests/oracles/appendix_1.py`), 3 de E3.1 y 14 de F2.1 y F3.1 (DC-10). Diferencias, abajo.

## Base normativa (transcrita de las imágenes de las páginas)

| Disposición | Ecuaciones | Página |
| --- | --- | --- |
| 1.1(a) | b = ρw (1.1-1); ρ = 1 si λ ≤ 0,673, ρ = (1 − 0,22/λ)/λ si no (1.1-2); λ = √(f/Fcrℓ) (1.1-3); Fcrℓ = k·π²E/[12(1 − μ²)]·(t/w)² (1.1-4) | 1-1 |
| 1.1.2(a)(1), alma con gradiente | ψ = \|f2/f1\| (1.1.2-1); k = 4 + 2(1 + ψ)³ + 2(1 + ψ) (1.1.2-2); b1 y b2 según ho/bo ≤ 4 (1.1.2-3 a -5) o > 4 (1.1.2-6, -7) | 1-4 |
| 1.2.1, labio en compresión uniforme | k = 0,43 | 1-9 |
| 1.2.2(a)(1), labio con gradiente | k = 0,578/(ψ + 0,34) (1.2.2-2) | 1-9 |
| 1.3(a), ala con labio | b1 y b2 (1.3-1, -2, -4, -5); ds (1.3-3, -6); S (1.3-7); Ia (1.3-8); RI (1.3-9); Is (1.3-10); n (1.3-11); k de la Tabla 1.3-1, para D/w ≤ 0,8 y 140° ≥ θ ≥ 40° | 1-12, 1-13 |
| E3.1 | Pnℓ = Ae·Fn ≤ Pne (E3.1-1), con Ae al esfuerzo Fn; φc = 0,85 | 44, 45 |
| F2.1 | Mne = Sfc·Fn ≤ My (F2.1-1); Fn según Fcre: Fy, tramo inelástico o Fcre (F2.1-3 a -5) | 48, 49 |
| F3.1 | Mnℓ = Sec·Fn ≤ Set·Fy (F3.1-1); φb = 0,90 | 51 |
| E4, F4 | El distorsional es el mismo del DSM | 46, 54 |
| Tabla B4.1-1, columna EWM | b/t ≤ 90 con Is ≥ Ia, 60 si no; R/t ≤ 10; Fy ≤ 552 MPa; el resto, como en DSM | 25, 26 |

## Decisiones (aprobadas por el usuario el 2026-12-30)

| Id | Decisión |
| --- | --- |
| M7-1 | **Sin flexión sobre y por EWM.** El Apéndice 1 no da el ancho efectivo de un ala con labio bajo gradiente: 1.3 pide compresión uniforme y 1.1.2(a)(1) es solo para almas. Flexión sobre y queda `INCOMPLETE` por EWM. La C la da el DSM; la Z sigue bloqueada (D8) |
| M7-2 | **Sin reserva inelástica del EWM** (F2.1.1, F3.1.1). En alas con rigidizador de borde Cy = 1, así que no aporta. Sale de la hoja de ruta |
| M7-3 | **Fuera de alcance:** 1.4 (rigidizadores intermedios) y el ancho efectivo para servicio (1.1(b)) |
| M7-4 | **Límite de b/t:** 90 o 60 según Is ≥ Ia, con Ia al esfuerzo f = Fy |
| M7-5 | **Desplazamiento del centroide en compresión:** se reporta y no se añade P·e |
| M7-6 | **Errata probable en 1.3** (p. 1-13): remite a la "Section 1.1.1", que es de elementos con agujeros. Se usa 1.1(a) |

Fuera de los límites (R/t > 10; con w/t > 0,328·S, también D/w > 0,8 o θ fuera de 40° a 140°, OR-1): `OUT_OF_METHOD_SCOPE`.

**Efecto de M7-1.** Con `method: EWM` o `both`, todo caso con M2 ≠ 0 queda `INCOMPLETE`, también en H1 y en H2 de las alas. Si el
miembro tiene M2, usar `DSM`.

## Cálculo

1. **Compresión.** Cada elemento al esfuerzo uniforme Fn de E2. Ae es Ag menos las franjas no efectivas.
2. **Flexión sobre x.** La fibra comprimida extrema está a Fn, y con ese esfuerzo se calcula el ala. Los esfuerzos del labio y del alma
   salen del eje neutro de la sección efectiva, que se busca por iteración hasta un cambio menor que 10⁻¹² de H.
3. **Esquinas:** siempre efectivas.
4. **Alma:** si b1 + b2 alcanza la altura comprimida, es totalmente efectiva.
5. **Punto de partida:** A e Ix brutas de la sección (catálogo o geometría, DC-7). Una sección totalmente efectiva da las propiedades brutas.

## Comparación con el oráculo (2026-12-30)

Los valores calculados coinciden (10⁻¹²), incluidas 12 secciones C y Z completas: anchos efectivos, eje neutro, Ae, Sec, Set y resistencias.
Los casos que no coinciden están declarados en `DIFFERENCES` de `tests/test_oracles.py`:

| Caso | Oráculo | Repo | Alcance |
| --- | --- | --- | --- |
| section-08, section-12 | Eje neutro convergido a 10⁻⁴² mm | Convergido a 10⁻¹² de H | Valores intermedios del alma difieren 2·10⁻¹²; la resistencia coincide |

**OR-1 (aprobada por el usuario el 2026-12-30).** El oráculo mostró (caso 1.3-04) que el repo exigía siempre D/w ≤ 0,8 y 40° ≤ θ ≤ 140°. Esos
límites son de la Tabla 1.3-1 (p. 1-13), que solo hace falta si w/t > 0,328·S; con w/t menor, b = w (Ec. 1.3-1, p. 1-12). Ahora se comprueban solo
en ese caso. Ningún perfil del catálogo cambia.

**Lecturas del revisor en puntos ambiguos,** iguales a las del repo: ρ sin tope escrito en 1.1(a); f = Fn en la fibra extrema del ala; Sec y Set
con la misma sección efectiva; 1.1(a) donde 1.3 cita 1.1.1 (M7-6).

**Casos del oráculo sin código:** labio con tracción (Ecs. 1.2.2-4 a -7), 12 casos. No ocurre en flexión sobre x.

## Otra verificación

**Contraste externo.** El Manual AISI 2013 (S100-12) y Yu (S100-16) usan las mismas ecuaciones; solo cambia E (0,2 %).

| Referencia | Magnitud | Resultado |
| --- | --- | --- |
| Manual, Tabla II-1 | Se de 55 perfiles C | Diferencia media 0,09 %, máxima 0,34 % |
| Manual, Tabla III-1 | Ae·Fy de los mismos 55 | Media 0,09 %, máxima 0,31 % |
| Manual, Tabla II-4 | Se de 60 perfiles Z | Media 0,12 %, máxima 0,53 % (redondeo del Manual) |
| Manual, I-8, I-10, II-1, III-1, III-3 | Pasos intermedios, Se, Ae, Pn y Mn | Resistencias dentro del 0,5 %; Ia, RI y ds a 37,25 ksi (I-8), hasta 1,1 % |
| Yu, Ejemplos 3.7 y 4.5 | Pasos intermedios, Se y Mn | Dentro del 0,5 %, salvo b1 (0,6 %) |

Informes: [Manual](validation-aisi-2013.md) y [Yu](validation-yu-2019.md).

De los 115 perfiles, 50 tienen el alma parcialmente efectiva (18 con ho/bo > 4) y 30 el labio.

**No cubierto por el contraste:** Fn < Fy en flexión (solo se contrasta Mnℓo), la C y la Z con ψ ≤ 0,236 y Ae de la Z salvo en I-10.

**DSM frente a EWM** en los 125 perfiles: [comparison-dsm-ewm.md](comparison-dsm-ewm.md). En compresión el EWM da hasta 1,54 veces el DSM
(almas con H/t ≈ 200). En flexión, entre 0,91 y 1,13.

**Pruebas** (`tests/test_effective_width.py`): ecuaciones a mano, continuidad entre ramas, sección efectiva integrada por franjas,
estados y decisiones M7-1 a M7-5.

## Pendiente

- Flexión sobre y por EWM (M7-1): requiere un análisis racional aprobado.
