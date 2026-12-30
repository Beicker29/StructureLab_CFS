# Oráculos independientes

Un archivo por capítulo (`chapter_e.py`, `appendix_2.py`, `sections.py`…), escrito desde
AISI S100-24 en Decimal (50 dígitos), con sus propias escalas de unidades y **sin importar
`cfs_design`**. Al ejecutarse regenera `tests/fixtures/<nombre>/reference.json`, que las
pruebas consumen congelado. La CI vuelve a correrlos y exige que las referencias no cambien.

Hoy: `chapter_d.py` (D2, D3), `chapter_e.py` (E2, E3.2, E4), `chapter_f.py` (My, F2.2, F3.2, F4),
`chapter_h.py` (H1.1) y `appendix_2.py` (2.3.1 a 2.3.3). `tests/test_oracles.py`
compara el código con las referencias. Los archivos que empiezan por `_` son utilidades
compartidas y la CI no los ejecuta.
