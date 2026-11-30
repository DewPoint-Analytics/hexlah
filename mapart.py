"""Map layers and resources for Hexlah: roads, rail, ports, airports (infrastructure.json), wonders (wonders.json)
and power plants plus the biggest crop districts (resources.json). Called from build.py after the world is built."""
import csv
import json
from math import sqrt

import districts

FUEL = {  # WRI primary_fuel -> (type id, name, icon, colour)
    "Gas": ("gas", "Gas power station", "r-gas_plant", "#d9822b"),
    "Coal": ("coal", "Coal power station", "r-coal_plant", "#5b5b5b"),
    "Hydro": ("hydro", "Hydroelectric dam", "r-hydro", "#3d8fd1"),
    "Solar": ("solar", "Solar farm", "r-solar", "#f2c94c"),
    "Oil": ("oil", "Oil power station", "r-oil", "#7a4a2a"),
    "Biomass": ("biomass", "Biomass power station", "l-forest", "#5d8f3a"),
}
CROP_TYPES = [  # DOSM crop_species -> (name, icon, colour, blurb)
    ("coconut", "Coconut", "y-food", "#c8a165", "the santan in nasi lemak"),
    ("durian", "Durian", "y-food", "#b5a42e", "the king of fruits"),
    ("pineapple", "Pineapple", "y-food", "#e6b422", "mostly from Johor's peat soils"),
    ("banana", "Banana", "y-food", "#e8d44d", "pisang goreng's raw material"),
    ("tea", "Tea", "l-forest", "#4f7f3a", "highland estates"),
    ("sago", "Sago", "l-farmland", "#9c7b53", "Sarawak's starch palm"),
    ("coffee", "Coffee", "y-food", "#6f4e37", "the kopi in kopitiam"),
]
SITES = {  # industry_sites.csv type -> resource type
    "semiconductor": {"name": "Chip plants", "icon": "i-manufacturing", "category": "industry", "color": "#7fb3ff",
                      "unit": "major chip makers",
                      "description": "Where Malaysia's big semiconductor plants cluster: wafer fabs, and assembly and test. A curated list of well-known makers, not a complete census.",
                      "source": "mida_semis"},
    "rare_earths": {"name": "Rare earths", "icon": "r-rare_earths", "category": "mineral", "color": "#c77dff",
                    "unit": "",
                    "description": "Rare-earth processing, the Kenering pilot mine and exploration sites. Raw rare-earth exports are banned, so ore must be processed here. Locations are approximate.",
                    "source": "ree_news"},
}
TOP_CROP = 5
AIRPORT_EXTRA = {  # facts not in OurAirports, with their source
    "KUL": {"passengers": 57_100_000, "source": "Malaysia Airports, 2024 passenger traffic."},
    "PEN": {"movements": 64_507}, "BKI": {"movements": 63_822},
    "SZB": {"movements": 59_929}, "KCH": {"movements": 54_969},
}
CAAM = "Civil Aviation Authority of Malaysia, 2024 aircraft movements."
RULES = [
    {"id": "sarawak_energy", "name": "Sarawak Energy, Bakun and Murum hydroelectric plants", "url": "https://www.sarawakenergy.com/what-we-do/power-generation", "license": "Public information"},
    {"id": "rummah_dc", "name": "rummah.my, Malaysia Data Centre Map 2026: 59 campuses with operator, status, capacity and a source for each", "url": "https://rummah.my/explore/data-centres", "license": "Public web page"},
    {"id": "mida_semis", "name": "MIDA and company announcements, semiconductor plants in Malaysia", "url": "https://www.mida.gov.my/success-stories/infineon/", "license": "Public information"},
    {"id": "ree_news", "name": "Rare earths in Malaysia: Lynas, JMG Kenering pilot, Kedah permits (NST, Malaysiakini)", "url": "https://www.nst.com.my/amp/news/nation/2025/07/1251786/govt-identifies-sites-rare-earth-mining-potential", "license": "Public information"},
    {"id": "unesco", "text": "Malaysia's UNESCO World Heritage Sites, in order of inscription."},
    {"id": "ru", "text": "Universities named Research Universities by the Ministry of Higher Education."},
    {"id": "tourism", "text": "A destination counted by its own tourism authority."},
    {"id": "curated", "text": "An editorial pick: a landmark with no comparable ranking."},
    {"id": "faith", "text": "Landmark mosques: national, state and historic. Every mosque is counted in the Faith lenses."},
]
SOURCES = [
    {"id": "wri_gppd", "name": "WRI Global Power Plant Database v1.3", "url": "https://datasets.wri.org/dataset/globalpowerplantdatabase", "license": "CC BY 4.0"},
    {"id": "ne_roads", "name": "Natural Earth roads and railroads (10m)", "url": "https://www.naturalearthdata.com/downloads/10m-cultural-vectors/", "license": "Public domain"},
    {"id": "ourairports", "name": "OurAirports airport list", "url": "https://ourairports.com/data/", "license": "Public domain"},
    {"id": "caam", "name": "Civil Aviation Authority of Malaysia, aviation statistics 2024", "url": "https://www.caam.gov.my", "license": "Government publication"},
    {"id": "sarawak_energy", "name": "Sarawak Energy, Bakun and Murum hydroelectric plants", "url": "https://www.sarawakenergy.com/what-we-do/power-generation", "license": "Public information"},
    {"id": "rummah_dc", "name": "rummah.my, Malaysia Data Centre Map 2026: 59 campuses with operator, status, capacity and a source for each", "url": "https://rummah.my/explore/data-centres", "license": "Public web page"},
    {"id": "mida_semis", "name": "MIDA and company announcements, semiconductor plants in Malaysia", "url": "https://www.mida.gov.my/success-stories/infineon/", "license": "Public information"},
    {"id": "ree_news", "name": "Rare earths in Malaysia: Lynas, JMG Kenering pilot, Kedah permits (NST, Malaysiakini)", "url": "https://www.nst.com.my/amp/news/nation/2025/07/1251786/govt-identifies-sites-rare-earth-mining-potential", "license": "Public information"},
    {"id": "transit", "name": "Rail transit lines: Prasarana, MRT Corp, Malaysia Rail Link (ECRL) station lists; drawn through main stations", "url": "https://www.mrl.com.my", "license": "Public information"},
    {"id": "masjid", "name": "Data Masjid Malaysia 2026, compiled by bobdomo (not an official register)", "url": "https://github.com/bobdomo/Data-Masjid-Malaysia-2026", "license": "Free to use with credit"},
    {"id": "caam_routes", "name": "CAAM Waypoint, June 2026: Malaysia's top domestic routes by passengers, 2025", "url": "https://www.caam.gov.my/wp-content/uploads/2026/06/26062026-CAAM-ECONOMICS-WAYPOINT-JUNE-2026.pdf", "license": "Government publication"},
    {"id": "dosm_migration", "name": "DOSM, Migration Survey Report, Malaysia, 2024 (flows named in the release)", "url": "https://www.dosm.gov.my/portal-main/release-content/migration-survey-report-malaysia-2024", "license": "Government publication"},
    {"id": "unesco", "name": "UNESCO World Heritage List, Malaysia", "url": "https://whc.unesco.org/en/statesparties/my", "license": "UNESCO terms of use"},
    {"id": "mohe_ru", "name": "Ministry of Higher Education, Research Universities", "url": "https://www.mohe.gov.my", "license": "Government publication"},
]


