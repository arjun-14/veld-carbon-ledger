"""FastAPI app: one stateless endpoint returning the cards, the 2025 to 2040 series and the Monte Carlo band."""
import math
from pathlib import Path
from typing import Annotated, Literal, Union

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, create_model

from .data import DEFAULT_G, FIELDS, FMG, REG, RATES
from .model import build_series
from .montecarlo import DEFAULT_RUNS, DEFAULT_SEED, MAX_RUNS, MIN_RUNS, monte_carlo

Num = Annotated[float, Field(allow_inf_nan=False)]

# One farm column (baseline or scenario), field for field as the page's state.b and state.s.
Column = create_model(
    "Column", __config__=ConfigDict(extra="ignore"),
    **{f: ((Literal[tuple(FMG)] if kind == "sel" else Num), ...) for f, _, kind in FIELDS})


class Settings(BaseModel):
    """The page's state.g. Display only keys such as year and tlview are accepted and ignored."""
    model_config = ConfigDict(extra="ignore")
    region: Literal[tuple(REG)] = DEFAULT_G["region"]
    metric: Literal["gwp100", "gwpstar"] = DEFAULT_G["metric"]
    soil: Literal["tier1", "rate", "measured", "exclude"] = DEFAULT_G["soil"]
    rate: Literal[tuple(RATES)] = DEFAULT_G["rate"]
    district: Union[str, int, None] = DEFAULT_G["district"]
    ref: Literal["district", "regional"] = DEFAULT_G["ref"]
    ar: Literal["ar5", "ar6"] = DEFAULT_G["ar"]
    ramp: Num = DEFAULT_G["ramp"]
    shape: Literal["curve", "even"] = DEFAULT_G["shape"]
    t95: Num = DEFAULT_G["t95"]
    gridStart: Num = DEFAULT_G["gridStart"]
    gridDecl: Num = DEFAULT_G["gridDecl"]
    band: bool = DEFAULT_G["band"]


class LedgerRequest(BaseModel):
    b: Column
    s: Column
    g: Settings = Settings()
    runs: int = Field(DEFAULT_RUNS, ge=MIN_RUNS, le=MAX_RUNS)
    seed: int = Field(DEFAULT_SEED, ge=0, le=2**32 - 1)


NOT_FINITE = "These inputs do not give a finite result. Check for zero or extreme values."


def to_plain(x):
    if isinstance(x, dict):
        return {k: to_plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [to_plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    return x


def all_finite(x):
    if isinstance(x, dict):
        return all(all_finite(v) for v in x.values())
    if isinstance(x, list):
        return all(all_finite(v) for v in x)
    return not isinstance(x, float) or math.isfinite(x)


def run_ledger(req: LedgerRequest):
    b, s, g = req.b.model_dump(), req.s.model_dump(), req.g.model_dump()
    try:
        with np.errstate(all="ignore"):
            out = build_series(b, s, g)
            bands = (monte_carlo(b, s, g, out["series"]["herd"], out["ctx"], req.runs, req.seed)
                     if g["band"] else None)
    except (ZeroDivisionError, OverflowError, ValueError):
        raise HTTPException(422, NOT_FINITE)
    body = to_plain({"cards": out["cards"], "series": out["series"], "bands": bands,
                     "capFitCows": out["capFitCows"], "soilUsed2040": out["soilUsed2040"],
                     "meta": {"runs": req.runs if g["band"] else 0, "seed": req.seed}})
    if not all_finite(body):
        raise HTTPException(422, NOT_FINITE)
    return body


app = FastAPI(title="Veld Carbon Ledger API")


@app.exception_handler(RequestValidationError)
async def bad_input(request, exc):
    parts = [".".join(str(p) for p in e["loc"][1:]) + ": " + e["msg"] for e in exc.errors()[:3]]
    return JSONResponse(status_code=422, content={"detail": "Input not valid. " + "; ".join(parts)})


@app.post("/api/ledger")
def ledger(req: LedgerRequest):
    return run_ledger(req)


@app.get("/api/health")
def health():
    return {"ok": True}


PAGE = Path(__file__).resolve().parent.parent / "ledger" / "index.html"


@app.get("/", include_in_schema=False)
def page():
    """Serves the page when running locally with uvicorn. On Vercel the page is a static file."""
    return FileResponse(PAGE)
