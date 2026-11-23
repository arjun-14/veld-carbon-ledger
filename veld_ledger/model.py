"""Deterministic ledger model, ported line for line from ledger/index.html.

model() uses plain arithmetic, so the uncertainty multipliers in `u` may be floats (central run)
or numpy arrays of shape (N,) (Monte Carlo). Everything else is a float.
"""
import math
import re

import numpy as np

from .data import DISTRICTS, FERR, INTERP, RATES, REG, TOPSOIL

N2O_N = 44 / 28
C_CO2 = 44 / 12
ONE = {"ym": 1, "man": 1, "n2o": 1, "fire": 1}
Y0, Y1 = 2025, 2040
NY = Y1 - Y0 + 1
CULLSPEED, GAIN = 0.5, 0.25


# ---------- JavaScript semantics the model relies on ----------
def js_num_or(v, default):
    """`+v || default`: a missing, unparseable, NaN or zero value falls back to default."""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return default if (x != x or x == 0) else x


def js_parse_int(v):
    """parseInt(v, 10), returning None for NaN."""
    m = re.match(r"\s*([+-]?\d+)", "" if v is None else str(v))
    return int(m.group(1)) if m else None


def js_round(x):
    """Math.round: halves round up."""
    return math.floor(x + 0.5)


def district_name(g):
    i = js_parse_int(g.get("district"))
    return DISTRICTS[i] if i is not None and 0 <= i < len(DISTRICTS) else None


def soc_ref(g):
    name = district_name(g)
    if g.get("ref") != "regional" and name in TOPSOIL:
        return TOPSOIL[name]
    return REG[g["region"]]["soc"]


def lsu_of(w):
    return math.pow(w / 450, 0.75)


# ---------- model ----------
def model(p, g, h=None, u=None):
    r = REG[g["region"]]
    ar5 = g.get("ar") == "ar5"
    GC, GN = (28, 265) if ar5 else (27, 273)
    U = u or ONE
    gridF = g["gridF"] if g.get("gridF") is not None else g["gridStart"]
    de = p["de"]
    ym = (0.07 if de <= 62 else 0.063) * U["ym"]
    nCows = h["cows"] if h is not None else p["cows"]
    bulls = h["bulls"] if h is not None else p["cows"] / max(p["bullRatio"], 1)
    weaned = h["weaned"] if h is not None else p["cows"] * p["weanPct"] / 100
    kept = p["cows"] * p["replRate"] / 100
    cohorts = max((p["heiferAge"] - p["weanAge"]) / 12, 0)
    heifN = h["heif"] if h is not None else kept * cohorts
    hWt = (p["weanWt"] + 0.85 * p["cowWt"]) / 2
    calfWt = (35 + p["weanWt"]) / 2
    calfDays = p["weanAge"] * 30.4
    classes = [
        (nCows, p["cowWt"], 365, p["dmi"]),
        (bulls, 750, 365, p["dmi"]),
        (heifN, hWt, 365, p["dmi"]),
        (weaned, calfWt, calfDays, 1.0),  # forage share of intake before weaning
    ]
    ent = manCH4 = nex = lsu = 0
    for n, w, d, i in classes:
        dmi = w * i / 100
        ge = dmi * 18.45
        ent = ent + n * ge * ym / 55.65 * d
        vs = dmi * (1 - de / 100) * 0.92
        manCH4 = manCH4 + n * vs * d * 0.13 * 0.67 * 0.0047 * U["man"]
        nex = nex + n * dmi * (p["cp"] / 100) / 6.25 * (1 - 0.07) * d
        lsu = lsu + n * lsu_of(w) * d / 365
    lickKg = nCows * p["lickKg"] * p["lickDays"]
    nex = nex + lickKg * p["ureaPct"] / 100 * 0.46
    exN2O = nex * (0.004 + 0.21 * 0.010 + r["leach"] * 0.011) * N2O_N * U["n2o"]
    fertN2O = p["fertN"] * (0.01 + 0.11 * 0.010 + r["leach"] * 0.011) * N2O_N * U["n2o"]
    burnDM = p["burnHa"] * U["fire"] * r["fuel"] * 1000 * 0.74
    fireCH4 = burnDM * 2.3 / 1000
    fireN2O = burnDM * 0.21 / 1000

    # The fixed GWP* factor is the steady state figure used on the cards; the year by year series
    # builds GWP* from an emissions history in project().
    ch4Livestock = (ent + manCH4) / 1000
    chFactor = GC
    if g.get("metric") == "gwpstar":
        chFactor = GC * (4.53 - 4.25 * (p["herd20"] / 100))
    t = {
        "enteric": ent / 1000 * chFactor,
        "manure": manCH4 / 1000 * chFactor + exN2O / 1000 * GN,
        "fire": fireCH4 / 1000 * GC + fireN2O / 1000 * GN,
        "feed": (p["concT"] * 1.2 + p["hayT"] * 0.2) + lickKg * 0.8 / 1000,
        "energy": (p["diesel"] * 2.68 + p["elec"] * gridF) / 1000,
        "fert": (p["fertN"] * 4) / 1000 + fertN2O / 1000 * GN,
    }
    gross = 0
    for v in t.values():
        gross = gross + v

    soilC = 0
    rateUsed = 0
    soil_m = g.get("soil")
    if soil_m == "tier1":
        soilC = p["area"] * soc_ref(g) * (float(p["fmgTgt"]) - float(p["fmgNow"])) / 20
    elif soil_m == "rate":
        rateUsed = r["band"][1] if g.get("rate") == "regional" else RATES[g["rate"]]
        soilC = p["area"] * (p["seqFrac"] / 100) * rateUsed
    elif soil_m == "measured":
        soilC = p["area"] * p["measRate"]
    soil = -soilC * C_CO2
    net = gross + soil

    sold = h["sold"] if h is not None else max(weaned * (1 - p["mort"] / 100) - kept, 0)
    culls = h["culls"] if h is not None else max(kept - p["cows"] * p["mort"] / 100, 0)
    lw = sold * p["weanWt"] + culls * p["cowWt"]
    return {"t": t, "gross": gross, "soil": soil, "net": net, "soilC": soilC, "rateUsed": rateUsed,
            "lw": lw, "sold": sold, "culls": culls, "lsu": lsu, "haLsu": p["area"] / max(lsu, 1e-6),
            "ch4t": ch4Livestock, "perHaRate": gross / (max(p["area"], 1) * C_CO2),
            "soilRateHa": soilC / max(p["area"], 1), "weaned": weaned, "kept": kept}