class Grid:
    """The odd-r pointy hex grid of docs/js/hex.js, in projected km."""

    def __init__(self, world):
        g = world["grid"]
        self.R, self.cols, self.rows = g["radius"], g["cols"], g["rows"]
        self.W, self.H = sqrt(3) * self.R, 1.5 * self.R
        self.owner = world["owner"]

    def centre(self, i):
        r, c = divmod(i, self.cols)
        return self.W * (c + 0.5 * (r & 1)), self.H * r

    def _axial(self, i):
        r, c = divmod(i, self.cols)
        return c - (r - (r & 1)) // 2, r

    def _index(self, q, r):
        c = q + (r - (r & 1)) // 2
        return r * self.cols + c if 0 <= r < self.rows and 0 <= c < self.cols else -1

    @staticmethod
    def _round(q, r):
        x, z = q, r
        y = -x - z
        rx, ry, rz = round(x), round(y), round(z)
        dx, dy, dz = abs(rx - x), abs(ry - y), abs(rz - z)
        if dx > dy and dx > dz:
            rx = -ry - rz
        elif dy <= dz:
            rz = -rx - ry
        return rx, rz

    def cell_at(self, x, y):
        q = (sqrt(3) / 3 * x - y / 3) / self.R
        r = (2 / 3 * y) / self.R
        return self._index(*self._round(q, r))

    def line(self, a, b):
        """Cells from a to b, each adjacent to the next."""
        (q1, r1), (q2, r2) = self._axial(a), self._axial(b)
        n = max(abs(q1 - q2), abs(r1 - r2), abs((q1 + r1) - (q2 + r2)))
        out = []
        for k in range(n + 1):
            t = k / n if n else 0
            q, r = self._round(q1 + (q2 - q1) * t + 1e-6, r1 + (r2 - r1) * t + 1e-6)
            out.append(self._index(q, r))
        return out

    def nearest_owned(self, x, y, state=None):
        best, bd = -1, float("inf")
        for i, o in enumerate(self.owner):
            if o < 0 or (state is not None and o != state):
                continue
            cx, cy = self.centre(i)
            d = (cx - x) ** 2 + (cy - y) ** 2
            if d < bd:
                best, bd = i, d
        return best


