"""Education for Hexlah: Ministry of Education school data by District Education Office (PPD), via OpenDOSM
(CC BY 4.0), mapped onto DOSM's administrative districts. Gives three Education lenses and per-district figures that
the City View sums for each city. Called from build.py."""
import csv

DATE = "2025-06-30"          # schools, enrolment, teachers (as at 30 June 2025)
COMPLETION_DATE = "2025-01-01"
TERTIARY_DATE = "2025-01-01"   # public tertiary institutions are counted at 1 January

# Education offices whose names differ from a DOSM district, or that cover several districts.
PPD_TO_DISTRICTS = {
    ("Johor", "Pasir Gudang"): ["Johor Bahru"],
    ("Kedah", "Kuala Muda/Yan"): ["Kuala Muda", "Yan"],
    ("Kedah", "Kulim/Bandar Baharu"): ["Kulim", "Bandar Baharu"],
    ("Kelantan", "Pasir Putih"): ["Pasir Puteh"],
    ("Negeri Sembilan", "Jempol/Jelebu"): ["Jempol", "Jelebu"],
    ("Pahang", "Kuala Lipis"): ["Lipis"],
    ("Perak", "Kinta Selatan"): ["Kinta"],
    ("Perak", "Kinta Utara"): ["Kinta"],
    ("Perak", "Larut Matang & Selama"): ["Larut Dan Matang", "Selama"],
    ("Perak", "Larut/Matang/Selama"): ["Larut Dan Matang", "Selama"],
    ("Perak", "Manjung (Dinding)"): ["Manjung"],
    ("Perlis", "Jpn Perlis"): ["Perlis"],
    ("Sabah", "Pensiangan"): ["Nabawan"],
    ("Sabah", "Telupid/Tongod"): ["Telupid", "Tongod"],
    ("Sarawak", "Baram"): ["Marudi", "Telang Usan", "Beluru"],
    ("Sarawak", "Meradong"): ["Maradong"],
    ("Sarawak", "Padawan"): ["Kuching"],
    ("Sarawak", "Tatau/Sebauh"): ["Tatau", "Sebauh"],
    ("Selangor", "Petaling Perdana"): ["Petaling"],
    ("Selangor", "Petaling Utama"): ["Petaling"],
    ("W.P. Kuala Lumpur", "Bangsar Pudu"): ["Kuala Lumpur"],
    ("W.P. Kuala Lumpur", "Bangsar/Pudu"): ["Kuala Lumpur"],
    ("W.P. Kuala Lumpur", "Keramat"): ["Kuala Lumpur"],
    ("W.P. Kuala Lumpur", "Sentul"): ["Kuala Lumpur"],
    ("W.P. Kuala Lumpur", "W.P. Kuala Lumpur"): ["Kuala Lumpur"],
    ("W.P. Labuan", "W.P. Labuan"): ["Labuan"],
    ("W.P. Putrajaya", "W.P. Putrajaya"): ["Putrajaya"],
    ("W.P. Labuan", "Jpwp Labuan"): ["Labuan"],
    ("W.P. Putrajaya", "Jpwp Putrajaya"): ["Putrajaya"],
}
# Newer districts without their own education office use the office that serves them.
INHERIT = {
    ("Sabah", "Kalabakan"): "Tawau", ("Sarawak", "Bukit Mabong"): "Kapit", ("Sarawak", "Tanjung Manis"): "Mukah",
    ("Sarawak", "Tebedu"): "Serian", ("Sarawak", "Pakan"): "Julau", ("Sarawak", "Matu"): "Daro",
}
TERTIARY = {"IPTA": "Public universities", "Politeknik": "Polytechnics", "Kolej Komuniti": "Community colleges",
            "Institut Pendidikan Guru": "Teacher training institutes"}
GREEN = ["#2a1636", "#4a2a6a", "#3f5fa0", "#3aa0a8", "#9fe0b0"]
SOURCES = [
    {"id": "moe_edu", "name": "Ministry of Education (EMIS) via OpenDOSM: schools, enrolment, teachers and completion rates by district",
     "url": "https://open.dosm.gov.my/data-catalogue/schools_district", "license": "CC BY 4.0"},
]