# ---------- year by year projection, 2025 to 2040 ----------
def grid_at(g, t):
    return g["gridStart"] * math.pow(1 - g["gridDecl"] / 100, t)


def params_at(b, s, f):
    """Inputs for year t of the transition: rates move from baseline to scenario as f runs 0 to 1."""
    q = dict(s)
    for k in INTERP:
        q[k] = b[k] + (s[k] - b[k]) * f
    return q


def ramp_of(g):
    return max(1, js_num_or(g.get("ramp"), 1))


def herd_path(b, s, g):
    """Cohort model for the scenario herd, starting from today's (baseline) steady state herd."""
    R = ramp_of(g)
    out = []
    co0 = max((b["heiferAge"] - b["weanAge"]) / 12, 0)

    def cl(v):
        return min(1, max(0, v))

    C = b["cows"]
    k0 = C * b["replRate"] / 100
    hp = [k0 * (1 if i == 0 else 1 - cl(i + 1 - co0)) for i in range(math.ceil(co0 + 1e-9))]
    for t in range(NY):
        f = min(1, (t + 1) / R)
        q = params_at(b, s, f)
        x = q["replRate"] / 100
        co = max((q["heiferAge"] - q["weanAge"]) / 12, 0)
        tgt = s["cows"]
        weaned = C * q["weanPct"] / 100
        bulls = C / max(q["bullRatio"], 1)
        heif = 0
        for i, v in enumerate(hp):
            heif = heif + v * (min(1, co) if i == 0 else 1)
        stock = C + heif
        stockT = tgt * (1 + x * co)
        avail = 0.5 * weaned * (1 - q["mort"] / 100)
        kept = min(max(x * tgt + GAIN * (stockT - stock), 0), avail)
        over = max(C - tgt, 0) * CULLSPEED
        enter = 0
        rest = []
        for i, v in enumerate(hp):
            prev = 0 if i == 0 else cl(i + 1 - co)
            cum = cl(i + 2 - co)
            e = v if prev >= 1 else v * (cum - prev) / (1 - prev)
            enter += e
            rest.append(v - e)
        out.append({"cows": C, "bulls": bulls, "heif": heif, "weaned": weaned, "kept": kept,
                    "sold": max(weaned * (1 - q["mort"] / 100) - kept, 0),
                    "culls": max(x * C - C * q["mort"] / 100, 0) + over})
        C = max(C * (1 - x) + enter - over, 0)
        hp = [kept] + rest[:7]
    return out


def soil_shape(n, g):
    """Share of the 20 year Tier 1 total reached after n years ("even" or front loaded "curve")."""
    if n <= 0:
        return 0
    if n >= 20:
        return 1
    if g.get("shape") == "even":
        return n / 20
    k = 3 / max(js_num_or(g.get("t95"), 20), 1)
    return (1 - math.exp(-k * n)) / (1 - math.exp(-k * 20))


def soil_path(G20, g, wx=None):
    """Yearly soil flux, t CO2e. G20 may be a float or an (N,) array; wx an (N, NY) weather array."""
    D = np.array([soil_shape(t + 1, g) - soil_shape(t, g) for t in range(NY)])
    a = np.multiply.outer(-np.asarray(G20, dtype=float) * C_CO2, D)
    return a * wx if wx is not None else a


