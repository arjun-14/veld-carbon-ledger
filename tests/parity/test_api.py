"""The /api/ledger endpoint: response shape, one value check against Node, settings and bad input."""
from fastapi.testclient import TestClient

from test_central import CASES, assert_close, run_node
from veld_ledger.app import app

client = TestClient(app)


def post(case, **extra):
    return client.post("/api/ledger", json=dict(case, **extra))


def test_shape_and_central_values_match_node():
    c = CASES["efficiency and grazing"]
    r = post(c)
    assert r.status_code == 200, r.text
    j = r.json()
    for k in ("b", "s"):
        for f in ("gross", "soil", "net", "cum", "cumGross", "soilLeast", "soilMost", "cumLeast", "cumMost"):
            assert len(j["series"][k][f]) == 16
        for f in ("net", "cum"):
            assert len(j["bands"][k][f]) == 16 and all(len(row) == 4 for row in j["bands"][k][f])
    assert len(j["series"]["herd"]) == 16
    assert j["meta"] == {"runs": 1000, "seed": 20250101}
    [ref] = run_node("central", [c])
    assert_close(ref, {k: j[k] for k in ("cards", "series", "capFitCows", "soilUsed2040")})


def test_year_and_view_do_not_change_the_response():
    c = CASES["efficiency and grazing"]
    a = post(dict(c, g=dict(c["g"], year=2026, tlview="year"))).json()
    b = post(dict(c, g=dict(c["g"], year=2040, tlview="total"))).json()
    assert a == b


def test_band_off_and_run_count():
    c = CASES["default"]
    assert post(dict(c, g=dict(c["g"], band=False))).json()["bands"] is None
    assert post(c, runs=5000).json()["meta"]["runs"] == 5000
    assert post(c, runs=50).status_code == 422
    assert post(c, runs=6000).status_code == 422


def test_bad_input_is_a_readable_422():
    c = CASES["default"]
    r = post(dict(c, s=dict(c["s"], fmgTgt="0.9")))
    assert r.status_code == 422 and r.json()["detail"].startswith("Input not valid.")
    r = post(dict(c, b={k: v for k, v in c["b"].items() if k != "cows"}))
    assert r.status_code == 422 and "cows" in r.json()["detail"]


def test_zero_capacity_gives_no_cap_fit_but_still_answers():
    c = CASES["default"]
    r = post(dict(c, s=dict(c["s"], cap=0)))
    assert r.status_code == 200 and r.json()["capFitCows"] is None
