# StructureLab_CFS

Motor de cálculo de la **resistencia de miembros de acero formado en frío** según AISI S100-24
(North American Specification for the Design of Cold-Formed Steel Structural Members, 2024),
solo LRFD, por los dos métodos de la norma: **Método de Resistencia Directa (DSM)** y **Método
del Ancho Efectivo (EWM)**. Las propiedades de sección de los perfiles C y Z se leen
del catálogo `data/Sections.xlsx` o, fuera de él, se calculan desde la geometría de pared
delgada; el resultado indica el origen. Las cargas críticas elásticas salen del Apéndice 2 (analítico) o, como extra
opcional, de franjas finitas.

> **Estado: M1 (secciones), M2 (pandeo elástico), M3 (compresión DSM), M4 (flexión DSM), M5 (tracción,
> cortante y web crippling), M6 (interacción H1 a H3 y memoria), M7 (compresión y flexión por EWM), M8a (franjas finitas), M8b (torsión: G8.1 y H4) y M9 (perforaciones del alma), pendientes de validación.**
> No calculan el cortante de la torsión (G8.2 está reservado en la norma). Ver la [hoja de ruta](docs/ROADMAP.md).

> No es una certificación AISI. `PASS` significará que se evaluaron todos los estados límite
> exigidos para cada demanda dentro del alcance declarado. El análisis de segundo orden
> (Capítulo C), las combinaciones de carga, las conexiones (J) y los ensambles (I) quedan fuera.

## Instalación

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\Activate.ps1
```

## Uso

```powershell
python -m cfs_design.run "examples/AISI S100-24/C_LIPPED/viga_c_etabs.json"                  # imprime JSON
python -m cfs_design.run "examples/AISI S100-24/C_LIPPED/viga_c_etabs.json" --output r.json  # además lo guarda
python -m cfs_design.run "examples/AISI S100-24/C_LIPPED/viga_c_etabs.json" --pdf m.pdf      # memoria en PDF (--report: texto)
```

La memoria desarrolla el caso más desfavorable de cada comprobación, da la razón máxima de cada combinación y lista los casos
sin resultado con su motivo. Fuera del entorno de desarrollo, el PDF se instala con `pip install -e ".[pdf]"` y las
franjas finitas, con `pip install -e ".[fsm]"`.

Ejemplos: una carpeta por forma en `examples/AISI S100-24/` (`C_LIPPED`, `Z_LIPPED`). Todos leen sus cargas de
`examples/etabs/` ([LEEME](examples/etabs/LEEME.md)).

Desde Python:

```python
import json
from pathlib import Path
from cfs_design.execution import execute_template