def soil_g20(p, g, Fd=None):
    a = Fd[str(p["fmgNow"])] if Fd is not None else float(p["fmgNow"])
    b = Fd[str(p["fmgTgt"])] if Fd is not None else float(p["fmgTgt"])
    return p["area"] * soc_ref(g) * (b - a)


def soil_range(p, g, m):
    """Least and most soil gain over 20 years (t C): about a 90% range."""
    c = m["soilC"] * 20
    if g.get("soil") == "exclude":
        return [0, 0]
    if g.get("soil") == "tier1":
        fn, ft = float(p["fmgNow"]), float(p["fmgTgt"])
        if fn == ft:
            return [c, c]
        sn = 0.5 * FERR.get(str(p["fmgNow"]), 0.4) * fn
        st = 0.5 * FERR.get(str(p["fmgTgt"]), 0.4) * ft
        sd = math.hypot(sn, st) * 1.645 * p["area"] * soc_ref(g)
        return [c - sd, c + sd]
    return [c * 0.5, c * 1.5]


def pack(gross, soil):
    net = gross + soil
    return {"gross": gross, "soil": soil, "net": net,
            "cum": np.cumsum(net, axis=-1), "cumGross": np.cumsum(gross, axis=-1)}


def project(b, s, g, herd, ctx, d=None):
    """One pass over 2025 to 2040. d holds Monte Carlo draws (arrays over runs) or None for the central run.
    Series come back with shape (NY,) for the central run and (N, NY) for draws."""
    gm = dict(g, metric="gwp100")
    GC = 28 if g.get("ar") == "ar5" else 27
    R = ramp_of(g)
    non = {"b": [], "s": []}
    ch4 = {"b": [], "s": []}
    for t in range(NY):
        gt = dict(gm, gridF=grid_at(g, t))
        u = ONE if d is None else {"ym": d["u"]["ym"], "man": d["u"]["man"], "n2o": d["u"]["n2o"],
                                   "fire": d["fire"][..., t]}
        mb = model(b, gt, None, u)
        ms = model(params_at(b, s, min(1, (t + 1) / R)), gt, herd[t], u)
        non["b"].append(mb["gross"] - GC * mb["ch4t"])
        ch4["b"].append(mb["ch4t"])
        non["s"].append(ms["gross"] - GC * ms["ch4t"])
        ch4["s"].append(ms["ch4t"])
    # GWP* needs methane 20 years earlier for every year: 2005 to 2020 comes from the herd history
    # input, growing or shrinking steadily to today's baseline level.
    E0 = ch4["b"][0]
    r = max(float(b["herd20"]), 0) / 100
    star = g.get("metric") == "gwpstar"

    def hist(y):
        return E0 * math.pow(r, (Y0 - y) / 20)

    out = {}
    for k in ("b", "s"):
        gross = np.stack([nm + GC * ((4.53 * q - 4.25 * hist(Y0 + t - 20)) if star else q)
                          for t, (nm, q) in enumerate(zip(non[k], ch4[k]))], axis=-1)
        p = b if k == "b" else s
        m = ctx["mbs"] if k == "b" else ctx["mss"]
        if g.get("soil") == "exclude":
            G = 0
        elif d is not None and g.get("soil") == "tier1":
            G = soil_g20(p, g, d["Fd"])
        else:
            G = m["soilC"] * 20 * (d["sm"] if (d is not None and g.get("soil") != "tier1") else 1)
        out[k] = pack(gross, soil_path(G, g, d["soilW"] if d is not None else None))
    return out


def cap_fit_cows(s, g):
    """Capacity preset: scale scenario cows so stocking meets grazing capacity.
    Returns None where the page would get Infinity or NaN (for example a capacity of 0)."""
    q = dict(s)
    try:
        for _ in range(30):
            m = model(q, g)
            ratio = (q["area"] / q["cap"]) / m["lsu"]
            q["cows"] = max(5, js_round(q["cows"] * ratio))
    except (ZeroDivisionError, OverflowError, ValueError):
        return None
    return q["cows"]


def build_series(b, s, g):
    """Cards, central series, soil ranges and herd path. Monte Carlo bands are added separately."""
    mbs, mss = model(b, g), model(s, g)
    herd = herd_path(b, s, g)
    ctx = {"mbs": mbs, "mss": mss}
    ser = project(b, s, g, herd, ctx, None)
    for k, p, m in (("b", b, mbs), ("s", s, mss)):
        lo_g, hi_g = soil_range(p, g, m)
        lo, hi = soil_path(lo_g, g), soil_path(hi_g, g)
        ser[k].update(soilLeast=lo, soilMost=hi, cumLeast=np.cumsum(lo), cumMost=np.cumsum(hi))
    return {"cards": {"b": mbs, "s": mss}, "series": {"b": ser["b"], "s": ser["s"], "herd": herd},
            "ctx": ctx, "capFitCows": cap_fit_cows(s, g),
            "soilUsed2040": soil_shape(NY, g)}
