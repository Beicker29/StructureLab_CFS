# Entrada de cargas desde ETABS

**Todas las cargas salen de las tablas que ETABS exporta a Excel** (DC-13). La plantilla JSON de un miembro lo describe
y lleva el bloque `etabs`; no acepta `cases`. El código está en `src/cfs_design/etabs.py`; el formato de los Excel es
el mismo de StructureLab_HFS.

```json
{
  "section": {"shape": "C_LIPPED", "H": 203.2, "B": 63.5, "D": 15.9, "t": 1.519, "R": 3.2},
  "material": "ASTM A653 SS Grade 50 Class 1",
  "lengths": {"Lx": 2580, "Ly": 2580, "Lz": 2580},
  "flexure": {"twisting_prevented": true},
  "buckling": {"Lm": 1290},
  "tension": {"Anet_Ag": 1.0},
  "web_crippling": [
    {"x": 75, "N": 50, "load_case": "EOF", "fastened": true, "end_distance": 50}
  ],
  "etabs": {
    "forces": "../../etabs/Element Forces - Vigas - Ultimas.xlsx",
    "combinations": "../../etabs/Combinaciones.xlsx",
    "unique_names": ["351"],
    "positive_M2_compresses": "lips",
    "analysis": "p_delta"
  }
}
```

## Bloque `etabs`

| Campo | Descripción |
| --- | --- |
| `forces` | Excel de fuerzas últimas (tabla «Element Forces - Beams», «- Columns» o «- Braces»), con su ruta relativa a la plantilla |
| `combinations` | Excel de combinaciones (hoja `Combinaciones`), con su ruta relativa a la plantilla |
| `unique_names` | Los Unique Name de ETABS de los elementos que forman el miembro, sin repetir. El analista garantiza que se unifican en un mismo miembro con características iguales. Si las longitudes difieren más de 1 %, se advierte |
| `positive_M2_compresses` | `lips` o `web`: qué lado de la C comprime un M2 positivo de ETABS (ET-2). ETABS no exporta la orientación del perfil. Si falta en una C con M2 ≠ 0, su `flexure_y` queda `INCOMPLETE`. En la Z no se usa (la Z sobre y está fuera de alcance, D8) |
| `analysis` | `second_order` (ETABS incluyó P-Δ y P-δ) o `p_delta` (solo P-Δ: el repo amplifica los momentos por B1). Obligatorio donde hay compresión con flexión; si falta, `interaction_H1` queda `INCOMPLETE` (M6-1, [chapter-h.md](chapter-h.md)) |

Sin bloque `etabs`, la plantilla se rechaza con `ETABS_TEMPLATE_REQUIRED`. Con `cases`, se rechaza con `VALIDATION_ERROR`.

## Tabla de fuerzas

- **Columnas requeridas:** `Unique Name`, `Output Case`, `Case Type`, `Step Type`, `Station`, `P`, `V2`, `V3`, `T`, `M2` y `M3`. `Element` es opcional.
- **Unidades:** las de la fila de unidades deben ser m, kN y kN-m; con otras, `ETABS_TABLE_INVALID`.
- **Filas que entran:** las de tipo `Combination` de los elementos declarados, cuya combinación fue elegida.
  - Cada fila es un caso: todas las estaciones de todas las combinaciones (ET-1).
  - Max y Min de una envolvente son dos casos, cada uno con sus propios P, M y V; nunca se cruzan (M6-2). Los valores de una misma fila tampoco tienen que ser simultáneos: sale una advertencia.
  - Una estación compartida por dos subelementos aparece dos veces, cada una con su `Element`.
- **Nombre del caso:** `<Unique Name> · <combinación> [Max|Min] · x = <estación> m (<Element>)`.

**Ejes y signos (ET-2):**

| ETABS | Caso | Nota |
| --- | --- | --- |
| P (tracción positiva) | Pu = −P | En el repo la compresión es positiva |
| M3 | Mux | El signo no importa (C y Z simétricas respecto de x) |
| M2 | Muy = ±M2 | + si `positive_M2_compresses` = `lips`; − si es `web` (D-F2: Muy > 0 comprime los labios) |
| V2 | Vuy | Cortante en el plano del alma |
| V3 | Vux | Cortante en el plano de las alas |
| T | No se usa | Advertencia con el número de filas y el máximo; la torsión es M8 |

## Cb por tramo (ET-3)

Si la plantilla no declara `flexure.Cb`, cada caso lleva el Cb de la **Ec. 2.3.1-8 (S100-24, p. 2-4)** del tramo no arriostrado que contiene su estación:

