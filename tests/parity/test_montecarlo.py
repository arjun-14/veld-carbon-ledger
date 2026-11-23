"""Monte Carlo parity.

1. Shared draws: the same random draws go through the harness project() once per run and through the
   Python vectorised run. Every run's series and the resulting bands must match tightly. This checks the
   vectorised math independently of the random stream.
2. Statistical: the random streams differ (mulberry32 in JS, PCG64 in numpy), so at 20000 runs each the
   5th, 50th and 95th percentiles must agree within 3% of that year's 5 to 95 band width. Sampling noise
   on the difference of two such estimates is about 0.7% of the width, so 3% is about four standard errors.
"""
import time

import numpy as np
import pytest

from test_central import CASES, assert_close, plain, run_node
from veld_ledger.model import herd_path, model, project
from veld_ledger.montecarlo import band_set, draw, monte_carlo

STAT_RUNS = 20000
STAT_TOL = 0.03  # share of the 5 to 95 band width


def per_run(d, n):
    """Split vectorised draws into the per run objects the harness expects."""
    return [{"u": {k: float(v[i]) for k, v in d["u"].items()},
             "Fd": {k: float(v[i]) for k, v in d["Fd"].items()},
             "sm": float(d["sm"][i]),
             "fire": d["fire"][i].tolist(),
             "soilW": d["soilW"][i].tolist()} for i in range(n)]


def central_inputs(c):
    b, s, g = c["b"], c["s"], c["g"]
    return herd_path(b, s, g), {"mbs": model(b, g), "mss": model(s, g)}


DRAW_CASES = ["efficiency and grazing", "page scenario column", "gwpstar herd20 80", "soil rate regional",
              "soil measured", "soil exclude", "district topsoil", "ar5", "growing herd"]


@pytest.mark.parametrize("name", DRAW_CASES)
def test_shared_draws_match_run_by_run(name):
    c, n = CASES[name], 200
    d = draw(n, seed=7)
    herd, ctx = central_inputs(c)
    res = project(c["b"], c["s"], c["g"], herd, ctx, d)
    got = {k: {f: res[k][f] for f in ("gross", "soil", "net", "cum")} for k in ("b", "s")}
    for k, bs in band_set(res).items():
        got[k]["bands"] = bs
    [ref] = run_node("draws", [dict(c, draws=per_run(d, n))])
    assert_close(ref, plain(got), name)


STAT_CASES = ["default", "efficiency and grazing"]


@pytest.fixture(scope="module")
def node_mc():
    cases = [dict(CASES[n], runs=STAT_RUNS, seed=20250101) for n in STAT_CASES]
    return dict(zip(STAT_CASES, run_node("mc", cases)))


@pytest.mark.parametrize("name", STAT_CASES)
def test_bands_agree_statistically(name, node_mc):
    c = CASES[name]
    herd, ctx = central_inputs(c)
    got = monte_carlo(c["b"], c["s"], c["g"], herd, ctx, runs=STAT_RUNS, seed=1)
    worst = 0
    for k in ("b", "s"):
        for series in ("net", "cum"):
            ref = np.array(node_mc[name][k][series])  # (NY, 4): p5, p50, p95, mean
            py = got[k][series]
            width = ref[:, 2] - ref[:, 0]
            assert (width > 0).all()
            err = np.abs(py[:, :3] - ref[:, :3]) / width[:, None]
            worst = max(worst, err.max())
            assert (err <= STAT_TOL).all(), f"{name} {k}.{series}: worst {err.max():.4f} of band width"
    print(f"\n{name}: worst percentile gap {worst * 100:.2f}% of band width (limit {STAT_TOL * 100:.0f}%)")


def test_timing():
    c = CASES["efficiency and grazing"]
    herd, ctx = central_inputs(c)
    for n in (1000, 5000):
        t0 = time.perf_counter()
        monte_carlo(c["b"], c["s"], c["g"], herd, ctx, runs=n)
        print(f"\n{n} runs: {(time.perf_counter() - t0) * 1000:.0f} ms")
