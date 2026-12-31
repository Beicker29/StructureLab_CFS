# Oráculos independientes

Un archivo por capítulo (`chapter_e.py`, `appendix_2.py`, `sections.py`…), escrito desde
AISI S100-24 en Decimal (50 dígitos), con sus propias escalas de unidades y **sin importar
`cfs_design`**. Al ejecutarse regenera `tests/fixtures/<nombre>/reference.json`, que las
pruebas consumen congelado. La CI vuelve a correrlos y exige que las referencias no cambien.

Hoy: `chapter_d.py` (D2, D3), `chapter_e.py` (E2, E3.1, E3.2, E4), `chapter_f.py` (F2.1, F2.2, F3.1, F3.2, F4),
`chapter_g.py` (G2.1, G2.3, G5, G8.1), `chapter_h.py` (H1.1, H1.2 con C1.2.1.1, H2, H3, H4), `appendix_1.py` (1.1, 1.1.2, 1.2.1,
1.2.2, 1.3 y secciones completas C y Z), `appendix_2.py` (2.3.1 a 2.3.4), `sections.py` (B5: propiedades de sección
completa C y Z, con j y ro de 2.3.1 y ωn,max de G8.1) y `holes.py` (miembros con agujeros en el
alma: 2.3.1, 2.3.2, 2.3.3.3, 1.1.1, 1.1.3, E3.1, E3.2, E4, F3.1, F3.2, F4, G3, G6 y G8.1). `tests/test_oracles.py` compara el código con las referencias.
Los archivos que empiezan por `_` son utilidades compartidas y la CI no los ejecuta.
`_cufsm.py` no es un oráculo de la norma: extrae a `tests/fixtures/fsm/cufsm.json` las curvas de los ejemplos de MATLAB CUFSM y pyCUFSM.
