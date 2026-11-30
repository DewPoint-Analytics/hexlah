"""City View data for Malaysia: each city is one or more DOSM districts (its "metro"), with the fields the City View
reads in cities.json, plus citizens.json (ages, ethnicity), districts.json (strategy-game districts from real sites
and GDP specialisation) and counties.json (the member districts table). Called from build.py."""
import csv
import math

import districts as dist

# City -> member districts (state, district). Hex placement can drop a city on a neighbouring district, so this is
# explicit. George Town and Butterworth split Penang between the island and Seberang Perai.
FOOTPRINT = {
    "George Town": [("Pulau Pinang", "Timur Laut"), ("Pulau Pinang", "Barat Daya")],
    "Butterworth": [("Pulau Pinang", "Seberang Perai Utara"), ("Pulau Pinang", "Seberang Perai Tengah"),
                    ("Pulau Pinang", "Seberang Perai Selatan")],
    # Greater Kuala Lumpur core: the capital, plus Gombak, Hulu Langat and Sepang (Cyberjaya, KLIA). Petaling (Shah
    # Alam, PJ, Subang), Klang and Putrajaya are cities of their own on the map.
    "Kuala Lumpur": [("W.P. Kuala Lumpur", "W.P. Kuala Lumpur"), ("Selangor", "Gombak"), ("Selangor", "Ulu Langat"),
                     ("Selangor", "Sepang")],
    "Putrajaya": [("W.P. Putrajaya", "W.P. Putrajaya")],
    "Klang": [("Selangor", "Klang")],
    "Shah Alam": [("Selangor", "Petaling")],
    # Iskandar Malaysia: Johor Bahru, Kulai and Pontian
    "Johor Bahru": [("Johor", "Johor Bahru"), ("Johor", "Kulai"), ("Johor", "Pontian")],
    "Melaka": [("Melaka", "Melaka Tengah"), ("Melaka", "Alor Gajah"), ("Melaka", "Jasin")],
    "Ipoh": [("Perak", "Kinta"), ("Perak", "Kampar")],
    "Kuching": [("Sarawak", "Kuching"), ("Sarawak", "Samarahan"), ("Sarawak", "Bau")],
    "Kota Kinabalu": [("Sabah", "Kota Kinabalu"), ("Sabah", "Putatan"), ("Sabah", "Penampang"), ("Sabah", "Tuaran"),
                      ("Sabah", "Papar")],
    "Kota Bharu": [("Kelantan", "Kota Bharu"), ("Kelantan", "Tumpat"), ("Kelantan", "Pasir Mas")],
    "Sandakan": [("Sabah", "Sandakan")],
    "Seremban": [("Negeri Sembilan", "Seremban"), ("Negeri Sembilan", "Port Dickson")],
    "Kuantan": [("Pahang", "Kuantan")],
    "Sungai Petani": [("Kedah", "Kuala Muda")],
    "Kuala Terengganu": [("Terengganu", "Kuala Terengganu")],
    "Alor Setar": [("Kedah", "Kota Setar")],
    "Tawau": [("Sabah", "Tawau")],
    "Taiping": [("Perak", "Larut Dan Matang")],
    "Miri": [("Sarawak", "Miri")],
    "Sibu": [("Sarawak", "Sibu")],
    "Batu Pahat": [("Johor", "Batu Pahat")],
    "Muar": [("Johor", "Muar")],
    "Kluang": [("Johor", "Kluang")],
    "Bintulu": [("Sarawak", "Bintulu")],
    "Lahad Datu": [("Sabah", "Lahad Datu")],
    "Teluk Intan": [("Perak", "Hilir Perak")],
    "Chukai": [("Terengganu", "Kemaman")],
    "Kangar": [("Perlis", "Perlis")],
    "Raub": [("Pahang", "Raub")],
    "Kuala Lipis": [("Pahang", "Lipis")],
}
SECTORS = ("agriculture", "mining", "manufacturing", "construction", "services")
GDP_KEY = {"agriculture": "gdp_p1", "mining": "gdp_p2", "manufacturing": "gdp_p3", "construction": "gdp_p4",
           "services": "gdp_p5"}
ETH = [("bumi_malay", "Malay"), ("bumi_other", "Other Bumiputera"), ("chinese", "Chinese"), ("indian", "Indian"),
       ("other_citizen", "Other citizens"), ("other_noncitizen", "Non-citizens")]
AGE = [("child", "Under 18"), ("young", "18–34"), ("midlife", "35–64"), ("elder", "65+")]
BANDS = ["0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59",
         "60-64", "65-69", "70-74", "75-79", "80-84", "85+"]

