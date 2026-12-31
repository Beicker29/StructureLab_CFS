"""Reading of the Excel catalogs of data/ (sections/catalog.py, materials.py)."""
from collections.abc import Iterator
from contextlib import contextmanager
from importlib import resources
from typing import Any

import openpyxl
from openpyxl.workbook import Workbook

from .errors import CatalogSchemaError


@contextmanager
def data_workbook(name: str) -> Iterator[Workbook]:
    with resources.as_file(resources.files("cfs_design") / "data" / name) as file:
        workbook = openpyxl.load_workbook(file, read_only=True, data_only=True)
        try:
            yield workbook
        finally:
            workbook.close()


def records(workbook: Workbook, sheet: str, header: tuple[str, ...], where: str) -> Iterator[dict[str, Any]]:
    """The rows with a name, by column. The first row must start with `header`; further columns are allowed."""
    rows = workbook[sheet].iter_rows(values_only=True)
    found = tuple(str(h).strip() if h is not None else "" for h in next(rows))
    if found[: len(header)] != header:
        raise CatalogSchemaError(f"unexpected header in {where}", details={"expected": header, "found": found})
    for values in rows:
        if values[0] is not None:
            yield dict(zip(header, values, strict=False))
