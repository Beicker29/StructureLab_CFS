# Tablas de ETABS del proyecto

Los Excel de un proyecto con las solicitaciones de todos sus miembros. Cada plantilla de `examples/AISI S100-24/` indica de
qué archivo saca las suyas (`etabs.forces`), con qué combinaciones (`etabs.combinations`) y de qué elementos
(`etabs.unique_names`). Formato: [docs/etabs.md](../../docs/etabs.md).

| Archivo | Contenido |
| --- | --- |
| `Element Forces - Vigas - Ultimas.xlsx` | Tabla «Element Forces - Beams» de las combinaciones últimas |
| `Element Forces - Vigas - Servicio.xlsx` | La misma tabla, combinaciones de servicio (todavía no se usa) |
| `Element Forces - Columnas - Ultimas.xlsx` | Tabla «Element Forces - Columns», últimas (hoy vacía) |
| `Element Forces - Columnas - Servicio.xlsx` | La misma tabla, servicio |
| `Element Forces - Diagonales - Ultimas.xlsx` | Tabla «Element Forces - Braces», últimas (hoy vacía) |
| `Element Forces - Diagonales - Servicio.xlsx` | La misma tabla, servicio |
| `Combinaciones.xlsx` | Hoja `Combinaciones` (`Combinacion`, `Tipo`, `Usar`, `Condicion`): 15 últimas y 10 de servicio |

**Contenido.** Son los mismos archivos de StructureLab_HFS: la viga 351 de un modelo real (B264, 2,58 m, 15 combinaciones
últimas y 460 filas). En ETABS es un perfil laminado; aquí sus fuerzas sirven de ejemplo para los perfiles formados en frío,
y son supuestos del ejemplo la orientación de la C (`positive_M2_compresses`), el área neta (`tension.Anet_Ag`) y los apoyos
(`web_crippling`): la C se sienta sobre sus dos apoyos y la Z se conecta por el alma (`[]`). Para un proyecto propio se reemplazan estos
archivos y se ajustan `etabs.forces` y `etabs.unique_names`.

| Plantilla | Archivo de fuerzas | Unique Name |
| --- | --- | --- |
| `AISI S100-24/C_LIPPED/viga_c_etabs.json` | `Element Forces - Vigas - Ultimas.xlsx` | 351 |
| `AISI S100-24/C_LIPPED/viga_c_perforada_etabs.json` (la misma viga con perforaciones supuestas en el alma) | `Element Forces - Vigas - Ultimas.xlsx` | 351 |
| `AISI S100-24/Z_LIPPED/correa_z_etabs.json` | `Element Forces - Vigas - Ultimas.xlsx` | 351 |

`tests/test_interfaces.py` corre estas plantillas: si se reemplazan los archivos, hay que mantener el Unique Name 351 o
ajustar las plantillas. Las pruebas del importador no leen esta carpeta, sino Excel sintéticos que escriben ellas mismas.
