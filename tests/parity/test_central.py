"""Deterministic parity: the same inputs through the Node harness and the Python port."""
import json
import math
import pathlib
import subprocess
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from veld_ledger.data import DEFAULT_G, DISTRICTS, default_inputs  # noqa: E402
from veld_ledger.model import build_series  # noqa: E402

NODE_REF = ROOT / "tests" / "parity" / "node_ref.js"
REL, ABS = 1e-9, 1e-6


def run_node(op, cases=None):
    res = subprocess.run(["node", str(NODE_REF)], input=json.dumps({"op": op, "cases": cases}),
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def plain(x):
    """numpy arrays and scalars to plain lists and floats."""
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    return x


def assert_close(ref, got, path="", rel=REL, abs_=ABS):
    """Every value in the Node output must be present and match in the Python output."""
    if isinstance(ref, dict):
        for k, v in ref.items():
            assert k in got, f"missing {path}.{k}"
            assert_close(v, got[k], f"{path}.{k}", rel, abs_)
    elif isinstance(ref, list):
        assert len(ref) == len(got), f"length differs at {path}"
        for i, (a, b) in enumerate(zip(ref, got)):
            assert_close(a, b, f"{path}[{i}]", rel, abs_)
    elif isinstance(ref, (int, float)) and not isinstance(ref, bool):
        assert math.isclose(got, ref, rel_tol=rel, abs_tol=abs_), f"{path}: node {ref} python {got}"
    else:
        assert ref == got, f"{path}: node {ref!r} python {got!r}"


# ---------- cases ----------
def eff(s):
    s["weanPct"] = max(s["weanPct"], 78); s["heiferAge"] = min(s["heiferAge"], 26)
    s["mort"] = min(s["mort"], 2.5); s["weanWt"] = max(s["weanWt"], 215)


def graze(s):
    s["fmgTgt"] = {"0.70": "0.95", "0.95": "1.00", "1.00": "1.14", "1.14": "1.14"}[str(s["fmgNow"])]
    s["seqFrac"] = 100; s["cp"] = max(s["cp"], 7.5)


def case(region="highveld", presets=(), s_mod=None, b_mod=None, **g_mod):
    b, s = default_inputs(region)
    for fn in presets:
        fn(s)
    b.update(b_mod or {})
    s.update(s_mod or {})
    if "herd20" in (b_mod or {}):
        s["herd20"] = b["herd20"]  # the page keeps herd20 the same in both columns
    return {"b": b, "s": s, "g": dict(DEFAULT_G, region=region, **g_mod)}


# The page's original scenario column (FIELDS "s" values), many inputs changed at once.
PAGE_S = {"cows": 260, "weanPct": 75, "weanWt": 210, "replRate": 15, "mort": 3, "heiferAge": 30, "cp": 7.5,
          "fmgTgt": "1.00", "seqFrac": 100, "measRate": 0.1, "lickKg": 0.25, "ureaPct": 8, "diesel": 5500}

CASES = {
    "default": case(),
    "herd efficiency": case(presets=[eff]),
    "planned grazing": case(presets=[graze]),
    "efficiency and grazing": case(presets=[eff, graze]),
    "page scenario column": case(s_mod=PAGE_S),
    "gwpstar herd20 100": case(presets=[eff, graze], metric="gwpstar"),
    "gwpstar herd20 80": case(presets=[eff, graze], b_mod={"herd20": 80}, metric="gwpstar"),
    "gwpstar herd20 120": case(presets=[eff, graze], b_mod={"herd20": 120}, metric="gwpstar"),
    "gwpstar shrinking herd": case(s_mod={"cows": 200}, metric="gwpstar"),
    "soil tier1 degraded to improved": case(s_mod={"fmgTgt": "1.14"}, b_mod={"fmgNow": "0.70"}),
    "soil rate fao": case(presets=[graze], soil="rate", rate="fao"),
    "soil rate regional": case(presets=[graze], soil="rate", rate="regional"),
    "soil rate amp": case(presets=[graze], soil="rate", rate="amp"),
    "soil measured": case(s_mod={"measRate": 0.1, "measDepth": 20}, soil="measured"),
    "soil exclude": case(presets=[eff, graze], soil="exclude"),
    "district topsoil": case(presets=[graze], district="21"),
    "district regional ref": case(presets=[graze], district="21", ref="regional"),
    "ar5": case(presets=[eff, graze], ar="ar5"),
    "even soil shape": case(presets=[graze], shape="even"),
    "t95 10": case(presets=[graze], t95=10),
    "ramp 1": case(presets=[eff], ramp=1),
    "ramp 0 falls back to 1": case(presets=[eff], ramp=0),
    "ramp 8": case(presets=[eff], ramp=8),
    "growing herd": case(s_mod={"cows": 380}),
    "overstocked for capacity preset": case(s_mod={"cows": 420, "cap": 4}),
    "no fire, fertiliser on": case(s_mod={"burnHa": 0, "fertN": 500}),
    "grid decline 5": case(presets=[eff], gridDecl=5, gridStart=0.9),
}
for r in ("montane", "bushveld", "kalahari", "karoo"):
    CASES[f"region {r}"] = case(region=r, presets=[eff, graze])


@pytest.fixture(scope="module")
def node_central():
    names = list(CASES)
    return dict(zip(names, run_node("central", [CASES[n] for n in names])))


def test_default_state_matches_page():
    ref = run_node("state")
    b, s = default_inputs()
    assert ref["b"] == b and ref["s"] == s
    assert ref["g"] == DEFAULT_G


@pytest.mark.parametrize("name", list(CASES))
def test_central_parity(name, node_central):
    c = CASES[name]
    got = plain(build_series(c["b"], c["s"], c["g"]))
    assert_close(node_central[name], got, name)


def test_every_district():
    cases = [case(presets=[graze], district=str(i)) for i in range(len(DISTRICTS))]
    for i, (c, ref) in enumerate(zip(cases, run_node("central", cases))):
        assert_close(ref, plain(build_series(c["b"], c["s"], c["g"])), DISTRICTS[i])
