# AI for Sustainable Livestock Systems Lab

Work for Dr. Karun Kaniyamattam's lab, Texas A&M AgriLife Research.

## Veld Carbon Ledger

A greenhouse gas calculator for South African beef herds. It covers IPCC 2019 Tier 2 emissions, a cohort herd model, soil carbon by four methods (Tier 1 stock change, literature rate, measured on farm, excluded), a 2025 to 2040 projection with an optional GWP* view, and a seeded Monte Carlo band (5th, 50th and 95th percentiles).

Live at https://ledger.arjunadukathil.com.

The model runs in Python behind a FastAPI app. The page sends its inputs to the API and draws everything from the one response, so moving the year slider or dragging the chart does not call the API again.

## Contents

- `ledger/index.html`: the page. Originally copied from the published page (method version 2026-11-23, artifact version 1795452802-077f); it now calls the API instead of computing the model in the browser.
- `veld_ledger/`: the Python package.
  - `data.py`: regions, district topsoil stocks, rates, input fields and defaults.
  - `model.py`: the deterministic model, herd path, soil functions and the 2025 to 2040 projection, ported line for line from the page.
  - `montecarlo.py`: the Monte Carlo, vectorised with numpy so all runs go through the projection at once.
  - `app.py`: the FastAPI app.
- `api/index.py`: the Vercel entry point.
- `tests/monte_carlo/`: the Node copy of the original JavaScript model, kept as the reference. `run.js` compares 300, 1000 and 5000 runs across seeds; `one.js` shows the band for the fixed seed.
- `tests/parity/`: tests that run the same inputs through the Node reference and the Python port.

## API

`POST /api/ledger` takes the page's state:

```json
{ "b": { ...baseline inputs }, "s": { ...scenario inputs }, "g": { ...settings }, "runs": 1000, "seed": 20250101 }
```

`runs` is optional (default 1000, allowed 100 to 5000) and so is `seed` (default 20250101). Display settings such as `year` and `tlview` are accepted and ignored.

The response holds `cards` (the steady state figures for each column), `series` (gross, soil, net and running totals for 2025 to 2040, the soil ranges and the herd path), `bands` (per year `[p5, p50, p95, mean]`, or null when the band is off), `capFitCows` (for the capacity preset), `soilUsed2040` and `meta`. Invalid input returns 422 with a readable message.

`GET /api/health` returns `{"ok": true}`.

## Running locally

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt uvicorn httpx pytest
.venv/bin/uvicorn veld_ledger.app:app --port 8765
```

Then open http://127.0.0.1:8765/. The app serves the page at `/`.

## Tests

The parity tests need Node, because they call the reference model in `tests/monte_carlo/harness.js`.

```sh
.venv/bin/python -m pytest tests/parity
```

They check that:

- the central run matches the Node reference to a relative tolerance of 1e-9 across 31 scenarios (presets, GWP*, each soil method, every region and more) and all 52 districts;
- with the same random draws, the vectorised Monte Carlo matches the reference run by run;
- at 20000 runs, with independent random streams, the 5th, 50th and 95th percentiles agree within 3% of the band width in every year;
- the API returns the right shape, ignores the year and view, and rejects bad input.

## Deployment

The app runs on Vercel Hobby. Vercel detects the FastAPI preset from `requirements.txt` and `api/index.py`, and sends every request to the app with its original path, so no `vercel.json` is needed. Do not add rewrites for `/api`: in this preset a rewrite passes the destination path to the app, which then returns 404. `.vercelignore` keeps the tests and local files out of the upload.

```sh
npx vercel deploy                 # preview deployment
npx vercel promote <preview url>  # move a checked preview to production
```

The custom domain is a DNS only CNAME record in Cloudflare pointing `ledger` at Vercel. The Texas A&M network filters `vercel.app` addresses through Cisco Umbrella, so share the custom domain, which loads on campus.

## Model notes

- Choosing a district changes only the reference soil carbon stock used by the Tier 1 soil method. The scenario column defaults to Nominal veld condition in 20 years against Fair now, so the soil term is non zero and changing district visibly moves it. The baseline column stays Fair to Fair, so its soil term is zero.
- Choosing a district does not change the region. Gross emissions use the region's leaching, fire fuel load and digestibility.