path = Path("examples/AISI S100-24/C_LIPPED/viga_c_etabs.json")
result = execute_template(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["status"], result["etabs"]["cases"])
```

### Entrada (unidades: mm, MPa, kN, kN·m; bimomento en kN·m²)

Una plantilla por miembro: los datos del miembro y el bloque `etabs`. **Las cargas salen solo de las tablas de ETABS**, salvo el bimomento
(DC-13 y M8-7; formato en [docs/etabs.md](docs/etabs.md)): cada fila (estación, combinación y paso) es un caso.

| Campo | Descripción |
| --- | --- |
| `section` | `name` de `data/Sections.xlsx` (p. ej. `PHR Z203x67x19-2.0`) o `shape` con dimensiones exteriores `H`, `B`, `D`, espesor de diseño `t`, radio interior `R` y `lip_angle` (grados; obligatorio en la Z, 90 en la C). Por ahora solo se calculan `C_LIPPED` y `Z_LIPPED`; las demás formas (`C_UNLIPPED`, `HAT`, `ANGLE`, `ANGLE_LIPPED`, `SIGMA`) dan `INCOMPLETE` |
| `material` | Nombre de `src/cfs_design/data/Materiales.xlsx` (Fy de la Tabla A3.1.1-1; Fu y elongación transcritos de la norma ASTM para validar A3.1.1); no se aceptan Fy ni Fu numéricos. Sin Fu ni elongación el diseño queda `INCOMPLETE` |
| `lengths` | `Lx`, `Ly`, `Lz`: longitudes no arriostradas (mm) |
| `factors` | `Kx`, `Ky`, `Kt` (1 por defecto) |
| `method` | `DSM` (por defecto) o `EWM` calculan solo ese método; `both` calcula y reporta los dos. El EWM no cubre la flexión sobre y (M7-1): con M2 ≠ 0 el caso queda `INCOMPLETE`; use `DSM` |
| `buckling` | `source`: `analytical` (por defecto) o `fsm` (franjas finitas para local y distorsional, extra `[fsm]`); `local_half_wavelength` y `distortional_half_wavelength`: semiondas (mm) que `fsm` usa solo donde la curva no tiene mínimo; `Lm`: distancia entre restricciones discretas del pandeo distorsional (mm; si falta, Lm = Lcrd, conservador, DC-12); `k_phi`: rigidez rotacional continua en la unión ala/alma (N·mm/mm/rad; si falta, 0 conservador según 2.3.3). Con `k_phi` > 0, la norma fija Lm = Lcrd y el `Lm` declarado no se usa; la memoria lo avisa (A2-1) |
| `flexure` | `Cb` (opcional: si falta, cada caso lleva el de la Ec. 2.3.1-8 de su tramo, desde el diagrama de ETABS; declararlo = 1 en voladizos con el extremo libre sin arriostrar) y `twisting_prevented` (obligatorio: `true` si la carga pasa por el centro de corte o el miembro está restringido contra el giro, condición del capítulo F; `false` si puede girar: necesita `etabs.bimoments`, y la torsión se comprueba por G8.1 y H4). La reserva inelástica está incluida en las ecuaciones DSM de 2024, sin interruptor |
| `torsion` | `shear_checked`: `true` declara que los cortantes de la torsión se comprobaron aparte (G8.2 está reservado). Obligatorio si `twisting_prevented` es `false`; si no, `INCOMPLETE` (M8-16) |
| `tension` | `Anet_Ag`: área neta entre área bruta (1,0 sin perforaciones), también por los tornillos de las conexiones. Si falta y hay tracción, `INCOMPLETE` |
| `web_crippling` | Lista de los puntos donde una carga o reacción se apoya sobre el ala: `x` (estación de ETABS, mm), `N` (longitud de apoyo, mm), `load_case` (`EOF`, `IOF`, `ETF`, `ITF`), `fastened` (ala fijada al apoyo) y `end_distance` (del borde del apoyo al final del miembro, mm). Pw se lee de V2. `[]`: nada se apoya sobre el alma (p. ej. conexiones con clip). Si falta el campo y V2 ≠ 0, `INCOMPLETE` ([capítulo G](docs/chapter-g.md)) |
| `holes` | Perforaciones del alma: `shape` (`circular`, `slotted`, `rectangular`), `dh` y `Lh` (mm), `corner_radius` (rectangulares), `s` entre centros o `single: true`, y `end_distance` del extremo a la primera. Una línea de perforaciones iguales, centradas y sin rigidizar. Con ellas, cada punto de `web_crippling` lleva `hole_distance` ([perforaciones](docs/chapter-holes.md)) |
| `etabs` | `forces` y `combinations` (Excel de ETABS, rutas relativas a la plantilla), `unique_names`, `positive_M2_compresses` (`lips` o `web`: qué lado de la C comprime un M2 positivo) y `analysis` (`second_order` o `p_delta`; obligatorio con compresión y flexión). Pu = −P, Mux = M3, Muy = ±M2, Vuy = V2, Vux = V3 |

### Salida

`status` (`PASS`/`FAIL` con capacidad; `INCOMPLETE`; `OUT_OF_METHOD_SCOPE` fuera de la Tabla
B4.1-1 o con esbeltez DSM > 5; `NOT_APPLICABLE`; ver DC-11), `ratio`, `governing`, `material`, `section` (origen
`catalog` o `geometry`, dimensiones, propiedades y anchos planos con las relaciones de la
Tabla B4.1-1; ver [secciones](docs/chapter-sections.md)), `buckling` (Pcre, Pcrl, Pcrd y Mcre,
Mcrl, Mcrd y Vcr por el Apéndice 2.3; ver [pandeo elástico](docs/chapter-appendix-2.md)), `etabs` (elementos, número de casos,
origen de Cb y advertencias de la importación) y `cases`, cada uno
con una comprobación por demanda (`compression`, `tension`, `flexure_x`, `flexure_y`,
`shear_x`, `shear_y`, `web_crippling`, `torsion`) más las de interacción cuando actúan juntas (`interaction_H1`,
`interaction_H2_web`, `interaction_H2_flanges`, `interaction_H3`, `interaction_H4`; ver [capítulo H](docs/chapter-h.md)).
`tension`, `shear_x`, `shear_y` y `web_crippling` no dependen del método: una sola comprobación con `method` nulo.
Cada comprobación trae `chapter`, `demand`, `capacity` (φRn), `ratio`, `method`, `result` y
`errors`. Un dominio no soportado o con datos faltantes devuelve `INCOMPLETE` con el motivo;
nunca una resistencia supuesta.

## Documentación

- [Reglas de trabajo](AGENTS.md) · [Notas para Claude Code](CLAUDE.md)
- [Arquitectura](docs/architecture.md)
- [Decisiones de proyecto](docs/decisions.md)
- [Hoja de ruta](docs/ROADMAP.md)
- [Pruebas y validación](CONTRIBUTING.md) · [Contraste con Yu (2019)](docs/validation-yu-2019.md) · [Contraste con el Manual AISI 2013](docs/validation-aisi-2013.md)
