# Oráculos independientes

Un archivo por capítulo (`chapter_e.py`, `appendix_2.py`, `sections.py`…), escrito desde
AISI S100-24 en Decimal (50 dígitos), con sus propias escalas de unidades y **sin importar
`cfs_design`**. Al ejecutarse regenera `tests/fixtures/<nombre>/reference.json`, que las
pruebas consumen congelado. La CI vuelve a correrlos y exige que las referencias no cambien.

Hoy: `chapter_d.py` (D2, D3), `chapter_e.py` (E2, E3.2), `chapter_f.py` (My, F2.2) y `chapter_h.py` (H1.1). `tests/test_oracles.py`
compara el código con las referencias. Los archivos que empiezan por `_` son utilidades
compartidas y la CI no los ejecuta.
