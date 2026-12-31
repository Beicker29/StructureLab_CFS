"""Reference signature curves computed by other programs, for buckling/fsm.py (user decision, 2026-12-30).

Not an oracle written from the Specification: it copies inputs and results of the examples of two public repositories.
- github.com/thinwalled/cufsm-git (MIT License, © 2023 Benjamin W. Schafer), folder examples/2006_dsm_design_guide: models of the
  AISI Direct Strength Method Design Guide (2006) and the curves that MATLAB CUFSM saved in 2004 and 2005.
- github.com/ClearCalcs/pyCUFSM (pycufsm/examples; its tests reuse the MATLAB files and the values of the Guide). Since buckling/fsm.py
  takes its stiffness matrices from pyCUFSM, these two examples only check the assembly and the eigenvalue solution.

Run by hand with both repositories cloned (the CI does not run it):
    python tests/oracles/_cufsm.py <cufsm-git> <pyCUFSM>
It writes tests/fixtures/fsm/cufsm.json: units of each program, stresses as they came, springs as (node from 0, k_theta per length).
"""
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

OUTPUT = Path(__file__).resolve().parents[1] / "fixtures" / "fsm" / "cufsm.json"
GUIDE = Path("examples/2006_dsm_design_guide/files_and_scripts")
CASES = {
    "cwlip_P": "9CS2.5x059, compression", "cwlip_Mx": "9CS2.5x059, bending about x",
    "cwlip_modified_P": "9CS2.5x059 with web stiffeners, compression",
    "cwlip_modified_Mx": "9CS2.5x059 with web stiffeners, bending about x",
    "zwlip_P": "8ZS2.25x059, compression", "zwlip_Mxr": "8ZS2.25x059, bending about x, restrained",
    "zwlip_Mzr": "8ZS2.25x059, bending about y, restrained", "zwlip_Mxfree": "8ZS2.25x059, bending about x, unrestrained",
    "zwlip_Mxr_p7rotspring": "8ZS2.25x059, bending about x with a rotational spring of 0.7 kip-in/in/rad",
}
LONGEST = 200.0     # in; beyond it the 2005 curves of the Z show numerical noise (load factors near zero that oscillate)


def matlab_case(path: Path, title: str) -> dict[str, Any]:
    from scipy.io import loadmat

    m = loadmat(path)
    _, e, _, mu, _, g = m["prop"][0]
    thickness = {float(t) for t in m["elem"][:, 3]}
    springs = m["springs"]
    if springs.shape[1] == 4:           # format before CUFSM 4.3: node, DOF (4 = θ), k, 1 = per unit length (helpers/loader.m)
        assert all(s[1] == 4 and s[3] == 1 for s in springs)
        springs_out = [[int(s[0]) - 1, float(s[2])] for s in springs]
    else:
        springs_out = []
    assert len(thickness) == 1 and [list(r[1:3]) for r in m["elem"]] == [[i, i + 1] for i in range(1, len(m["node"]))]
    curve = [[float(x), float(y)] for x, y in m["curve"][:, :, 0] if x <= LONGEST]
    return {"title": title, "file": path.name, "units": "kip, in", "moduli": [float(e), float(mu), float(g)], "t": thickness.pop(),
            "points": m["node"][:, 1:3].tolist(), "stress": m["node"][:, 7].tolist(), "springs": springs_out, "curve": curve}


def pycufsm_case(name: str) -> dict[str, Any]:
    """Runs the example and keeps the arguments of its call to the solver."""
    from importlib import import_module

    from pycufsm import fsm

    example = import_module(f"pycufsm.examples.{name}")
    calls: list[dict[str, Any]] = []
    solve = fsm.strip

    def spy(**kwargs: Any) -> Any:
        calls.append(kwargs)
        return solve(**kwargs)

    example.strip = spy
    result = example.__main__()
    call = calls[0]
    _, e, _, mu, _, g = call["props"][0]
    assert not len(call["springs"])
    return {"title": example.__name__, "units": "as in the example", "moduli": [float(e), float(mu), float(g)],
            "t": float(call["elements"][0][3]), "points": call["nodes"][:, 1:3].tolist(), "stress": call["nodes"][:, 7].tolist(),
            "springs": [], "curve": [[float(x), float(y)] for x, y in zip(result["X_values"], result["Y_values"], strict=True)]}


def commit(repository: Path) -> str:
    return subprocess.run(["git", "-C", str(repository), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def main(cufsm: Path, pycufsm: Path) -> None:
    data = {"sources": {"cufsm-git": commit(cufsm), "pyCUFSM": commit(pycufsm)},
            "matlab": {k: matlab_case(cufsm / GUIDE / f"{k}.mat", title) for k, title in CASES.items()},
            "pycufsm": {k: pycufsm_case(k) for k in ("example_1", "example_2")}}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=1)
    OUTPUT.write_text(text + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