CATALOG = [
    {"id": "commercial_hub", "name": "Commercial hub", "color": "#b08a2a", "icon": "d-commercial_hub",
     "description": "Services (finance, trade, business, government) are a bigger share of GDP than nationally."},
    {"id": "industrial_zone", "name": "Industrial zone", "color": "#9a5a22", "icon": "d-industrial_zone",
     "description": "Manufacturing is a bigger share of GDP than nationally, or a major chip plant stands here."},
    {"id": "campus", "name": "Campus", "color": "#2f5aa8", "icon": "d-campus",
     "description": "One of Malaysia's five Research Universities stands here."},
    {"id": "harbor", "name": "Harbor", "color": "#2a6f8a", "icon": "d-harbor",
     "description": "A Ministry of Transport seaport handles cargo here."},
    {"id": "aerodrome", "name": "Aerodrome", "color": "#3d5f73", "icon": "d-aerodrome",
     "description": "An international airport serves the city."},
    {"id": "theater_square", "name": "Theater square", "color": "#6a3f8e", "icon": "d-theater_square",
     "description": "A UNESCO World Heritage Site or landmark draws visitors here."},
    {"id": "government_plaza", "name": "Government plaza", "color": "#3a5a4a", "icon": "d-government_plaza",
     "description": "The seat of the federal government."},
    {"id": "data_hub", "name": "Data hub", "color": "#2f74b0", "icon": "i-information",
     "description": "Data centre campuses stand in the city's districts."},
    {"id": "farmland", "name": "Farmland", "color": "#4f7a2a", "icon": "l-farmland",
     "description": "Agriculture, forestry and fishing are a bigger share of GDP than nationally."},
]


def _ages(rows):
    """Age band counts -> the four generations (15–19 split 3:2 at 18) and a median age by interpolation."""
    b = {k: rows.get(k, 0.0) for k in BANDS}
    gen = {"child": b["0-4"] + b["5-9"] + b["10-14"] + 0.6 * b["15-19"],
           "young": 0.4 * b["15-19"] + b["20-24"] + b["25-29"] + b["30-34"],
           "midlife": sum(b[k] for k in BANDS[7:13]),
           "elder": sum(b[k] for k in BANDS[13:])}
    tot = sum(b.values())
    med, acc = None, 0.0
    for k in BANDS:
        lo = 85 if k == "85+" else int(k.split("-")[0])
        if acc + b[k] >= tot / 2 and b[k] > 0:
            med = lo + 5 * (tot / 2 - acc) / b[k]
            break
        acc += b[k]
    return gen, med, tot


def _row(counts, keys, total=None):
    t = total if total is not None else sum(counts.get(k, 0) for k in keys)
    return {"total": round(t), "counts": {k: round(counts.get(k, 0)) for k in keys},
            "shares": {k: round(counts.get(k, 0) / t, 4) if t else 0 for k in keys}}