- Cb = 12,5·Mmax/(2,5·Mmax + 3·MA + 4·MB + 3·MC), con valores absolutos.
- **Flexión x:** diagrama de M3 y tramos de longitud min(Ly, Lz), las longitudes del Mcre sobre x (Pey, Pt).
- **Flexión y:** diagrama de M2 y tramos de longitud min(Lx, Lz), las longitudes del Mcre sobre y (Pex, Pt).
- Los tramos se cuentan desde la estación 0. Mmax es el mayor |M| de las estaciones del tramo y de sus extremos. MA, MB y MC se interpolan linealmente en los cuartos del tramo.
- El motor recalcula el pandeo del miembro con el Cb del caso; la comprobación reporta `F2.Cb_segment`.
- **Un `flexure.Cb` declarado manda.** S100-24 exige Cb = 1,0 en voladizos con el extremo libre sin arriostrar, y permite tomarlo siempre igual a 1,0: en esos casos se declara.
- Sin longitudes, o en un tramo sin momento, no hay Cb, y Mcre queda `INCOMPLETE` si hay demanda.

## Pw en los puntos de apoyo (M5-1, M5-2)

ETABS no exporta las cargas concentradas ni dice cómo se conecta el miembro. La plantilla declara en `web_crippling` dónde
una carga o reacción se apoya sobre el ala, y Pw se lee de V2 en esa estación:

| Estación | Pw |
| --- | --- |
| Primera o última del elemento | \|V2\| de la fila |
| Intermedia, con una fila por cada lado (`Element` distinto) | Salto de V2 entre las dos filas |
| Con Max y Min | Cada paso con los suyos: la fila Max usa los V2 Max de los dos lados y la fila Min los V2 Min (M6-2) |
| Intermedia, con una sola fila | Desconocido: `INCOMPLETE` |

- `x` va en mm y debe coincidir con una estación (± 1 mm); si no, `ETABS_STATION_MISSING`.
- La comprobación `web_crippling` sale en los casos de esa estación, en cada elemento de `unique_names`.
- `[]` declara que nada se apoya sobre el alma sin rigidizar. Sin el campo, los casos con V2 ≠ 0 quedan `INCOMPLETE`.
- Las fuerzas concentradas de más de 0,001 kN sin declarar salen en `etabs.warnings`, con su estación y su máximo.

Reglas de cálculo en [chapter-g.md](chapter-g.md).

## Excel de combinaciones (ET-4)

Hoja `Combinaciones`, con los encabezados en la primera fila. No importan las tildes ni las mayúsculas.

| Columna | Contenido |
| --- | --- |
| `Combinacion` | Nombre exacto del Output Case; no puede repetirse |
| `Tipo` | `Última` o `Servicio`; solo entran las últimas |
| `Usar` | `Sí` o `No`; solo entran las filas con `Sí` |
| `Condicion` | `Última`. Las condiciones de otros repositorios StructureLab (`Sobrerresistencia`, `Construcción`, `Incendio`) se omiten con una advertencia, porque S100-24 LRFD no las trata aquí. Otra condición es un error |

El Excel sirve a todo el proyecto:

- Una combinación elegida sin filas de los elementos declarados se omite con una advertencia.
- Es un error si unos elementos la tienen y otros no, o si ninguna combinación elegida tiene filas de ellos.

## Resultado

El bloque `etabs` del resultado trae las rutas, los elementos, la orientación, el número de casos, el origen de Cb, los puntos de apoyo declarados (`bearing_points`) y las advertencias.

## Decisiones (usuario, 2026-12-30)

| Id | Decisión |
| --- | --- |
| ET-1 | Solo ETABS: la plantilla no lleva `cases`. Las pruebas de cálculo alimentan el motor con casos directamente (vía interna); las del importador escriben Excel sintéticos |
| ET-2 | Orientación de la C con un campo obligatorio, `positive_M2_compresses` |
| ET-3 | Cb calculado por tramo con la Ec. 2.3.1-8, salvo que se declare. Las longitudes de tramo por eje (min(Ly, Lz) y min(Lx, Lz)) las confirmó el usuario |
| ET-4 | Combinaciones: solo Última / Sí / Última; las condiciones de otros repositorios se omiten con una advertencia. Su tratamiento se revisará después (hoja de ruta, «Por revisar») |
| ET-5 | Ejemplos en `examples/AISI S100-24/<forma>/`, una carpeta por forma en alcance (DC-9): `C_LIPPED` y `Z_LIPPED` |

## Pendiente

- `Bu` (bimomento, M8) no sale de las tablas de fuerzas de los elementos; su origen se decide en ese hito.
- La tabla de servicio no se usa.
