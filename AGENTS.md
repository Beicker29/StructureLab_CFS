# Reglas de trabajo de StructureLab_CFS

## Alcance

- El repositorio calcula la resistencia de miembros de acero formado en frío según
  AISI S100-24 (North American Specification, edición 2024), solo LRFD (no añadir ASD ni LSD).
- Se implementan los dos métodos de la norma: Método de Resistencia Directa (DSM: E3.2, E4,
  F3.2, F4) y Método del Ancho Efectivo (EWM: E3.1, F3.1 y Apéndice 1). Ninguno sustituye al otro.
- Estado actual: M1 (secciones), M2 (pandeo elástico analítico), M3 (compresión DSM),
  M4 (flexión DSM), M5 (tracción, cortante y web crippling), M6 (interacción H1 a H3 y memoria), M7 (EWM: compresión y flexión sobre x), M8a (franjas finitas, extra `[fsm]`) y M8b (torsión: G8.1 y H4 con bimomentos de una tabla del usuario) y M9 (perforaciones del alma, [chapter-holes](docs/chapter-holes.md)) implementados. Con oráculo: M1 a M7, M8b y M9 (DC-10); sus diferencias con el código, en `DIFFERENCES` de `tests/test_oracles.py`. `Materiales.xlsx` ya tiene Fu y
  elongación (DC-8), de fuentes secundarias por confirmar contra las normas ASTM. Los capítulos entran en el orden de la [hoja de ruta](docs/ROADMAP.md), uno por vez.
- Fuente normativa: el PDF de S100-24 en `references/` (ignorada por Git; no versionar PDF).
  El AISI Cold-Formed Steel Design Manual y CUFSM sirven para contrastar, no son norma.
- Decisiones de proyecto: [decisions.md](docs/decisions.md). Decisiones por capítulo: `docs/chapter-<x>.md`.
- Antes de trabajar, registrar rama/SHA y cambios locales. No borrar trabajo del usuario ni
  archivos no versionados desconocidos; no cambiar permisos.
- Sin commit ni push salvo autorización.

## Arquitectura

- Una fuente de verdad por concepto ([arquitectura](docs/architecture.md)): fórmulas y φ en
  `codes/aisi_s100_24/<capítulo>.py`; propiedades de pared delgada en `sections/`; cargas
  críticas elásticas en `buckling/`; selección y cálculo en `domain/<capítulo>.py`; límites de
  B4.1 en `domain/applicability.py`; obligaciones independientes en `domain/coverage.py`.
- Las propiedades brutas de los perfiles de catálogo y su `t_design_mm` se leen de
  `data/Sections.xlsx` (DC-7). `sections/` calcula desde la geometría lo que el Excel no trae y,
  para secciones fuera del catálogo, todas las propiedades; el resultado reporta su origen
  (`catalog` o `geometry`). Por ahora el alcance son perfiles C y Z con labio.
- Las cargas salen solo de las tablas de ETABS (`etabs.py`, DC-13), salvo el bimomento, de una tabla del usuario (M8-7); la plantilla no lleva `cases`.
- Las interfaces (CLI, web) llaman a `engine`/`execution`; nunca calculan capacidades.
- No fusionar ecuaciones por parecido algebraico; exigir equivalencia de norma, dominio,
  unidades y estado límite.
- No añadir clases, servicios, registros o dependencias sin necesidad demostrada. Las
  dependencias numéricas (p. ej. pyCUFSM) van como extra opcional, nunca en el núcleo.
- Eliminar el código sustituido en la misma tarea; sin fachadas sin consumidores.

## Exactitud normativa

- Para cambiar una regla, identificar sección, ecuación, página, condiciones y unidades;
  distinguir Specification, User Note y Commentary.
- Transcribir del PDF; nunca escribir ecuaciones ni coeficientes de memoria (S100-24 cambió,
  entre otras, la forma de la Ec. E4-1 respecto a ediciones anteriores).
- No suponer valores (Fu, longitudes, Cb, caso de web crippling) por ausencia de datos:
  bloquear con error estructurado (`INCOMPLETE`). Excepción decidida por el usuario: Lm faltante
  se toma igual a Lcrd con kφ = 0, y el supuesto se reporta (DC-12).
- Fuera de los límites de la Tabla B4.1-1 del método pedido, o con esbeltez DSM > 5:
  `OUT_OF_METHOD_SCOPE` con la variable y el límite. B4.2 no se automatiza (DC-11).
- Una decisión que S100-24 no resuelve inequívocamente se consulta al usuario (problema,
  referencia, alternativas, consecuencias, recomendación) y se registra en el documento que
  corresponda.
- `PASS` solo para el alcance declarado, con todas las obligaciones cumplidas.
- `float` en el cálculo; redondeo solo para presentación.

## Verificación

- Seguir [CONTRIBUTING.md](CONTRIBUTING.md). Cambios de cálculo requieren casos en el oráculo
  independiente (`tests/oracles/<capítulo>.py`, en Decimal, sin importar el paquete).
- El oráculo no lo escribe la misma sesión que escribe la implementación.
- No modificar valores de referencia para hacer pasar un cambio.
- Cerrar cada tarea con: cambios, pruebas reales (comando y resultado), diferencias numéricas,
  riesgos y pendientes.
