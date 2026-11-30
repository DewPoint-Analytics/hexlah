"""Getting around: public transport ridership (data.gov.my) and vehicle registrations (JPJ via data.gov.my).

Inputs (inputs/transport/):
  ridership_headline.csv                    daily trips per service, 2019 to 31 Oct 2026 (data.gov.my ridership_headline)
  vehicle_registrations_2026_jan_oct.csv    cars and motorcycles registered Jan-Oct 2026, by state and fuel, summarised
                                            from data.gov.my registration_transactions_car / _motorcycle (2026 files)

Malaysia publishes no survey of how workers get to work, so the City View's Commute row shows something else, said
plainly: how a city's public-transport trips on an average weekday split between services. Trips are journeys, not
people; a commuter going to work and back makes two.
"""
import csv

WINDOW = ("2025-11-01", "2026-10-31")       # the latest 12 months in the file
SERVICES = {   # column → (row key, label)
    "rail_mrt_kajang": ("mrt", "MRT Kajang Line"), "rail_mrt_pjy": ("mrt", "MRT Putrajaya Line"),
    "rail_lrt_kj": ("lrt", "LRT Kelana Jaya Line"), "rail_lrt_ampang": ("lrt", "LRT Ampang and Sri Petaling Lines"),
    "rail_lrt_shah_alam": ("lrt", "LRT Shah Alam Line"), "rail_monorail": ("monorail", "KL Monorail"),
    "rail_komuter": ("komuter", "KTM Komuter (Klang Valley)"), "rail_komuter_utara": ("komuter", "KTM Komuter Utara"),
    "bus_rkl": ("bus", "Rapid Bus KL"), "bus_rpn": ("bus", "Rapid Penang bus"),  # Rapid Kuantan: mostly zero days, left out
    "rail_tebrau": ("shuttle", "KTM Shuttle Tebrau (JB–Woodlands)"),
    "rail_ets": ("intercity", "KTM ETS"), "rail_intercity": ("intercity", "KTM Intercity"),
}
KEYS = [("mrt", "MRT"), ("lrt", "LRT"), ("monorail", "Monorail"), ("komuter", "KTM Komuter"), ("bus", "Rapid bus"),
        ("shuttle", "Shuttle Tebrau")]
# Which services each city's residents ride (by where the lines run; LRT Shah Alam is Shah Alam's own)
CITY_SERVICES = {
    "Kuala Lumpur": ["rail_mrt_kajang", "rail_mrt_pjy", "rail_lrt_kj", "rail_lrt_ampang", "rail_monorail", "rail_komuter", "bus_rkl"],
    "Shah Alam": ["rail_lrt_shah_alam"],
    "George Town": ["bus_rpn"],
    "Butterworth": ["rail_komuter_utara"],
    "Johor Bahru": ["rail_tebrau"],
}
# Map transit lines (inputs/mapart/transit_lines.csv ids) → ridership columns
LINE_COLS = {"kj": ["rail_lrt_kj"], "ag": ["rail_lrt_ampang"], "sp": ["rail_lrt_ampang"], "sa": ["rail_lrt_shah_alam"],
             "mr": ["rail_monorail"], "kg": ["rail_mrt_kajang"], "py": ["rail_mrt_pjy"], "ktmw": ["rail_ets", "rail_intercity"]}

SOURCES = [
    {"id": "dgm_ridership", "name": "data.gov.my, Daily public transport ridership (ridership_headline): trips per service, average weekday 1 Nov 2025 to 31 Oct 2026",
     "url": "https://data.gov.my/data-catalogue/ridership_headline", "license": "CC BY 4.0"},
    {"id": "jpj_regs_2026", "name": "data.gov.my / JPJ, vehicle registration transactions 2026 (cars and motorcycles), January to October",
     "url": "https://data.gov.my/data-catalogue/registration_transactions_car", "license": "CC BY 4.0"},
]


def load(input_dir):
    rows = list(csv.DictReader((input_dir / "transport" / "ridership_headline.csv").open(encoding="utf-8")))
    import datetime as dt
    sums, days = {}, {}
    for r in rows:
        d = r["date"]
        if not (WINDOW[0] <= d <= WINDOW[1]) or dt.date.fromisoformat(d).weekday() >= 5:
            continue
        for col in SERVICES:
            v = r.get(col)
            if v not in ("", None) and float(v) > 0:
                sums[col] = sums.get(col, 0) + float(v)
                days[col] = days.get(col, 0) + 1
    weekday = {col: round(sums[col] / days[col]) for col in sums}
    regs = {}
    for r in csv.DictReader((input_dir / "transport" / "vehicle_registrations_2026_jan_oct.csv").open(encoding="utf-8")):
        regs[(r["kind"], r["state"])] = {k: int(r[k]) for k in ("registrations", "electric", "hybrid")}
    return {"weekday": weekday, "regs": regs}


def _row(weekday, cols):
    counts = {}
    for col in cols:
        if col in weekday and SERVICES[col][0] in dict(KEYS):
            k = SERVICES[col][0]
            counts[k] = counts.get(k, 0) + weekday[col]
    t = sum(counts.values())
    if not t:
        return None
    return {"total": t, "counts": counts, "shares": {k: round(v / t, 4) for k, v in counts.items()},
            "services": [{"name": SERVICES[c][1], "trips": weekday[c]} for c in cols if c in weekday]}


def apply(data, cities, nation, citizens, infrastructure):
    wk = data["weekday"]
    citizens.setdefault("groups", {})["commute"] = [{"key": k, "label": l} for k, l in KEYS]
    citizens.setdefault("figures", {})["commute"] = 10
    urban = [c for c in SERVICES if SERVICES[c][0] != "intercity"]
    citizens["national"]["commute"] = _row(wk, urban)
    for c in cities:
        cols = CITY_SERVICES.get(c["name"])
        if not cols or c["id"] not in citizens["cities"]:
            continue
        row = _row(wk, cols)
        if row:
            if c.get("employed"):
                row["per_worker"] = round(row["total"] / c["employed"], 2)
            citizens["cities"][c["id"]]["commute"] = row
    citizens["vintage"] = citizens.get("vintage", "") + "; public transport trips, data.gov.my (average weekday, Nov 2025–Oct 2026)"

    # Ridership on the map's train-line tips
    for ln in infrastructure.get("transit", []):
        cols = LINE_COLS.get(ln["id"])
        if not cols or not all(c in wk for c in cols):
            continue
        t = sum(wk[c] for c in cols)
        both = " (Ampang and Sri Petaling Lines together: Prasarana counts them as one)" if ln["id"] in ("ag", "sp") else ""
        ln["ridership"] = t
        ln["note"] = ((ln.get("note") or "") + (" · " if ln.get("note") else "") +
                      f"about {t:,} trips on an average weekday{both}").strip()

    regs = data["regs"]
    car, moto = regs[("car", "Malaysia")], regs[("motorcycle", "Malaysia")]
    nation["nation"]["transport"] = {
        "weekday_trips": sum(wk[c] for c in urban if c in wk),
        "weekday": {SERVICES[c][1]: wk[c] for c in wk},
        "cars_2026": car["registrations"], "cars_ev_2026": car["electric"], "cars_hybrid_2026": car["hybrid"],
        "motorcycles_2026": moto["registrations"], "motorcycles_ev_2026": moto["electric"],
        "cars_dealer_share": round(regs[("car", "Rakan Niaga")]["registrations"] / car["registrations"], 3),
        "period": "January–October 2026",
    }
