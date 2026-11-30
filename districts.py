"""District (daerah) layer: assigns hexes to districts and builds district-level lenses from DOSM tables."""
import csv
import json
from collections import defaultdict
from pathlib import Path

from shapely import make_valid, transform
from shapely.geometry import shape
from shapely.strtree import STRtree

# geoBoundaries spelling -> DOSM spelling (same district, different name).
GB_ALIASES = {
    ("Johor", "Kulaijaya"): "Kulai",
    ("Johor", "Ledang"): "Tangkak",
    ("Perak", "Larut dan Matang"): "Larut Dan Matang",
    ("Sabah", "Nabawan / Persiangan"): "Nabawan",
}
# Newer DOSM districts that the boundary file does not draw yet: folded into the district they were carved from.
PARENTS = {
    ("Sabah", "Membakut"): "Beaufort",
    ("Sarawak", "Gedong"): "Simunjan",
    ("Sarawak", "Sebuyau"): "Simunjan",
    ("Sarawak", "Lingga"): "Sri Aman",
    ("Sarawak", "Pantu"): "Sri Aman",
    ("Sarawak", "Siburan"): "Serian",
}
# DOSM tables spell some districts differently from the population table, whose spelling is used throughout.
DOSM_ALIASES = {
    "Larut & Matang": "Larut Dan Matang", "Larut dan Matang": "Larut Dan Matang",
    "S.P. Selatan": "Seberang Perai Selatan", "S.P.Tengah": "Seberang Perai Tengah", "S.P. Tengah": "Seberang Perai Tengah",
    "S.P.Utara": "Seberang Perai Utara", "S.P. Utara": "Seberang Perai Utara",
    "Lubok antu": "Lubok Antu", "Tanjong Manis": "Tanjung Manis",
    "Hulu Langat": "Ulu Langat", "Hulu Selangor": "Ulu Selangor", "Hulu": "Hulu Terengganu",
}
# Federal territories are one district each, named after the territory.
TERRITORIES = ("W.P. Kuala Lumpur", "W.P. Labuan", "W.P. Putrajaya")
# Regions that are a single district: their "All Districts" rows are that district.
SINGLE = TERRITORIES + ("Perlis",)
# Membakut was carved from both Beaufort and Papar, so their 2020-2025 growth is only meaningful pooled.
GROWTH_POOLS = [[("Sabah", "Beaufort"), ("Sabah", "Papar")]]

CROPS = ("coconut", "durian", "tea", "pineapple", "banana", "sago", "coffee")

GROUPS = [
    {"id": "people", "name": "People"},
    {"id": "prosperity", "name": "Prosperity"},
    {"id": "work", "name": "Work"},
    {"id": "economy", "name": "Economy"},
    {"id": "living", "name": "Living"},
    {"id": "education", "name": "Education"},
    {"id": "food", "name": "Food"},
    {"id": "faith", "name": "Faith"},
    {"id": "regions", "name": "States"},
]
GOOD = ["#3b1f4f", "#3e5a8a", "#2f9a8f", "#9fd26a", "#f4f1a8"]
BAD = ["#2a2440", "#6b3a6e", "#b84c5a", "#ef8a4c", "#ffe3a3"]
POP = ["#1b0b3a", "#4c1a6e", "#8e2a7a", "#d8486a", "#f6893f", "#fde0a0"]
NEUTRAL = ["#1f2d4f", "#2d5f8a", "#4aa3a8", "#a9d8b8", "#f6f2d4"]


