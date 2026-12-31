# Hoja de ruta

Un hito por sesión de Claude Code. Un hito cierra solo con su oráculo en verde, el contraste
externo documentado y su `docs/chapter-<x>.md` actualizado. Unidades: mm, MPa, kN; solo LRFD.

| Hito | Entrega | Criterio de cierre | Estado |
| --- | --- | --- | --- |
| M0 Esqueleto | Reglas, `.claude/`, pyproject, CI, modelos de entrada y salida, errores, catálogo de aceros, motor y CLI que devuelven `INCOMPLETE` | CI verde en Windows y Ubuntu | Cerrado (2026-11-03): CI verde en windows-2022 y ubuntu-24.04, run 41641602831 |
| M1 Secciones | `sections/`: lector de `Sections.xlsx` (C y Z con labio, `t_design_mm`) con validación de esquema; motor geométrico (línea media, esquinas redondeadas): A, I, Ixy, S, r, J, Cw, xo, j, ejes principales de la Z, Sy en ambas fibras, Zx, Zy, anchos planos y relaciones de B4.1-1; origen `catalog`/`geometry` en el resultado | Oráculo de secciones; motor geométrico contra las propiedades del Excel ±0,5 % | Cerrado (2026-12-31). Oráculo en verde; coherencia con el Excel verificada; contrastado con 115 secciones del Manual, con *Dictamen* del usuario ([chapter-sections](chapter-sections.md)) |
| M2 Pandeo analítico | `codes/aisi_s100_24/appendix_2.py` y `buckling/analytical.py`: Fcre, Mcre, Fcrl, Fcrd, Mcrd; propiedades del ala con labio para el distorsional (Apéndice 2.3.3). Vcr pasa a M5 (D9) | Oráculo del Apéndice 2; Pcrd frente a CUFSM documentado | Implementado (2026-11-03). Oráculo en verde; CUFSM documentado en M8a ([chapter-appendix-2](chapter-appendix-2.md)) |
| M3 Compresión DSM | E2, E2.1, E3.2, E4 y `domain/applicability.py` (Tabla B4.1-1). Al inicio: `method: both` da una comprobación por método (DC-1) | Oráculo E; ejemplos DSM del Manual | Implementado (2026-11-05), con `both` por método. Oráculo en verde ([chapter-e](chapter-e.md)) |
| M4 Flexión DSM | F2.2, F3.2, F4 (la reserva inelástica va dentro de las ecuaciones de 2024); filas de flexión de la Tabla B4.1-1 (D12, D-F5) | Oráculo F; ejemplos DSM del Manual | Implementado (2026-12-30). Oráculo en verde ([chapter-f](chapter-f.md)) |
| M5 Tracción, cortante y web crippling | D2, D3, G2.1, G2.3 y Vcr del Apéndice 2.3.4 (desde M2, D9), G5 (Tablas G5-2 y G5-3); Pw desde ETABS. G3 y G6 pasan al hito de perforaciones (M5-5) | Oráculos D y G | Implementado (2026-12-30). Oráculos escritos; G5 con diferencias declaradas ([chapter-d](chapter-d.md), [chapter-g](chapter-g.md)) |
| M6 Interacción y memoria | H1, H2, H3; memoria en texto y PDF | Oráculo H; ejemplos con varias combinaciones | Implementado (2026-12-30). Oráculo escrito; B1 con diferencias declaradas ([chapter-h](chapter-h.md)) |
| M7 EWM | Apéndice 1 (1.1, 1.1.2, 1.2, 1.3), E3.1, F2.1, F3.1; `method: EWM` y `both`. Sin 1.4, F2.1.1 ni F3.1.1 (M7-2, M7-3); flexión sobre y solo por DSM (M7-1) | Oráculo del Apéndice 1; contraste DSM frente a EWM documentado | Implementado (2026-12-30), con el [contraste DSM frente a EWM](comparison-dsm-ewm.md). Oráculo en verde ([chapter-appendix-1](chapter-appendix-1.md)) |
| M8a Franjas finitas | `buckling/fsm.py` (extra `[fsm]`): local y distorsional por 2.2 (M8-1 a M8-6, M8-10) | Paridad con CUFSM | Implementado (2026-12-30). Paridad con MATLAB CUFSM ≤ 2,6·10⁻⁷ ([chapter-appendix-2](chapter-appendix-2.md#franjas-finitas-m8a)) |
| M8b Torsión | G8.1 y H4 por bimomento, con Bu desde una tabla del usuario (M8-7 a M8-9 y M8-11 a M8-17) | Oráculo G8/H4 | Implementado (2026-12-31). Oráculo en verde ([chapter-g](chapter-g.md#torsión-g8-m8b), [chapter-h](chapter-h.md#flexión-y-torsión-h4-m8b)). G8.2 está reservado en la norma |
| M9 Perforaciones del alma | Sección neta, 2.3.1, 2.3.2 y 2.3.3.3 con perforaciones, E3 y E4, F3 y F4, 1.1.1 y 1.1.3, G3, G6, G8.1, D3 y franjas finitas (M9-1 a M9-11) | Oráculo de perforaciones; ejemplos del Manual y de Yu | Implementado (2026-12-31). Oráculo con diferencias declaradas ([chapter-holes](chapter-holes.md)) |

**Oráculos (decisión del usuario, 2026-12-30):** la espera de DC-10 quedó levantada. Los oráculos de M1 a M7 se escriben por
grupos, en el orden de DC-10 ([decisions.md](decisions.md)). Todos están escritos, incluidos los de M1, M8b y M9: 575 casos. El código
coincide por completo en 524; 34 tienen diferencias declaradas (20 de ellas, solo de precisión numérica) y 17 no tienen código. Ningún hito se marca como cerrado hasta que su oráculo esté en verde.

**Por revisar (usuario, 2026-12-30), sin hito asignado:** combinaciones de ETABS con condición de construcción,
incendio o sobrerresistencia. Hoy se omiten con una advertencia (ET-4, [etabs.md](etabs.md)); falta decidir si
S100-24 las cubre en este repositorio y cómo.

Después de M9: ensambles del capítulo I (I1.1, I1.2) y conexiones del capítulo J, cada uno con
su documento de alcance antes de escribir código.
