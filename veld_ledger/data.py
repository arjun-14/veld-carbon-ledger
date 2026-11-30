"""Constant tables for the ledger model, copied from ledger/index.html."""

REG = {
    "highveld": {"soc": 50, "band": [0.05, 0.30], "leach": 0.24, "cap": 5, "de": 56, "fuel": 4.0},
    "montane": {"soc": 80, "band": [0.10, 0.40], "leach": 0.24, "cap": 3.5, "de": 52, "fuel": 5.0},
    "bushveld": {"soc": 30, "band": [0.03, 0.20], "leach": 0, "cap": 7, "de": 57, "fuel": 3.0},
    "kalahari": {"soc": 15, "band": [0, 0.05], "leach": 0, "cap": 12, "de": 55, "fuel": 2.0},
    "karoo": {"soc": 10, "band": [0, 0.03], "leach": 0, "cap": 20, "de": 53, "fuel": 1.0},
}

# District names in the page's DIST order; the page sends a district as its index in this list.
DISTRICTS = ["Alfred Nzo","Amathole","Buffalo City","Chris Hani","Joe Gqabi","Nelson Mandela Bay","OR Tambo","Sarah Baartman","Fezile Dabi","Lejweleputswa","Mangaung","Thabo Mofutsanyane","Xhariep","City of Johannesburg","City of Tshwane","Ekurhuleni","Sedibeng","West Rand","Amajuba","Harry Gwala","King Cetshwayo","Ugu","Umkhanyakude","Umzinyathi","Zululand","eThekwini","iLembe","uMgungundlovu","uThukela","Capricorn","Mopani","Sekhukhune","Vhembe","Waterberg","Ehlanzeni","Gert Sibande","Nkangala","Bojanala","Dr Kenneth Kaunda","Dr Ruth Segomotsi Mompati","Ngaka Modiri Molema","Frances Baard","John Taolo Gaetsewe","Namakwa","Pixley ka Seme","ZF Mgcawu","Cape Winelands","Central Karoo","City of Cape Town","Garden Route","Overberg","West Coast"]

# Topsoil (0 to 30 cm) organic carbon stock, ISRIC SoilGrids 2.0, t C/ha averaged over each district.
TOPSOIL = {"ZF Mgcawu": 16.5, "John Taolo Gaetsewe": 18.5, "Pixley ka Seme": 20.2, "Dr Ruth Segomotsi Mompati": 20.3, "Namakwa": 21.4, "Frances Baard": 22.1, "Central Karoo": 24.0, "Lejweleputswa": 26.0, "Ngaka Modiri Molema": 26.6, "Xhariep": 26.8, "Mangaung": 30.4, "Dr Kenneth Kaunda": 30.5, "Waterberg": 30.6, "Capricorn": 31.1, "Vhembe": 31.1, "Mopani": 31.3, "Bojanala": 33.3, "Fezile Dabi": 35.0, "Sedibeng": 35.3, "City of Tshwane": 35.4, "West Rand": 36.0, "Sarah Baartman": 36.5, "Ekurhuleni": 37.1, "Sekhukhune": 37.1, "West Coast": 37.4, "City of Johannesburg": 38.7, "Nkangala": 38.9, "Chris Hani": 39.3, "Thabo Mofutsanyane": 40.6, "Cape Winelands": 41.0, "Ehlanzeni": 41.0, "Joe Gqabi": 43.0, "Umkhanyakude": 43.9, "Garden Route": 44.5, "Gert Sibande": 44.7, "Amajuba": 46.0, "uThukela": 47.5, "Nelson Mandela Bay": 47.8, "Overberg": 48.6, "City of Cape Town": 49.6, "eThekwini": 49.9, "Umzinyathi": 50.7, "iLembe": 50.8, "King Cetshwayo": 51.8, "Zululand": 51.9, "Amathole": 52.0, "Alfred Nzo": 52.4, "OR Tambo": 52.5, "Ugu": 53.6, "Buffalo City": 55.4, "Harry Gwala": 60.9, "uMgungundlovu": 62.4}

# Fixed sequestration rates, t C/ha/yr. "regional" uses the upper end of the region's band.
RATES = {"fao": 0.35, "regional": None, "amp": 3.59}

FMG = ["0.70", "0.95", "1.00", "1.14"]

# IPCC 2019 Table 6.2 errors on the FMG factors: two standard deviations as a share of the mean.
FERR = {"0.70": 0.40, "0.95": 0.14, "1.00": 0, "1.14": 0.11}

# Input fields in page order: (id, default, kind). kind is "sel" for veld condition selects,
# "reg" when the default comes from the region, otherwise None.
FIELDS = [
    ("cows", 300, None), ("cowWt", 450, None), ("bullRatio", 25, None), ("weanPct", 62, None),
    ("weanWt", 200, None), ("weanAge", 7, None), ("replRate", 16, None), ("mort", 4, None),
    ("heiferAge", 36, None),
    ("area", 2100, None), ("cap", None, "reg"), ("de", None, "reg"), ("cp", 7, None),
    ("dmi", 2.2, None), ("burnHa", 300, None),
    ("fmgNow", "0.95", "sel"), ("fmgTgt", "0.95", "sel"), ("seqFrac", 0, None),
    ("measRate", 0, None), ("measDepth", 30, None),
    ("lickKg", 0.2, None), ("lickDays", 150, None), ("ureaPct", 10, None), ("concT", 6, None),
    ("hayT", 30, None), ("fertN", 0, None), ("diesel", 5000, None), ("elec", 8000, None),
    ("herd20", 100, None),
]

# Fields that jump straight to the scenario value instead of moving over the transition years.
NOGROW = {"cows", "area", "herd20", "fmgNow", "fmgTgt", "seqFrac", "measRate", "measDepth"}

# Fields that move from baseline to scenario over the transition (paramsAt).
INTERP = [f for f, _, kind in FIELDS if kind != "sel" and f not in NOGROW]

DEFAULT_G = {"region": "highveld", "metric": "gwp100", "soil": "tier1", "rate": "fao", "district": "",
             "ref": "district", "year": 2030, "tlview": "total", "ar": "ar6", "ramp": 4, "shape": "curve",
             "t95": 20, "gridStart": 0.94, "gridDecl": 2, "band": True}


def default_inputs(region="highveld"):
    """The page's starting columns: both baseline and scenario hold the baseline defaults."""
    r = REG[region]
    col = {f: (r[f] if kind == "reg" else d) for f, d, kind in FIELDS}
    return dict(col), dict(col)