def links(grid, lines, project, cls_of):
    """Natural Earth lines -> [[cellA, cellB, cls]] between adjacent Malaysian hexes, strongest class kept."""
    out = {}
    for feature in lines:
        geom = feature["geometry"]
        parts = geom["coordinates"] if geom["type"] == "MultiLineString" else [geom["coordinates"]]
        cls = cls_of(feature["properties"])
        for part in parts:
            cells = [grid.cell_at(*project(lon, lat)) for lon, lat, *_ in part]
            walk = []
            for a, b in zip(cells, cells[1:]):
                if a < 0 or b < 0:
                    continue
                seg = grid.line(a, b)
                walk.extend(seg if not walk or walk[-1] != seg[0] else seg[1:])
            for a, b in zip(walk, walk[1:]):
                if a == b or a < 0 or b < 0 or grid.owner[a] < 0 or grid.owner[b] < 0:
                    continue
                key = (min(a, b), max(a, b))
                out[key] = max(out.get(key, 0), cls)
    return [[a, b, c] for (a, b), c in sorted(out.items())]


def build(world, input_dir, project):
    """Return (infrastructure, wonders, resources)."""
    grid = Grid(world)
    art = input_dir / "mapart"
    names = [s["name"] for s in world["states"]]

    def rows(name):
        with (art / name if (art / name).exists() else input_dir / name).open(newline="", encoding="utf-8") as src:
            return list(csv.DictReader(src))

    def place(lon, lat, state=None):
        x, y = project(float(lon), float(lat))
        cell = grid.cell_at(x, y)
        st = names.index(state) if state else None
        if cell < 0 or grid.owner[cell] < 0 or (st is not None and grid.owner[cell] != st):
            cell = grid.nearest_owned(x, y, st)
        return cell, round(float(x), 1), round(float(y), 1)

    roads = links(grid, json.loads((art / "ne_roads_my.geojson").read_text())["features"], project,
                  lambda p: 1 if p.get("type") == "Major Highway" else 0)
    rail = links(grid, json.loads((art / "ne_rail_my.geojson").read_text())["features"], project, lambda p: 1)

    ports = []
    for p in rows("mot_ports_2024.csv"):
        cell, x, y = place(p["lon"], p["lat"], p["state"])
        item = {"name": p["name"], "state": p["state"], "cell": cell, "x": x, "y": y, "type": "coastal", "year": 2024,
                "tons": int(p["cargo_2024_kt"]) * 1000,
                "growth": round(int(p["cargo_2024_kt"]) / int(p["cargo_2023_kt"]) - 1, 4)}
        if p["teu_2024"]:
            item["teu"] = int(p["teu_2024"])
        if p["note"]:
            item["note"] = p["note"]
        ports.append(item)
    ports.sort(key=lambda p: -p["tons"])
    for k, p in enumerate(ports, 1):
        p["rank"] = k

    airports = []
    for a in rows("ourairports_my.csv"):
        if not a["iata_code"] or a["type"] not in ("large_airport", "medium_airport"):
            continue
        cell, x, y = place(a["longitude_deg"], a["latitude_deg"])
        code = a["iata_code"]
        hub = "L" if code == "KUL" else "M" if a["type"] == "large_airport" else "S"
        item = {"id": code, "name": a["name"], "city": a["municipality"], "state": names[grid.owner[cell]],
                "hub": hub, "cell": cell, "x": x, "y": y, "year": 2024,
                "source": "OurAirports (public domain)."}
        extra = AIRPORT_EXTRA.get(code, {})
        item.update(extra)
        if "movements" in extra:
            item["source"] = CAAM
        airports.append(item)
    order = {"L": 0, "M": 1, "S": 2}
    airports.sort(key=lambda a: (order[a["hub"]], -(a.get("movements") or 0), a["id"]))

    wonders = []
    for k, w in enumerate(rows("wonders.csv"), 1):
        cell, x, y = place(w["lon"], w["lat"], w["state"])
        item = {"id": w["id"], "name": w["name"], "kind": w["kind"], "state": w["state"], "cell": cell, "x": x, "y": y,
                "rank": k, "rule": w["rule"], "curated": w["rule"] in ("curated", "tourism"), "motif": w["motif"],
                "note": w["note"], "metrics": {"year": int(w["year"]) if w["year"] else None}}
        if w["source_url"]:
            item["url"] = w["source_url"]
        if w["rule"] == "tourism":
            t = next(r for r in rows("tourism.csv") if r["name"] == w["name"])
            item["metrics"] = {"visits": int(t["visitors"]), "year": int(t["year"])}
        wonders.append(item)

    # Resources: every power plant WRI lists, then the five biggest districts for each signature crop.
    types, items = [], []
    plants = rows("wri_power_plants_my.csv")
    # WRI's list misses Sarawak's two biggest dams; add them from Sarawak Energy.
    plants += [{**r, "name": r["name"]} for r in rows("power_extra.csv")]
    for fuel, (tid, name, icon, color) in FUEL.items():
        mine = [p for p in plants if p["primary_fuel"] == fuel]
        if not mine:
            continue
        types.append({"id": tid, "name": name, "icon": icon, "category": "energy", "color": color, "unit": "MW",
                      "description": f"{name}s in the WRI Global Power Plant Database, sized by capacity.",
                      "source": "wri_gppd"})
        for p in mine:
            cell, x, y = place(p["longitude"], p["latitude"])
            items.append({"type": tid, "name": p["name"], "cell": cell, "value": round(float(p["capacity_mw"]), 1),
                          "x": x, "y": y})

    for tid, meta in SITES.items():
        mine = [r for r in rows("industry_sites.csv") if r["type"] == tid]
        types.append({"id": tid, **meta})
        for r in mine:
            cell, x, y = place(r["lon"], r["lat"], r["state"])
            items.append({"type": tid, "name": f"{r['name']}: {r['detail']}", "cell": cell,
                          "value": int(r["value"]) if tid == "semiconductor" else None, "x": x, "y": y})

    # Ports and tourism stay in Resources too (they were there first); the Map layer draws ports again as art.
    types.append({"id": "port", "name": "Seaport", "icon": "t-port", "category": "trade", "color": "#4aa3df", "unit": "tonnes",
                  "description": "Seaports by cargo handled in 2024 (Ministry of Transport).", "source": "mot_ports"})
    for p in ports:
        items.append({"type": "port", "name": p["name"], "cell": p["cell"], "value": p["tons"], "x": p["x"], "y": p["y"],
                      **({"teu": p["teu"]} if p.get("teu") else {})})
    tour = rows("tourism.csv")
    if tour:
        types.append({"id": "tourism", "name": "Tourism", "icon": "w-landmark", "category": "trade", "color": "#e58fb6",
                      "unit": "visitors", "description": "Visitor arrivals counted by a destination's own tourism authority.",
                      "source": "lada"})
        for t in tour:
            cell, x, y = place(t["lon"], t["lat"], t["state"])
            items.append({"type": "tourism", "name": t["name"], "cell": cell, "value": int(t["visitors"]), "x": x, "y": y})

    # Data centres: the named campuses with a published IT load (DCI, November 2026), placed at their town.
    dcs = rows("data_centres.csv")
    if dcs:
        types.append({"id": "data_centre", "name": "Data centre", "icon": "i-information", "category": "industry",
                      "color": "#5fc0e8", "unit": "MW",
                      "description": "All 59 data centre campuses in rummah.my's map (operating, under construction or announced), each with its own source there. Capacity figures mix IT load, facility power and planned totals, so they are not directly comparable; 14 campuses publish none. Placed at their town.",
                      "source": "rummah_dc"})
        for d in dcs:
            cell, x, y = place(d["lon"], d["lat"], d["state"])
            mw = float(d["mw"]) if d["mw"] else None
            tag = f"{mw:,.0f} MW {d['mw_type']}" if mw else "capacity not disclosed"
            items.append({"type": "data_centre", "name": f"{d['name']} ({d['operator']}, {d['place']}) · {d['status']} · {tag}",
                          "cell": cell, "value": mw, "x": x, "y": y, "status": d["status"]})

    raw = districts.merge_children(districts.load_tables(input_dir / "dosm"))
    index = {(c["state"], c["name"]): j for j, c in enumerate(world["counties"])}
    county = world["county"]
    for crop, name, icon, color, blurb in CROP_TYPES:
        k = f"crop_{crop}"
        ranked = sorted(((v[k], key) for key, v in raw.items() if v.get(k)), reverse=True)[:TOP_CROP]
        if not ranked:
            continue
        types.append({"id": crop, "name": name, "icon": icon, "category": "agri", "color": color, "unit": "tonnes",
                      "description": f"The districts (up to {TOP_CROP}) that harvested the most {name.lower()} in 2024 ({blurb}).",
                      "source": "dosm_crops"})
        for rank, (tonnes, key) in enumerate(ranked, 1):
            j = index.get(key)
            cells = [i for i, c in enumerate(county) if c == j] if j is not None else []
            if not cells:
                continue
            mx = sum(grid.centre(i)[0] for i in cells) / len(cells)
            my = sum(grid.centre(i)[1] for i in cells) / len(cells)
            cell = min(cells, key=lambda i: (grid.centre(i)[0] - mx) ** 2 + (grid.centre(i)[1] - my) ** 2)
            cx, cy = grid.centre(cell)
            items.append({"type": crop, "name": f"{key[1]}, {key[0]}", "cell": cell, "value": round(tonnes),
                          "x": round(cx, 1), "y": round(cy, 1), "rank": rank})

    # Transit: ECRL, MRT, LRT, monorail and airport rail, drawn through their main stations' hexes.
    lines, order = {}, []
    for r in rows("transit_lines.csv"):
        if r["line"] not in lines:
            lines[r["line"]] = {"id": r["line"], "name": r["name"], "kind": r["kind"], "color": r["color"],
                                "status": r["status"], "note": r["note"], "stations": [], "cells": []}
            order.append(r["line"])
        cell, _, _ = place(r["lon"], r["lat"])
        lines[r["line"]]["stations"].append({"name": r["station"], "cell": cell})
    transit = []
    for lid in order:
        ln = lines[lid]
        st = [s["cell"] for s in ln["stations"]]
        walk = [st[0]]
        for a, b in zip(st, st[1:]):
            for c in grid.line(a, b)[1:]:
                if c != walk[-1]:
                    walk.append(c)
        ln["cells"] = walk
        transit.append(ln)

    # Flows: the busiest domestic air routes (CAAM) and the inter-state moves DOSM names, as Karpathy-style arcs.
    zones, routes = {}, []
    def zone(name, lon, lat):
        if name not in zones:
            cell, _, _ = place(lon, lat)
            zones[name] = {"id": name, "name": name, "short": name.split(" (")[0], "anchor": {"cell": cell}}
        return name
    flows = rows("flows.csv")
    for kind in ("flight", "migration"):
        mine = sorted((f for f in flows if f["kind"] == kind), key=lambda f: -int(f["value"]))
        top = max(int(f["value"]) for f in mine)
        for rank, f in enumerate(mine, 1):
            routes.append({"a": zone(f["from"], f["from_lon"], f["from_lat"]), "b": zone(f["to"], f["to_lon"], f["to_lat"]),
                           "kind": kind, "rank": rank, "value": int(f["value"]), "unit": f["unit"], "year": int(f["year"]),
                           "source": f["source"], "top_mode": "air" if kind == "flight" else "people",
                           "value_musd": round(100 * int(f["value"]) / top, 2)})
    trade = {"year": 2025, "zones": list(zones.values()), "routes": routes}

    infrastructure = {"roads": roads, "rail": rail, "ports": ports, "airports": airports, "transit": transit}
    return infrastructure, {"wonders": wonders, "rules": RULES}, {"label": "Resources", "types": types, "items": items}, trade