def build(world, cities, nation, resources, wonders, infrastructure, input_dir, edu=None):
    raw = dist.merge_children(dist.load_tables(input_dir / "dosm"))
    counties = world["counties"]
    key_of = {j: (c["state"], c["state"] if c["state"] in dist.TERRITORIES else c["name"]) for j, c in enumerate(counties)}
    j_of = {v: j for j, v in key_of.items()}
    cells_of = {}
    for i, j in enumerate(world["county"]):
        if j >= 0:
            cells_of.setdefault(j, []).append(i)

    # Ages and ethnicity by district (2025), labour force (2024)
    age, eth = {}, {}
    with (input_dir / "dosm" / "population_district.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["date"] != "2025-01-01" or not r["population"]:
                continue
            k = (r["state"], r["district"])
            v = float(r["population"]) * 1000
            if r["ethnicity"] == "overall" and r["age"] != "overall":
                age.setdefault(k, {})[r["age"]] = age.setdefault(k, {}).get(r["age"], 0) + v
            elif r["age"] == "overall" and r["ethnicity"] != "overall":
                eth.setdefault(k, {})[r["ethnicity"]] = eth.setdefault(k, {}).get(r["ethnicity"], 0) + v
    lfs = {}
    with (input_dir / "dosm" / "lfs_district.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["date"] == "2024-01-01" and r["lf"]:
                lfs[(r["state"], r["district"])] = {k: float(r[k]) * 1000 for k in ("lf", "lf_employed", "lf_unemployed")}
    # The population file names territories by the territory; map raw keys to the file's keys.
    def pkey(k):
        return (k[0], k[1]) if k in age else (k[0], k[0]) if (k[0], k[0]) in age else k

    # National sums over every district (for location quotients and the "MY" comparison figures)
    nat_gdp = {s: sum(m.get(GDP_KEY[s]) or 0 for m in raw.values()) for s in SECTORS}
    nat_gdp_total = sum(m.get("gdp_p0") or 0 for m in raw.values())
    nat_age, nat_eth = {}, {}
    for k, v in age.items():
        for b, n in v.items():
            nat_age[b] = nat_age.get(b, 0) + n
    for k, v in eth.items():
        for e, n in v.items():
            nat_eth[e] = nat_eth.get(e, 0) + n
    ngen, nmed, _ = _ages(nat_age)

    by_name = {c["name"]: c for c in cities}
    grid_R = world["grid"]["radius"]
    citizens = {}
    ddata = {}
    lfs_known = 0
    for name, members in FOOTPRINT.items():
        c = by_name.get(name)
        if not c:
            continue
        ms = [raw[k] for k in members if k in raw]
        js = [j_of[k] for k in members if k in j_of]
        foot = sorted(i for j in js for i in cells_of.get(j, []))
        if not foot:
            foot = [c["cell"]]
        pop25 = sum(m.get("pop2025") or 0 for m in ms)
        pop20 = sum(m.get("pop2020") or 0 for m in ms)
        gdp = sum(m.get("gdp_p0") or 0 for m in ms)
        g_ind = {s: round(sum(m.get(GDP_KEY[s]) or 0 for m in ms)) for s in SECTORS}
        c["label_population"] = c["population"]
        c.update({
            "population": round(pop25), "metro": True, "footprint": foot,
            "counties": [counties[j]["id"] for j in js],
            "growth": round(pop25 / pop20 - 1, 4) if pop20 else None, "growth_years": [2020, 2025],
            "pop_series": {"2020": round(pop20), "2025": round(pop25)},
            "gdp": round(gdp) if gdp else None, "gdp_year": 2020, "gdp_pop": round(pop20) if pop20 else None,
            "gdp_by_industry": g_ind if gdp else None,
            "yields": {"gold": round(gdp), "food": g_ind["agriculture"],
                       "production": g_ind["manufacturing"] + g_ind["mining"] + g_ind["construction"]} if gdp else {},
        })
        # income, poverty, inequality: population-weighted over member districts
        def wavg(field):
            num = sum((m.get(field) or 0) * (m.get("pop2025") or 0) for m in ms if m.get(field) is not None)
            den = sum((m.get("pop2025") or 0) for m in ms if m.get(field) is not None)
            return num / den if den else None
        inc, pov, gini = wavg("income_median"), wavg("poverty_absolute"), wavg("gini")
        pr = wavg("p_rate")
        c["participation"] = round(pr / 100, 4) if pr is not None else None
        c["median_income"] = round(inc) if inc else None
        c["poverty"] = round(pov / 100, 4) if pov is not None else None
        c["gini"] = round(gini, 3) if gini is not None else None
        lf = [lfs[k] for k in members if k in lfs]
        if lf:
            lfs_known += 1
            tot = sum(x["lf"] for x in lf)
            c["employed"] = round(sum(x["lf_employed"] for x in lf))
            c["unemployment"] = round(sum(x["lf_unemployed"] for x in lf) / tot, 4) if tot else None
        else:
            u = wavg("u_rate")
            c["unemployment"] = round(u / 100, 4) if u is not None else None
        # citizens: ages and ethnicity
        a, e = {}, {}
        for k in members:
            for b, n in age.get(pkey(k), {}).items():
                a[b] = a.get(b, 0) + n
            for t, n in eth.get(pkey(k), {}).items():
                e[t] = e.get(t, 0) + n
        if a:
            gen, med, tot = _ages(a)
            erow = _row(e, [k for k, _ in ETH])
            citizens[c["id"]] = {"age": {**_row(gen, [k for k, _ in AGE]), "median": round(med, 1) if med else None},
                                 "ethnicity": erow,
                                 "nativity": {"foreign_born": erow["shares"].get("other_noncitizen")}}
            c["noncitizen"] = erow["shares"].get("other_noncitizen")
            c["median_age"] = round(med, 1) if med else None
        # education: sum each education office once, even when it serves several of the city's districts
        if edu:
            ecounty, eunits = edu
            ids, shared, inh = [], False, []
            for k in members:
                cn = counties[j_of[k]]["name"] if k in j_of else k[1]
                rec = ecounty.get((k[0], cn))
                if not rec:
                    continue
                shared |= rec["shared"]
                if rec.get("inherited"):
                    inh.append(cn)
                for u in rec["unit_ids"]:
                    if u not in ids:
                        ids.append(u)
            if ids:
                agg = {}
                for u in ids:
                    for f, v in eunits[u].items():
                        agg[f] = agg.get(f, 0) + v
                stu = agg.get("students_primary", 0) + agg.get("students_secondary", 0)
                tea = agg.get("teachers_primary", 0) + agg.get("teachers_secondary", 0)
                e = {"schools_primary": agg.get("schools_primary"), "schools_secondary": agg.get("schools_secondary"),
                     "tertiary": {lbl: agg[f"tert_{t}"] for t, lbl in (("IPTA", "Public universities"), ("Politeknik", "Polytechnics"),
                                  ("Kolej Komuniti", "Community colleges"), ("Institut Pendidikan Guru", "Teacher training institutes")) if agg.get(f"tert_{t}")},
                     "students": stu or None, "students_post_secondary": agg.get("students_post_secondary"),
                     "teachers": tea or None, "ptr": round(stu / tea, 2) if tea else None,
                     "shared": shared, "inherited": inh}
                for st in ("primary", "secondary_lower", "secondary_upper"):
                    if agg.get(f"cn_{st}"):
                        e[f"completion_{st}"] = round(agg[f"cw_{st}"] / agg[f"cn_{st}"] / 100, 4)
                c["education"] = e
        # districts: sites in the footprint and GDP specialisation
        fs = set(foot)
        lq = {s: (g_ind[s] / gdp) / (nat_gdp[s] / nat_gdp_total) if gdp and nat_gdp[s] else None for s in SECTORS}
        ds = []
        unis = [x for x in wonders["wonders"] if x["rule"] == "ru" and x["cell"] in fs]
        heritage = [x for x in wonders["wonders"] if x["rule"] in ("unesco", "curated", "tourism") and x["cell"] in fs]
        ports = [p for p in infrastructure["ports"] if p["cell"] in fs]
        airports = [a2 for a2 in infrastructure["airports"] if a2["cell"] in fs and a2["hub"] in ("L", "M")]
        chips = [it for it in resources["items"] if it["type"] == "semiconductor" and it["cell"] in fs]
        if name == "Putrajaya":
            ds.append({"id": "government_plaza", "via": "site", "facts": [["Role", "Federal capital", "since 1999"]]})
        if lq["services"] and lq["services"] >= 1.15:
            ds.append({"id": "commercial_hub", "via": "gdp", "lq": round(lq["services"], 2),
                       "facts": [["Services GDP", g_ind["services"], f"{g_ind['services'] / gdp:.0%} of the city"]]})
        if (lq["manufacturing"] and lq["manufacturing"] >= 1.25) or chips:
            f = [["Manufacturing GDP", g_ind["manufacturing"], f"{g_ind['manufacturing'] / gdp:.0%} of the city"]]
            if chips:
                f.append(["Chip plants", len(chips), chips[0]["name"].split(":")[0]])
            ds.append({"id": "industrial_zone", "via": "gdp" if not chips else "site",
                       "lq": round(lq["manufacturing"], 2) if lq["manufacturing"] else None, "facts": f})
        dcs = [it for it in resources["items"] if it["type"] == "data_centre" and it["cell"] in fs]
        if dcs:
            nop = sum(1 for it in dcs if it.get("status") == "Operating")
            mw = sum(it["value"] or 0 for it in dcs)
            f = [["Campuses", len(dcs), f"{nop} operating, {len(dcs) - nop} coming"]]
            if mw:
                f.append(["Reported capacity", f"{mw:,.0f} MW", "mixed: IT load, power and planned totals"])
            ds.append({"id": "data_hub", "via": "site", "facts": f})
        if unis:
            ds.append({"id": "campus", "via": "site", "facts": [["University", u["name"], u.get("note", "")] for u in unis[:2]]})
        if ports:
            p = max(ports, key=lambda p: p["tons"])
            ds.append({"id": "harbor", "via": "site", "facts": [["Port", p["name"], f"#{p['rank']} by cargo"], ["Cargo", p["tons"], "tonnes, 2024"]]})
        if airports:
            a2 = airports[0]
            f = [["Airport", a2["id"], a2["name"]]]
            if a2.get("passengers"):
                f.append(["Passengers", a2["passengers"], "2024"])
            elif a2.get("movements"):
                f.append(["Flights", a2["movements"], "aircraft movements, 2024"])
            ds.append({"id": "aerodrome", "via": "site", "facts": f})
        if heritage:
            h = heritage[0]
            ds.append({"id": "theater_square", "via": "site", "facts": [["Landmark", h["name"], h.get("note", "")]]})
        if lq["agriculture"] and lq["agriculture"] >= 1.5:
            ds.append({"id": "farmland", "via": "gdp", "lq": round(lq["agriculture"], 2),
                       "facts": [["Farm GDP", g_ind["agriculture"], f"{g_ind['agriculture'] / gdp:.0%} of the city"]]})
        badge = None
        if ds:
            top = ds[0]
            cat = next(x for x in CATALOG if x["id"] == top["id"])
            badge = {"district": top["id"], "label": {"commercial_hub": "Commerce city", "industrial_zone": "Industry city",
                     "campus": "Knowledge city", "harbor": "Port city", "aerodrome": "Gateway city",
                     "theater_square": "Heritage city", "government_plaza": "Capital city", "farmland": "Farm town",
                     "data_hub": "Data city"}[top["id"]],
                     "text": cat["description"]}
        ddata[c["id"]] = {"districts": ds, "badge": badge,
                          "lead": f"{len(js)} district{'s' if len(js) != 1 else ''}" + (f" · GDP RM {gdp / 1e9:.1f} billion (2020)" if gdp else "")}
        # resources in this city
        for it in resources["items"]:
            if it["cell"] in fs:
                it["cbsa"] = c["id"]

    # Ranks and peers among the cities with data
    have = [c for c in cities if c.get("metro")]
    for c in cities:
        if not c.get("metro"):
            c["metro"] = False
    def rank(key, val):
        lst = sorted([c for c in have if val(c) is not None], key=lambda c: -val(c))
        for r, c in enumerate(lst, 1):
            c.setdefault("ranks", {})[key] = r
    rank("population", lambda c: c["population"])
    rank("gdp", lambda c: c["gdp"])
    rank("gdp_per_capita", lambda c: c["gdp"] / c["gdp_pop"] if c["gdp"] and c.get("gdp_pop") else None)
    rank("growth", lambda c: c.get("growth"))
    for k in ("food", "production", "gold"):
        rank(k, lambda c, k=k: c["yields"].get(k))
    for c in have:
        others = sorted((o for o in have if o is not c), key=lambda o: abs(math.log(o["population"] / c["population"])))
        c["peers"] = [o["id"] for o in others[:5]]

    # National comparison figures for the dock
    nation["nation"].update({
        "gdp_2020": round(nat_gdp_total), "pop_2020": round(sum(m.get("pop2020") or 0 for m in raw.values())), "gdp_by_industry_2020": {s: round(v) for s, v in nat_gdp.items()},
        "median_income": 7_017, "poverty": 0.051, "gini": 0.390,  # DOSM HIES 2024 (Malaysia)
        "noncitizen": round(nat_eth.get("other_noncitizen", 0) / sum(nat_eth.values()), 4),
        "median_age": round(nmed, 1),
    })
    nat_row = {"age": {**_row(ngen, [k for k, _ in AGE]), "median": round(nmed, 1)},
               "ethnicity": _row(nat_eth, [k for k, _ in ETH]),
               "nativity": {"foreign_born": round(nat_eth.get("other_noncitizen", 0) / sum(nat_eth.values()), 4)}}
    citizens_json = {
        "vintage": "DOSM population by district, 2025", "figures": {"age": 10, "ethnicity": 10},
        "groups": {"age": [{"key": k, "label": l} for k, l in AGE], "ethnicity": [{"key": k, "label": l} for k, l in ETH]},
        "national": nat_row, "cities": citizens,
    }
    districts_json = {
        "vintage": "Hexlah: DOSM GDP by district 2020, Ministry of Transport ports 2024, airports, UNESCO and MOHE",
        "year": 2020, "catalog": CATALOG, "cities": ddata,
        "rule": {"text": "A district stands where a real site stands in the city's districts (a Research University, an "
                         "international airport, a seaport, a UNESCO or landmark site, a major chip plant), or where a sector's "
                         "share of the city's GDP is well above its share nationally: services ×1.15, manufacturing ×1.25, "
                         "agriculture ×1.5 (DOSM GDP by district, 2020)."},
    }
    counties_json = {"vintage": "DOSM 2025 population; HIES 2024 income",
                     "columns": ["geoid", "name", "state", "population", "density", "income"],
                     "rows": [[c["id"], c["name"], c["state"], c["population"],
                               round(c["population"] / c["area_km2"]) if c.get("area_km2") else None,
                               (raw.get(key_of[j]) or {}).get("income_median")] for j, c in enumerate(counties)]}
    return citizens_json, districts_json, counties_json
