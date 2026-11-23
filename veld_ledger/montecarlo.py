"""Monte Carlo band, vectorised over runs.

Same distributions and clips as drawOne in ledger/index.html. Coefficient errors are drawn once per run
and held for every year; weather terms (fire, soil) are drawn each year. All runs go through project()
together as numpy arrays of shape (N,) or (N, NY).
"""
import math

import numpy as np

from .data import FERR
from .model import NY, project

DEFAULT_RUNS = 1000
MIN_RUNS, MAX_RUNS = 100, 5000
DEFAULT_SEED = 20250101


def draw(n, seed):
    rng = np.random.default_rng(seed)

    def z(*shape):
        return rng.standard_normal(shape or (n,))

    u = {"ym": np.maximum(0.5, 1 + 0.10 * z()),
         "man": np.maximum(0.3, 1 + 0.17 * z()),
         "n2o": np.exp(math.log(2) / 2 * z())}
    Fd = {k: float(k) * (1 + 0.5 * e * z()) for k, e in FERR.items()}
    sm = np.minimum(2, np.maximum(0, 1 + 0.30 * z()))
    fire = np.exp(0.3 * z(n, NY) - 0.045)
    soilW = np.minimum(3, np.maximum(-1, 1 + 0.5 * z(n, NY)))
    return {"u": u, "Fd": Fd, "sm": sm, "fire": fire, "soilW": soilW}


def bands(runs):
    """Per year [5th, 50th, 95th percentile, mean] over runs; runs has shape (N, NY).
    numpy's linear method is the same interpolation as the page's pct()."""
    p = np.percentile(runs, [5, 50, 95], axis=0, method="linear")
    return np.stack([p[0], p[1], p[2], runs.mean(axis=0)], axis=-1)


def band_set(res):
    return {k: {"net": bands(res[k]["net"]), "cum": bands(res[k]["cum"])} for k in ("b", "s")}


def monte_carlo(b, s, g, herd, ctx, runs=DEFAULT_RUNS, seed=DEFAULT_SEED):
    return band_set(project(b, s, g, herd, ctx, draw(runs, seed)))