def _rows(path, **match):
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if all(r[k] == v for k, v in match.items()):
                yield r


def build(world, input_dir, children):
    """children: (state, county name) -> residents aged 5–19 (from DOSM age bands). Returns (lenses, per_county, national)."""
    edu = input_dir / "education"
    counties = world["counties"]
    names = {(c["state"], c["name"]) for c in counties}

    def targets(state, ppd):
        if (state, ppd) in PPD_TO_DISTRICTS:
            return [(state, d) for d in PPD_TO_DISTRICTS[(state, ppd)]]
        return [(state, ppd)] if (state, ppd) in names else []

    # Group education offices by the set of districts they serve (a "unit" is counted together)
    unit = {}
    def add(state, ppd, field, v):
        t = tuple(targets(state, ppd))
        if not t:
            return
        u = unit.setdefault(t, {})
        u[field] = u.get(field, 0) + v

    for r in _rows(edu / "schools_district.csv"):
        if r["district"] == "All Districts" or r["state"] == "Malaysia":
            continue
        if r["date"] != (TERTIARY_DATE if r["stage"] == "tertiary" else DATE):
            continue
        n = int(r["schools"] or 0)
        add(r["state"], r["district"], f"schools_{r['stage']}", n)
        if r["stage"] == "tertiary":
            add(r["state"], r["district"], f"tert_{r['type']}", n)
    for r in _rows(edu / "enrolment_school_district.csv", date=DATE, sex="both"):
        if r["district"] != "All Districts" and r["state"] != "Malaysia":
            add(r["state"], r["district"], f"students_{r['stage']}", int(r["students"] or 0))
    for r in _rows(edu / "teachers_district.csv", date=DATE, sex="both"):
        if r["district"] != "All Districts" and r["state"] != "Malaysia":
            add(r["state"], r["district"], f"teachers_{r['stage']}", int(r["teachers"] or 0))
    # completion: weight each office's rate by its secondary (or primary) enrolment
    enrol = {}
    for r in _rows(edu / "enrolment_school_district.csv", date=DATE, sex="both"):
        enrol[(r["state"], r["district"], r["stage"])] = int(r["students"] or 0)
    for r in _rows(edu / "completion_school_district.csv", date=COMPLETION_DATE):
        if r["district"] == "All Districts" or not r["completion"]:
            continue
        w = enrol.get((r["state"], r["district"], "primary" if r["stage"] == "primary" else "secondary"), 1)
        add(r["state"], r["district"], f"cw_{r['stage']}", float(r["completion"]) * w)
        add(r["state"], r["district"], f"cn_{r['stage']}", w)

    # Per county: the unit(s) it belongs to; counts summed across units, ratios from the sums
    per = {}
    for t, u in unit.items():
        for k in t:
            d = per.setdefault(k, {"units": []})
            d["units"].append(t)
    for k, inh in INHERIT.items():
        src = (k[0], inh)
        if src in per:
            per[k] = {"units": per[src]["units"], "inherited": inh}
    out = {}
    for k, d in per.items():
        agg, members = {}, set()
        for t in d["units"]:
            members |= set(t)
            for f, v in unit[t].items():
                agg[f] = agg.get(f, 0) + v
        kids = sum(children.get(m, 0) for m in members)
        stu = agg.get("students_primary", 0) + agg.get("students_secondary", 0)
        tea = agg.get("teachers_primary", 0) + agg.get("teachers_secondary", 0)
        sch = agg.get("schools_primary", 0) + agg.get("schools_secondary", 0)
        rec = {
            "shared": len(members) > 1, "inherited": d.get("inherited"),
            "unit_ids": ["|".join(f"{a}:{b}" for a, b in t) for t in d["units"]],
            "schools_primary": agg.get("schools_primary"), "schools_secondary": agg.get("schools_secondary"),
            "tertiary": {TERTIARY[t[5:]]: v for t, v in agg.items() if t.startswith("tert_") and v},
            "students_primary": agg.get("students_primary"), "students_secondary": agg.get("students_secondary"),
            "students_post_secondary": agg.get("students_post_secondary"),
            "teachers": tea or None,
            "ptr": round(stu / tea, 2) if tea else None,
            "schools_per_10k_children": round(sch / kids * 1e4, 2) if kids and sch else None,
        }
        for st in ("primary", "secondary_lower", "secondary_upper"):
            if agg.get(f"cn_{st}"):
                rec[f"completion_{st}"] = round(agg[f"cw_{st}"] / agg[f"cn_{st}"] / 100, 4)
        out[k] = rec

    # National figures (Malaysia rows), completion as an enrolment-weighted mean of the states
    nat = {}
    for r in _rows(edu / "schools_district.csv", state="Malaysia"):
        if r["date"] != (TERTIARY_DATE if r["stage"] == "tertiary" else DATE):
            continue
        nat[f"schools_{r['stage']}"] = nat.get(f"schools_{r['stage']}", 0) + int(r["schools"] or 0)
    for r in _rows(edu / "enrolment_school_district.csv", date=DATE, state="Malaysia", sex="both"):
        nat[f"students_{r['stage']}"] = int(r["students"] or 0)
    for r in _rows(edu / "teachers_district.csv", date=DATE, state="Malaysia", sex="both"):
        nat[f"teachers_{r['stage']}"] = int(r["teachers"] or 0)
    nat["ptr"] = round((nat["students_primary"] + nat["students_secondary"]) / (nat["teachers_primary"] + nat["teachers_secondary"]), 2)
    for st in ("primary", "secondary_lower", "secondary_upper"):
        num = den = 0
        for r in _rows(edu / "completion_school_district.csv", date=COMPLETION_DATE, district="All Districts", stage=st):
            if r["completion"]:
                w = enrol.get((r["state"], "All Districts", "primary" if st == "primary" else "secondary"), 0)
                num += float(r["completion"]) * w
                den += w
        if den:
            nat[f"completion_{st}"] = round(num / den / 100, 4)
    kids_all = sum(children.values())
    nat["schools_per_10k_children"] = round((nat["schools_primary"] + nat["schools_secondary"]) / kids_all * 1e4, 2)

    # Lenses
    owner, county = world["owner"], world["county"]
    def lens(key, name, unit_label, fmt, field, ramp, higher, desc, scale=1.0):
        vals = []
        for i in range(len(owner)):
            j = county[i]
            if owner[i] < 0 or j < 0:
                vals.append(None)
                continue
            rec = out.get((counties[j]["state"], counties[j]["name"]))
            v = rec.get(field) if rec else None
            vals.append(round(v * scale, 4) if v is not None else None)
        vv = sorted(v for v in vals if v is not None)
        lo, hi = vv[int(len(vv) * 0.02)], vv[int(len(vv) * 0.98)]
        return {"id": key, "name": name, "group": "education", "unit": unit_label, "format": fmt, "scale": "linear",
                "domain": [round(lo, 2), round(hi, 2)], "ramp": ramp, "higher_is": higher, "source": "moe_edu",
                "description": desc, "values": vals}

    note = (" Figures are by District Education Office: where one office serves several districts, they share its figure, "
            "and newer Sarawak and Sabah districts use the office that serves them.")
    lenses = [
        lens("edu_completion", "School completion", "students who finish upper secondary", "pct", "completion_secondary_upper",
             GREEN, "good", "Share of students who complete upper secondary school (Form 5) in government schools, 2025 release."
             + note),
        lens("edu_ptr", "Pupils per teacher", "pupils per teacher", "float", "ptr", list(reversed(GREEN)), "bad",
             "Pupils in government primary and secondary schools per teacher, June 2025. Lower means smaller classes." + note),
        lens("edu_schools", "Schools per 10k kids", "schools per 10,000 children aged 5–19", "float",
             "schools_per_10k_children", GREEN, "neutral",
             "Government primary and secondary schools per 10,000 residents aged 5–19 (DOSM 2025). Rural districts have "
             "many small schools; cities have fewer, larger ones." + note),
    ]
    units = {"|".join(f"{a}:{b}" for a, b in t): u for t, u in unit.items()}
    return lenses, out, nat, units