def _rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load_tables(folder):
    """Per-district raw figures, keyed by (state, district) in DOSM spelling."""
    class Table(defaultdict):
        def __missing__(self, key):
            state, name = key
            canon = (state, DOSM_ALIASES.get(name, name))
            if canon != key:
                return self[canon]
            self[key] = value = {}
            return value
    d = Table(dict)
    for r in _rows(folder / "population_district.csv"):
        key, year = (r["state"], r["district"]), r["date"][:4]
        if r["sex"] != "both":
            continue
        v = float(r["population"]) * 1000
        if r["ethnicity"] == "overall":
            if r["age"] == "overall":
                d[key][f"pop{year}"] = v
            elif year == "2025":
                band = "young" if r["age"] in ("0-4", "5-9", "10-14") else \
                       "old" if r["age"] in ("65-69", "70-74", "75-79", "80-84", "85+") else None
                if band:
                    d[key][band] = d[key].get(band, 0) + v
        elif year == "2025" and r["age"] == "overall" and r["ethnicity"] == "other_noncitizen":
            d[key]["noncitizen"] = v
    for r in _rows(folder / "gdp_district_real_supply.csv"):
        if r["series"] == "abs" and r["date"].startswith("2020") and _num(r["value"]) is not None \
                and r["district"] != "Supra":
            d[(r["state"], r["district"])][f"gdp_{r['sector']}"] = _num(r["value"]) * 1e6
    for name, fields in (("hh_income_district.csv", ("income_median",)),
                         ("hh_poverty_district.csv", ("poverty_absolute",)),
                         ("hh_inequality_district.csv", ("gini",)),
                         ("lfs_district.csv", ("u_rate", "p_rate")),
                         ("hh_access_amenities.csv", ("piped_water",))):
        for r in _rows(folder / name):
            if not r["date"].startswith("2024"):
                continue
            district = r["district"]
            if district == "All Districts":
                if r["state"] not in SINGLE:
                    continue
                district = r["state"]
            for f in fields:
                if _num(r[f]) is not None or f not in d[(r["state"], district)]:
                    d[(r["state"], district)][f] = _num(r[f])
    # The district tables stop at 2022 for single-district regions; DOSM's state tables carry their 2024 values.
    for name, fields in (("hh_income_state.csv", ("income_median",)), ("hh_poverty_state.csv", ("poverty_absolute",))):
        path = folder / name
        if not path.exists():
            continue
        for r in _rows(path):
            if r["date"].startswith("2024") and r["state"] in SINGLE:
                for f in fields:
                    if d[(r["state"], r["state"])].get(f) is None:
                        d[(r["state"], r["state"])][f] = _num(r[f])
    # Crop production by district (tonnes), latest year; a district missing from the table has no data.
    crops_path = folder / "crops_district_production.csv"
    if crops_path.exists():
        for r in _rows(crops_path):
            if r["date"].startswith("2024") and r["crop_species"] in CROPS and _num(r["production"]) is not None:
                cell = d[(r["state"], r["district"])]
                k = f"crop_{r['crop_species']}"
                cell[k] = cell.get(k, 0) + _num(r["production"])
    # Putrajaya has no district GDP row; use the state table for the same year.
    for r in _rows(folder.parent / "gdp.csv"):
        key = (r["state"], r["state"])
        if r["series"] == "abs" and r["date"].startswith("2020") and r["state"] in SINGLE \
                and f"gdp_{r['sector']}" not in d[key] and _num(r["value"]) is not None:
            d[key][f"gdp_{r['sector']}"] = _num(r["value"]) * 1e6
    return dict(d)


def merge_children(d):
    """Fold districts the map cannot draw into their parent: counts add up, rates are population-weighted."""
    counts = {k for k in ("pop2020", "pop2025", "young", "old", "noncitizen")} | {f"gdp_p{i}" for i in range(7)} \
        | {f"crop_{c}" for c in CROPS}
    for (state, child), parent in PARENTS.items():
        c, p = d.pop((state, child), None), d[(state, parent)]
        if not c:
            continue
        wc, wp = c.get("pop2025", 0), p.get("pop2025", 0)
        for k, v in c.items():
            if v is None:
                continue
            if k in counts:
                p[k] = p.get(k, 0) + v
            elif p.get(k) is not None and wc + wp > 0:
                p[k] = (p[k] * wp + v * wc) / (wp + wc)
        p.setdefault("merged", []).append(child)
    return d


def district_metrics(raw):
    """Derived per-district values used by the lenses."""
    out = {}
    for key, r in raw.items():
        pop, gdp = r.get("pop2025"), r.get("gdp_p0")
        m = dict(r)
        if pop:
            m["young_share"] = r.get("young", 0) / pop if "young" in r else None
            m["old_share"] = r.get("old", 0) / pop if "old" in r else None
            m["noncitizen_share"] = r.get("noncitizen", 0) / pop if "noncitizen" in r else None
        if pop and r.get("pop2020"):
            m["growth"] = pop / r["pop2020"] - 1
        if gdp and r.get("pop2020"):
            m["gdp_pc"] = gdp / r["pop2020"]
            for code, name in (("p1", "agri"), ("p2", "mining"), ("p3", "manuf"), ("p5", "services")):
                if r.get(f"gdp_{code}") is not None:
                    m[f"share_{name}"] = r[f"gdp_{code}"] / gdp
        out[key] = m
    for pool in GROWTH_POOLS:
        a = sum(out[k].get("pop2025") or 0 for k in pool)
        b = sum(out[k].get("pop2020") or 0 for k in pool)
        for k in pool:
            out[k]["growth"] = a / b - 1 if b else None
            out[k]["growth_note"] = "pooled with " + ", ".join(n for _, n in pool if (_, n) != k)
    return out


