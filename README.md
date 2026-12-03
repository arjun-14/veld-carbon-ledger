<div align="center">

# 🌿 Bonsmara VELD

### Visualizing Emissions and Livestock Decisions

**Compare how you farm today with a change, and test whether the carbon claim holds up.**

A greenhouse gas calculator built for South African beef herds.

### [**▶ Try it live at ledger.arjunadukathil.com**](https://ledger.arjunadukathil.com)

![IPCC 2019 Tier 2](https://img.shields.io/badge/IPCC_2019-Tier_2-2f7a45)
![Python](https://img.shields.io/badge/Python-FastAPI_+_NumPy-3776ab)
![Districts](https://img.shields.io/badge/districts-52-b5651d)
![Projection](https://img.shields.io/badge/projection-2025_to_2040-5d7f99)

<img src="screenshots/overview.png" alt="Bonsmara VELD with the calculation settings, the South African district map and the baseline and scenario results" width="100%">

</div>

## Why VELD?

Soil carbon can make a beef farm look climate neutral on paper. VELD shows what stands behind that number. It keeps gross emissions and soil carbon apart, puts a range around the projection and flags claims that need more evidence.

| | |
|---|---|
| 🐄 **A herd, not a headcount** | A cohort model carries cows and replacement heifers forward year by year, so herd changes take realistic time. |
| 🗺️ **Local soil context** | Pick any of 52 districts on the map to use its modelled topsoil carbon as the Tier 1 reference. |
| ⚖️ **Honest comparisons** | Baseline and scenario sit side by side, with GWP100 or GWP* for methane. |
| 🌱 **Four soil carbon methods** | IPCC Tier 1 stock change, a literature rate, your own farm measurements, or none at all. |
| 📉 **Uncertainty in plain sight** | A seeded Monte Carlo draws the 5 to 95% range, so the same inputs always give the same picture. |
| 🧾 **Evidence you can hand over** | Save a scenario, share it as a code, or print an evidence pack for a buyer, adviser or auditor. |

## 📸 A quick tour

The screenshots below show a 300 cow Highveld herd in uMgungundlovu, with the **Herd efficiency** and **Planned grazing** levers switched on.

### The verdict at a glance

Each side gets a net figure, its parts and a credibility label. Here the scenario drops below zero, and VELD marks it **Needs evidence**.

<img src="screenshots/cards.png" alt="Baseline card at 1,137 t CO2e per year marked Defensible, beside a scenario card at minus 113 marked Needs evidence" width="100%">

### See where it comes from, and whether soil can cancel it

<p align="center">
<img src="screenshots/charts.png" alt="Emissions by source for baseline and scenario, and a chart of the share of emissions that soil carbon is claimed to cancel" width="75%">
</p>

### Look ahead to 2040

Follow the running total or each single year. Drag across the chart to move through time. The wide band in this example shows how uncertain the soil carbon part is.

<img src="screenshots/timeline.png" alt="Running total of net emissions from 2025 to 2040 with a 5 to 95 percent range" width="100%">

### Benchmark your district

<img src="screenshots/district-map.png" alt="Map of South African districts coloured by soil carbon change since 1990, with the topsoil reference for uMgungundlovu" width="100%">

### Check the claim before you make it

The report tab lists credibility checks with their sources, then packages the run for sharing.

<img src="screenshots/report.png" alt="Report tab with credibility checks, scenario saving and the evidence pack" width="100%">

### In your pocket

<p align="center">
<img src="screenshots/mobile.png" alt="Bonsmara VELD on a phone screen" width="300">
</p>

## 🚀 Get started in a minute

1. Open [ledger.arjunadukathil.com](https://ledger.arjunadukathil.com).
2. Choose your region and, if you like, your district.
3. Enter your herd, land and inputs in the **Baseline** column.
4. Pull a lever (**Herd efficiency**, **Stock to capacity**, **Planned grazing** or **No burning**) or edit the **Scenario** column yourself.
5. Open **Report** to check the claim and save the evidence.

## 🔬 The science inside

* **Emissions:** IPCC 2019 Tier 2 for enteric methane, plus dung and urine, veld fires, bought feed, fuel, electricity and fertiliser.
* **Methane over time:** GWP100 (AR6 or AR5 values), or GWP* following Smith, Cain and Allen (2021).
* **Soil carbon:** reference stocks by region or from ISRIC SoilGrids 2.0 by district.
* **Tested:** the Python model is checked against the original JavaScript reference across 31 scenarios and all 52 districts.

> **Please note:** results are indicative. Soil carbon figures are not creditable, and regional defaults should be replaced with your own samples and local assessments before supporting any claim.

## 🎓 About

Built for Dr. Karun Kaniyamattam's AI for Sustainable Livestock Systems Lab, Texas A&M AgriLife Research.

---

# 🛠️ For developers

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
- `screenshots/`: the images used in this README.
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

The app runs on Vercel Hobby. The Vercel project is connected to this repository, so a push to `main` deploys to production and a push to any other branch gets a preview URL. Vercel detects the FastAPI preset from `requirements.txt` and `api/index.py`, and sends every request to the app with its original path, so no `vercel.json` is needed. Do not add rewrites for `/api`: in this preset a rewrite passes the destination path to the app, which then returns 404. `.vercelignore` keeps the tests and local files out of the upload.

```sh
npx vercel deploy                 # preview deployment
npx vercel promote <preview url>  # move a checked preview to production
```

The custom domain is a DNS only CNAME record in Cloudflare pointing `ledger` at Vercel. The Texas A&M network filters `vercel.app` addresses through Cisco Umbrella, so share the custom domain, which loads on campus.

## Model notes

- Choosing a district changes only the reference soil carbon stock used by the Tier 1 soil method. The scenario column defaults to Nominal veld condition in 20 years against Fair now, so the soil term is non zero and changing district visibly moves it. The baseline column stays Fair to Fair, so its soil term is zero.
- Choosing a district does not change the region. Gross emissions use the region's leaching, fire fuel load and digestibility.
