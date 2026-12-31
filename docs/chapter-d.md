# Capítulo D: miembros en tracción (M5)

| Qué | Dónde |
| --- | --- |
| Fórmulas | `codes/aisi_s100_24/tension.py` |
| Comprobación | `domain/tension.py` |
| Obligaciones de D1 | `domain/coverage.py` |

**Estado:** implementado (2026-12-30). **Oráculo:** D2 y D3 en verde, 10 casos (`tests/oracles/chapter_d.py`, DC-10).

## Base normativa (transcrita de la imagen de la p. 42)

| Disposición | Contenido |
| --- | --- |
| D1 | φtTn es el menor de D2 y D3. Tn también queda limitada por la resistencia de la conexión (Capítulo J) |
| D2 | Tn = Ag·Fy (D2-1), φt = 0,90 |
| D3 | Tn = Anet·Fu (D3-1), φt = 0,75 |

B4 (p. 25) aplica a los Capítulos E a H, así que la tracción no tiene filas de la Tabla B4.1-1.

## Decisiones (usuario, 2026-12-30)

| Id | Decisión |
| --- | --- |
| M5-3 | **Área neta declarada** en `tension.Anet_Ag` (1,0 sin perforaciones). Si falta, D3 y la comprobación quedan `INCOMPLETE`; D2 se reporta |
| M5-8 | Una sola comprobación para DSM y EWM, con `method` nulo |

**Fuera de alcance:** la resistencia de la conexión (J). El resultado lo dice en `connection_strength`: un `PASS` cubre
solo D2 y D3.

**Perforaciones del alma:** se declaran en `holes`, y D3 toma la menor de las dos áreas netas (M9-7, [chapter-holes.md](chapter-holes.md)).
Si `Anet_Ag` < 1 y no hay bloque `holes`, las demás comprobaciones se hacen sin perforaciones y el resultado lo advierte en `holes`.