def build(world, states, boundaries, input_dir, project):
    """Assign each Malaysian hex to a district and return (counties, lenses, summary)."""
    raw = merge_children(load_tables(input_dir / "dosm"))
    metrics = district_metrics(raw)
    feats = json.loads((input_dir / "districts.geojson").read_text())["features"]

    names = [s["name"] for s in states]
    state_geo = [boundaries[n] for n in names]
    polys, keys = [], []
    for f in feats:
        g = make_valid(transform(shape(f["geometry"]), project, interleaved=False))
        si = max(range(len(names)), key=lambda i: state_geo[i].intersection(g).area)
        state = names[si]
        if state in TERRITORIES:
            continue  # territories are handled as one district each
        name = GB_ALIASES.get((state, f["properties"]["shapeName"]), f["properties"]["shapeName"])
        if (state, name) not in metrics:
            raise SystemExit(f"District without DOSM data: {state} / {name}")
        clipped = g.intersection(state_geo[si])  # keeps Putrajaya out of Sepang, etc.
        polys.append(clipped)
        keys.append((state, name))
    for t in TERRITORIES:
        polys.append(state_geo[names.index(t)])
        keys.append((t, t))
    missing = sorted(set(metrics) - set(keys))
    if missing:
        raise SystemExit(f"DOSM districts with no boundary: {missing}")

    areas = [p.area for p in polys]
    state_of = [names.index(k[0]) for k in keys]
    tree = STRtree(polys)
    cols, radius = world["grid"]["cols"], world["grid"]["radius"]
    from math import cos, radians, sin, sqrt
    step_x, step_y = sqrt(3) * radius, 1.5 * radius
    corners = [(radius * cos(radians(60 * k - 30)), radius * sin(radians(60 * k - 30))) for k in range(6)]
    from shapely.geometry import Polygon

    county = [-1] * len(world["owner"])
    weights = [None] * len(world["owner"])  # list of (district index, residents attributed to this hex)
    for i, o in enumerate(world["owner"]):
        if o < 0:
            continue
        row, col = divmod(i, cols)
        x, y = step_x * (col + 0.5 * (row % 2)), step_y * row
        hexagon = Polygon([(x + dx, y + dy) for dx, dy in corners])
        parts = []
        for j in tree.query(hexagon):
            j = int(j)
            a = hexagon.intersection(polys[j]).area
            if a > 1e-6:
                parts.append((j, a))
        same = [(j, a) for j, a in parts if state_of[j] == o] or parts
        if not same:
            continue
        county[i] = max(same, key=lambda t: t[1])[0]
        weights[i] = [(j, a / areas[j] * (metrics[keys[j]].get("pop2025") or 0), a) for j, a in same]
    # A district too small to own any hex still deserves to be found by hovering: give it the hex holding its centre.
    owned = set(county)
    for j, p in enumerate(polys):
        if j in owned:
            continue
        c = p.representative_point()
        row = round(c.y / step_y)
        col = round(c.x / step_x - 0.5 * (row % 2))
        i = row * cols + col
        if 0 <= i < len(county) and world["owner"][i] == state_of[j]:
            county[i] = j

    def weighted(field):
        vals = []
        for i, w in enumerate(weights):
            if not w:
                vals.append(None)
                continue
            num = den = 0.0
            for j, people, _ in w:
                v = metrics[keys[j]].get(field)
                if v is not None and people > 0:
                    num += v * people
                    den += people
            vals.append(num / den if den else None)
        return vals

    def density():
        vals = []
        for w in weights:
            if not w:
                vals.append(None)
                continue
            land = sum(a for _, _, a in w)
            vals.append(sum(p for _, p, _ in w) / land if land else None)
        return vals

    def per_km2(field):
        """A district total spread evenly over the district's land, summed over the districts in each hex."""
        vals = []
        for i, w in enumerate(weights):
            if not w:
                vals.append(None)
                continue
            land = sum(a for _, _, a in w)
            parts = [(metrics[keys[j]].get(field), a / areas[j]) for j, _, a in w]
            if all(v is None for v, _ in parts):
                vals.append(None)
                continue
            vals.append(sum((v or 0) * share for v, share in parts) / land if land else None)
        return vals

    def lens(id_, name, group, unit, fmt, values, ramp, higher, source, desc, scale="linear", clip=(2, 98)):
        finite = sorted(v for v in values if v is not None)
        lo = finite[int(len(finite) * clip[0] / 100)]
        hi = finite[min(len(finite) - 1, int(len(finite) * clip[1] / 100))]
        if scale == "log":
            if id_ == "density":
                lo = max(lo, 1)
            elif lo <= 0:  # crops: most districts grow none, so start the scale at the smaller real harvests
                pos = sorted(v for v in finite if v > 0)
                lo = pos[int(len(pos) * 0.05)]
        return {"id": id_, "name": name, "group": group, "unit": unit, "format": fmt, "scale": scale,
                "domain": [round(lo) if abs(lo) >= 10 else float(f"{lo:.3g}"), round(hi) if abs(hi) >= 10 else float(f"{hi:.3g}")], "ramp": ramp, "higher_is": higher, "source": source,
                "description": desc, "values": [None if v is None else round(v, 4) for v in values]}

    pct = lambda f: [None if v is None else v / 100 for v in weighted(f)]
    lenses = [
        lens("density", "Population", "people", "people per km²", "int", density(), POP, "neutral",
             "dosm_pop_district", "Residents per km² of land in 2025. Each district's people are spread evenly over its land, so a hex shows how crowded its share of each district is.", "log"),
        lens("pop_growth", "Pop. growth", "people", "", "pct", weighted("growth"), GOOD, "neutral",
             "dosm_pop_district", "Change in residents from 2020 to 2025."),
        lens("young", "Under 15", "people", "", "pct", weighted("young_share"), NEUTRAL, "neutral",
             "dosm_pop_district", "Share of residents aged 0–14 in 2025."),
        lens("elders", "Aged 65+", "people", "", "pct", weighted("old_share"), NEUTRAL, "neutral",
             "dosm_pop_district", "Share of residents aged 65 or older in 2025."),
        lens("noncitizens", "Non-citizens", "people", "", "pct", weighted("noncitizen_share"), NEUTRAL, "neutral",
             "dosm_pop_district", "Share of residents who are not Malaysian citizens, 2025."),
        lens("income", "Household income", "prosperity", "RM / month", "rm", weighted("income_median"), GOOD, "good",
             "dosm_hies_district", "Median gross monthly household income, Household Income Survey 2024."),
        lens("poverty", "Poverty", "prosperity", "", "pct", pct("poverty_absolute"), BAD, "bad",
             "dosm_hies_district", "Share of households below the poverty line income, 2024."),
        lens("gini", "Inequality", "prosperity", "", "ratio", weighted("gini"), BAD, "bad",
             "dosm_hies_district", "Gini coefficient of household income, 2024: 0 is perfectly equal, 1 is one household earning everything."),
        lens("unemployment", "Unemployment", "work", "", "pct", pct("u_rate"), BAD, "bad",
             "dosm_lfs_district", "Unemployed as a share of the labour force, 2024."),
        lens("participation", "Labour force", "work", "", "pct", pct("p_rate"), GOOD, "good",
             "dosm_lfs_district", "Share of working-age residents (15–64) who are working or looking for work, 2024."),
        lens("gold_pc", "Gold per person", "economy", "RM", "rm", weighted("gdp_pc"), GOOD, "good",
             "dosm_gdp_district", "District real GDP per resident, 2020, at constant 2015 prices. Gold is GDP.", "log"),
        lens("manufacturing", "Manufacturing", "economy", "", "pct", weighted("share_manuf"), NEUTRAL, "neutral",
             "dosm_gdp_district", "Manufacturing's share of district GDP, 2020."),
        lens("agriculture", "Agriculture", "economy", "", "pct", weighted("share_agri"), NEUTRAL, "neutral",
             "dosm_gdp_district", "Agriculture, forestry and fishing's share of district GDP, 2020."),
        lens("mining", "Mining", "economy", "", "pct", weighted("share_mining"), NEUTRAL, "neutral",
             "dosm_gdp_district", "Mining and quarrying (including oil and gas) as a share of district GDP, 2020.", clip=(0, 99)),
        lens("services", "Services", "economy", "", "pct", weighted("share_services"), NEUTRAL, "neutral",
             "dosm_gdp_district", "Services' share of district GDP, 2020."),
        lens("coconut", "Coconut", "food", "tonnes per km²", "float", per_km2("crop_coconut"), GOOD, "neutral",
             "dosm_crops", "Coconuts harvested in 2024, in tonnes per km² of each district: the santan in nasi lemak.", "log", clip=(5, 99)),
        lens("durian", "Durian", "food", "tonnes per km²", "float", per_km2("crop_durian"), GOOD, "neutral",
             "dosm_crops", "Durian harvested in 2024, in tonnes per km² of each district.", "log", clip=(5, 99)),
        lens("tea", "Tea", "food", "tonnes per km²", "float", per_km2("crop_tea"), GOOD, "neutral",
             "dosm_crops", "Tea harvested in 2024, in tonnes per km² of each district.", "log", clip=(0, 100)),
        lens("pineapple", "Pineapple", "food", "tonnes per km²", "float", per_km2("crop_pineapple"), GOOD, "neutral",
             "dosm_crops", "Pineapple harvested in 2024, in tonnes per km² of each district.", "log", clip=(5, 99)),
        lens("coffee", "Coffee", "food", "tonnes per km²", "float", per_km2("crop_coffee"), GOOD, "neutral",
             "dosm_crops", "Coffee beans harvested in 2024, in tonnes per km² of each district: the kopi in kopitiam.", "log", clip=(5, 99)),
        lens("piped_water", "Piped water", "living", "", "pct", pct("piped_water"), GOOD, "good",
             "dosm_amenities", "Share of households with piped water, 2024.", clip=(1, 100)),
    ]
    counties = [{"id": f"{state_of[j]:02d}{j:03d}", "name": keys[j][1] if keys[j][1] not in TERRITORIES else
                 keys[j][1].replace("W.P. ", ""), "state": keys[j][0],
                 "population": round(metrics[keys[j]].get("pop2025") or 0), "area_km2": round(areas[j], 1),
                 **({"merged": metrics[keys[j]]["merged"]} if metrics[keys[j]].get("merged") else {})}
                for j in range(len(keys))]
    world["county"] = county
    world["counties"] = counties
    return lenses, len(keys)


