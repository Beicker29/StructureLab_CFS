"""CLI: prints JSON, writes nothing unless asked, exit 2 on invalid input; the examples run on the ETABS workbooks."""
import json
import os
import subprocess
import sys

import pytest

from cfs_design.run import main

from .conftest import ROOT

EXAMPLES = sorted((ROOT / "examples" / "AISI S100-24").glob("*/*.json"))


def test_there_is_an_example_per_section_type():
    assert {p.parent.name for p in EXAMPLES} == {"C_LIPPED", "Z_LIPPED"}


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_examples_run(path, capsys):
    assert main([str(path)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] in {"PASS", "FAIL", "INCOMPLETE"}
    assert result["etabs"]["cases"] > 0 and result["etabs"]["unique_names"] == ["351"]


def _template(etabs_template, **changes) -> str:
    payload, folder = etabs_template
    source = folder / "m.json"
    source.write_text(json.dumps({**payload, **changes}), encoding="utf-8")
    return str(source)


def test_cli_writes_nothing_by_default(etabs_template, monkeypatch, capsys):
    source = _template(etabs_template)
    folder = etabs_template[1]
    before = sorted(p.name for p in folder.iterdir())
    monkeypatch.chdir(folder)
    assert main([source]) == 0
    assert sorted(p.name for p in folder.iterdir()) == before
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "INCOMPLETE" and result["etabs"]["cases"] == 3


def test_cli_output_file(etabs_template):
    source, target = _template(etabs_template), etabs_template[1] / "r.json"
    assert main([source, "--output", str(target)]) == 0
    assert json.loads(target.read_text(encoding="utf-8"))["etabs"]["cases"] == 3


def test_cli_redirected_output_is_utf8(etabs_template):
    """A console with another code page (Windows, output redirected to a file) must not break the CLI."""
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONPATH": str(ROOT / "src")}
    env.pop("PYTHONUTF8", None)
    run = subprocess.run([sys.executable, "-m", "cfs_design.run", _template(etabs_template)], env=env, capture_output=True)
    assert run.returncode == 0, run.stderr.decode("utf-8", "replace")
    assert "P-Δ" in run.stdout.decode("utf-8")


def test_cli_report_files(etabs_template, capsys):
    """--report and --pdf write the calculation report where they say, besides the JSON on stdout."""
    source, folder = _template(etabs_template), etabs_template[1]
    assert main([source, "--report", str(folder / "m.txt"), "--pdf", str(folder / "m.pdf")]) == 0
    assert (folder / "m.txt").read_text(encoding="utf-8").startswith("# Memoria de cálculo — Elemento 9001")
    assert (folder / "m.pdf").read_bytes().startswith(b"%PDF")
    assert json.loads(capsys.readouterr().out)["etabs"]["cases"] == 3
    assert main([source, "--report", str(folder / "no_such_folder" / "m.txt")]) == 2
    assert json.loads(capsys.readouterr().err)["error"]["code"] == "OUTPUT_FILE_ERROR"


@pytest.mark.parametrize("content", ["{", "[]", json.dumps({"material": "X"})])
def test_cli_invalid_input(tmp_path, content, capsys):
    source = tmp_path / "bad.json"
    source.write_text(content, encoding="utf-8")
    assert main([str(source)]) == 2
    assert "error" in json.loads(capsys.readouterr().err)


@pytest.mark.parametrize("change, code", [
    ({"section": {"name": "PHR C999"}}, "SECTION_NOT_FOUND"),
    ({"material": "ASTM A36"}, "MATERIAL_NOT_FOUND"),
    ({"etabs": None}, "ETABS_TEMPLATE_REQUIRED"),
])
def test_cli_invalid_template(etabs_template, change, code, capsys):
    assert main([_template(etabs_template, **change)]) == 2
    assert json.loads(capsys.readouterr().err)["error"]["code"] == code
