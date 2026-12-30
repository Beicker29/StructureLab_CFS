"""The contrast reports are generated from tests/contrast/ and must match the current code.

The contrast is not an oracle: differences are adjudicated by the user in the report. This test only
guarantees that the report shows what the code computes today (regenerate it after a calculation change).
"""
import pytest

from tests.contrast import aisi_2013, dsm_ewm, yu_2019


def _without_verdicts(text: str) -> list[str]:
    """Report lines with the user's Dictamen column blanked, so verdicts do not break the comparison."""
    out = []
    for line in text.splitlines():
        cells = line.split("|")
        if len(cells) == 10 and cells[1].strip() not in {"Magnitud", "---"}:
            cells[8] = " "
        out.append("|".join(cells))
    return out


@pytest.mark.parametrize("contrast", [yu_2019, aisi_2013, dsm_ewm], ids=["yu_2019", "aisi_2013", "dsm_ewm"])
def test_validation_report_is_current(contrast):
    assert _without_verdicts(contrast.OUTPUT.read_text(encoding="utf-8")) == _without_verdicts(contrast.render()), \
        f"regenerate with: python -m {contrast.__name__}"