SOURCES = [
    {"id": "dosm_pop_district", "name": "DOSM population by district", "url": "https://open.dosm.gov.my/data-catalogue/population_district", "license": "CC BY 4.0"},
    {"id": "dosm_hies_district", "name": "DOSM household income, poverty and inequality by district (HIES 2024)", "url": "https://open.dosm.gov.my/data-catalogue/hh_income_district", "license": "CC BY 4.0"},
    {"id": "dosm_lfs_district", "name": "DOSM labour force by district", "url": "https://open.dosm.gov.my/data-catalogue/lfs_district", "license": "CC BY 4.0"},
    {"id": "dosm_gdp_district", "name": "DOSM real GDP by district", "url": "https://open.dosm.gov.my/data-catalogue/gdp_district_real_supply", "license": "CC BY 4.0"},
    {"id": "dosm_amenities", "name": "DOSM household access to basic amenities by district", "url": "https://open.dosm.gov.my/data-catalogue/hh_access_amenities", "license": "CC BY 4.0"},
    {"id": "dosm_income_state", "name": "DOSM household income and poverty by state (2024 values for Perlis and the federal territories)", "url": "https://open.dosm.gov.my/data-catalogue/hh_income_state", "license": "CC BY 4.0"},
    {"id": "dosm_crops", "name": "DOSM crop production by district, 2024", "url": "https://open.dosm.gov.my/data-catalogue/crops_district_production", "license": "CC BY 4.0"},
    {"id": "gb_adm2", "name": "geoBoundaries Malaysia ADM2 districts", "url": "https://www.geoboundaries.org/api/current/gbOpen/MYS/ADM2/", "license": "See source"},
]
