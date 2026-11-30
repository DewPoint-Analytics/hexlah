"""Workforce and qualifications: jobs by industry, degree holders, universities, doctors and dentists.

Inputs (inputs/):
  workforce/employed_industry_state_2025.csv      DOSM LFS time series, Table 12 (employed persons by industry, '000)
  workforce/labour_force_certificate_state_2025.csv DOSM LFS time series, Table 7 (labour force by highest certificate)
  higher_ed/public_universities_2025.csv           MOHE Statistik Pendidikan Tinggi 2025, Table 2.2 (enrolment by level)
  health/doctors_dentists_state.csv                MOH Petunjuk Kesihatan 2021 Table 4.19 (doctors, end 2020);
                                                   Malaysian Dental Council statistics 2024 (active dental practitioners)

DOSM publishes jobs by industry and qualifications only by state, so a city's figures are its member districts'
states, weighted by how many of the city's residents live in each state.
"""
import csv

# MSIC 2008 sections → the City View's industry keys (same keys and icons as USACiv where they match)
SECTIONS = {
    "agriculture": ["A"], "mining": ["B"], "manufacturing": ["C"], "utilities": ["D", "E"], "construction": ["F"],
    "trade": ["G"], "transportation": ["H"], "accommodation": ["I"], "information": ["J"], "finance": ["K"],
    "real_estate": ["L"], "professional": ["M"], "admin": ["N"], "public_admin": ["O"], "education": ["P"],
    "health": ["Q"], "arts": ["R"], "other": ["S", "T"],
}
LABELS = {
    "agriculture": "Agriculture, forestry & fishing", "mining": "Mining & quarrying (incl. oil and gas)",
    "manufacturing": "Manufacturing", "utilities": "Electricity, gas, water & waste", "construction": "Construction",
    "trade": "Wholesale & retail trade", "transportation": "Transport & storage",
    "accommodation": "Accommodation & food", "information": "Information & communication",
    "finance": "Finance & insurance/takaful", "real_estate": "Real estate",
    "professional": "Professional, scientific & technical", "admin": "Administrative & support services",
    "public_admin": "Public administration & defence", "education": "Education", "health": "Health & social work",
    "arts": "Arts, entertainment & recreation", "other": "Other services & households as employers",
}
CERTS = ["degree", "diploma", "stpm", "certificate", "spm", "pt3", "upsr", "no_certificate", "not_applicable"]

# National context with no state breakdown (MOHE 2025; BEM, 31 July 2025)
NATIONAL = {
    "pu_enrolment_engineering": 122160, "pu_enrolment_health": 42575, "pu_enrolment_total": 634706,
    "pu_output_engineering": 29036, "pu_output_health": 8310, "pu_output_total": 160300,
    "graduate_engineers": 219268, "engineering_technologists": 18223,
}

SOURCES = [
    {"id": "dosm_lfs_ts", "name": "DOSM Labour Force Survey time series 1982-2025: Table 7 (labour force by highest certificate obtained) and Table 12 (employed persons by industry), by state, 2025",
     "url": "https://www.dosm.gov.my/portal-main/release-content/labour-force-survey-time-series-statistics-by-state-1982-2025", "license": "Government publication"},
    {"id": "dosm_lfs_occ", "name": "DOSM Labour Force Survey time series 1982-2025, Table 11: employed persons by occupation (MASCO 2020), by state, 2025",
     "url": "https://www.dosm.gov.my/portal-main/release-content/labour-force-survey-time-series-statistics-by-state-1982-2025", "license": "Government publication"},
    {"id": "dosm_amenities_2022", "name": "DOSM Basic Amenities Survey Report 2022, Table 1.9: households by selected equipment owned (car, motorcycle/scooter, bicycle), by state",
     "url": "https://www.dosm.gov.my/uploads/release-content/file_20231108160706.pdf", "license": "Government publication"},
    {"id": "abm_branches", "name": "Association of Banks in Malaysia: commercial banks and branches distribution by state, 31 December 2025 (excludes standalone Islamic bank branches)",
     "url": "https://www.abm.org.my/wp-content/uploads/2026/02/Branch-Network-31-December-2025.pdf", "license": "Public document"},
    {"id": "abm_fin_employees", "name": "Association of Banks in Malaysia (data from Bank Negara Malaysia): number of employees in the financial services sector, 30 June 2026",
     "url": "https://abm.org.my/", "license": "Public web page"},
    {"id": "mdec_2025", "name": "MDEC: Malaysia Digital approved investments 2025 (RM87.4 billion, over 31,000 jobs; AI 12,600, GBS 9,000) and 3Q 2025 (KL and Selangor nearly 90% of digital jobs)",
     "url": "https://www.bernama.com/en/news.php?id=2535552", "license": "News report"},
    {"id": "mida_2025", "name": "MIDA: approved investments 2025 fact sheet (RM426.7 billion, 244,902 jobs; ICT RM152.9 billion)",
     "url": "https://www.mida.gov.my/wp-content/uploads/2026/03/Appendix-I_Media-Fact_Sheet-2025_Final.pdf", "license": "Government publication"},
    {"id": "mohe_spt2025", "name": "Ministry of Higher Education, Statistik Pendidikan Tinggi 2025, Chapter 2 (public universities): intake, enrolment and output by level (2.2), STEM (2.3), state of birth (2.4), citizenship (2.5), field of study (2.6), academic staff by qualification (2.10)",
     "url": "https://mohe.gov.my/en/download/statistics/2025-1-1/1850-bab-2-ua-2025-pdf/file", "license": "Government publication"},
    {"id": "moh_pk2021", "name": "Ministry of Health, Petunjuk Kesihatan 2021, Table 4.19: registered doctors by state, 31 December 2020",
     "url": "https://moh.gov.my/moh/resources/Penerbitan/Penerbitan%20Utama/HEALTH%20INDICATOR/Petunjuk%20Kesihatan%202021/files/basic-html/page157.html", "license": "Government publication"},
    {"id": "mdc_2024", "name": "Malaysian Dental Council, Statistics 2024: dental surgeons with annual practising certificates by state and sector; new registrants by local institution; accredited undergraduate dental programmes (December 2025)",
     "url": "https://hq.moh.gov.my/ohp/", "license": "Government publication"},
    {"id": "mmc_schedule", "name": "Malaysian Medical Council, List of Recognised Medical Qualifications (Second Schedule): local public universities",
     "url": "https://mmc.gov.my/list-of-recognised-medical-qualifications/", "license": "Public web page"},
    {"id": "bem_2025", "name": "Board of Engineers Malaysia registration statistics as of 31 July 2025 (as reported by UMPSA News, 4 August 2025)",
     "url": "https://news.umpsa.edu.my/experts/why-malaysias-ir-stagnating", "license": "Public web page"},
]


def _rows(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load(input_dir):
    num = lambda v: float(v) * 1000 if v not in ("", None) else 0.0
    jobs = {}
    for r in _rows(input_dir / "workforce" / "employed_industry_state_2025.csv"):
        jobs[r["state"]] = {k: sum(num(r[s]) for s in secs) for k, secs in SECTIONS.items()}
        jobs[r["state"]]["_total"] = num(r["total"])
    cert = {}
    for r in _rows(input_dir / "workforce" / "labour_force_certificate_state_2025.csv"):
        t = num(r["total"])
        cert[r["state"]] = {k: num(r[k]) / t for k in CERTS} | {"_lf": t}
    unis = _rows(input_dir / "higher_ed" / "public_universities_2025.csv")
    for u in unis:
        for k in INT_COLS:
            u[k] = int(u[k]) if u[k] != "" else None
        u["lon"], u["lat"] = float(u["lon"]), float(u["lat"])
    health = {r["state"]: r for r in _rows(input_dir / "health" / "doctors_dentists_state.csv")}
    born = {r["state"]: {k: int(r[k]) for k in ("intake", "enrolment", "output")}
            for r in _rows(input_dir / "higher_ed" / "students_by_state_of_birth_2025.csv")}
    med = _rows(input_dir / "higher_ed" / "medical_dental_schools.csv")
    for m in med:
        m["lon"], m["lat"] = float(m["lon"]), float(m["lat"])
        m["medicine"], m["dentistry"] = m["medicine"] == "1", m["dentistry"] == "1"
    occ = {}
    for r in _rows(input_dir / "workforce" / "employed_occupation_state_2025.csv"):
        t = num(r["total"])
        occ[r["state"]] = {k: sum(num(r[g]) for g in gs) / t for k, _, gs in OCCUPATIONS}
    veh = {r["state"]: {k: float(r[k]) / 100 for k in ("car", "motorcycle", "bicycle")}
           for r in _rows(input_dir / "transport" / "household_vehicles_state_2022.csv")}
    banks = _rows(input_dir / "finance" / "bank_branches_state_2025.csv")
    branches = {}
    for b in banks:
        for st, v in b.items():
            if st not in ("bank", "total") and int(v):
                branches.setdefault(st, []).append((b["bank"], int(v)))
    return {"jobs": jobs, "cert": cert, "unis": unis, "health": health, "born": born, "med": med, "occ": occ, "veh": veh,
            "branches": branches, "n_banks": len(banks)}


# National context for the Workforce "Banking, IT and consulting" section (each figure's source is in SOURCES)
SECTOR_CONTEXT = {
    "fin_employees": 166396, "fin_employees_date": "30 June 2026",            # BNM via ABM
    "bank_branches": 1767, "bank_branches_date": "31 December 2025",          # ABM, commercial banks
    "digital_jobs_2025": 31000, "digital_invest_2025_bn": 87.4,               # MDEC, approved MD investments 2025
    "gbs_jobs_2025": 9000, "ai_jobs_2025": 12600,
    "kv_digital_share": 0.9,                                                   # MDEC 3Q 2025: KL + Selangor
    "mida_jobs_2025": 244902, "mida_invest_2025_bn": 426.7, "ict_invest_2025_bn": 152.9,
}


# MASCO 2020 major groups → the Citizens "Workforce" figures (USACiv's figure art where it fits)
OCCUPATIONS = [
    ("executive", "Managers", ("1",)), ("engineer", "Professionals", ("2",)),
    ("scholar", "Technicians and associate professionals", ("3",)), ("clerk", "Clerical support workers", ("4",)),
    ("service", "Service and sales workers", ("5",)), ("farmer", "Skilled farm, forestry and fishery workers", ("6",)),
    ("builder", "Craft and related trades workers", ("7",)), ("maker", "Plant and machine operators and assemblers", ("8",)),
    ("labourer", "Elementary occupations (cleaners, labourers, helpers)", ("9",)),
]


INT_COLS = ("phd", "masters", "bachelor", "phd_intake", "phd_output", "masters_intake", "masters_output",
            "bachelor_intake", "bachelor_output", "international", "staff", "staff_phd", "staff_masters",
            "medicine", "dentistry", "new_dentists_2024")


def _place(lon, lat, state, grid, project, owner, world):
    x, y = project(lon, lat)
    i = grid.cell_at(x, y)
    if i < 0 or owner[i] < 0:
        i = grid.nearest_owned(x, y)
    # 10 km hexes straddle borders: keep a campus in its own state (Nilai's hex would otherwise be Sepang's)
    cty = world["county"]
    if cty[i] < 0 or world["counties"][cty[i]]["state"] != state:
        i = min((j for j in range(len(cty)) if cty[j] >= 0 and world["counties"][cty[j]]["state"] == state),
                key=lambda j: (grid.centre(j)[0] - x) ** 2 + (grid.centre(j)[1] - y) ** 2, default=i)
    return i, x, y


def add_universities(data, resources, grid, project, owner, world):
    """Public universities as resource sites (sized by postgraduate enrolment), plus their medical and dental schools."""
    resources["types"].append({
        "id": "medical_school", "name": "Medical / dental school", "icon": "i-health", "category": "knowledge", "color": "#b8452b",
        "unit": "",
        "description": "Public universities' faculties of medicine and dentistry, at their teaching-hospital campus. Eleven public universities train doctors (Malaysian Medical Council, Second Schedule) and six train dentists (Malaysian Dental Council).",
        "source": "mdc_2024"})
    byid = {u["id"]: u for u in data["unis"]}
    for m in data["med"]:
        u = byid[m["uni"]]
        i, x, y = _place(m["lon"], m["lat"], m["state"], grid, project, owner, world)
        what = " and ".join(w for w, f in (("medicine", m["medicine"]), ("dentistry", m["dentistry"])) if f)
        nd = f" · {u['new_dentists_2024']} new dentists registered in 2024" if m["dentistry"] and u.get("new_dentists_2024") else ""
        resources["items"].append({"type": "medical_school", "name": f"{u['short']} {m['school']} ({m['campus']}) · {what}{nd}",
                                   "cell": i, "value": None, "x": round(x, 1), "y": round(y, 1)})
        m["cell"] = i
    resources["types"].append({
        "id": "university", "name": "Public university", "icon": "l-degrees", "category": "knowledge", "color": "#2a7fc1",
        "unit": "postgrads",
        "description": "Malaysia's 20 public universities at their main campus, sized by PhD and master's students enrolled in 2025 (MOHE). UiTM and others have many branch campuses; all their students are counted at the main one.",
        "source": "mohe_spt2025"})
    for u in data["unis"]:
        i, x, y = _place(u["lon"], u["lat"], u["state"], grid, project, owner, world)
        u["cell"] = i
        fac = ", ".join(w for w, f in (("medicine", u["medicine"]), ("dentistry", u["dentistry"])) if f)
        resources["items"].append({
            "type": "university", "name": f"{u['name']} ({u['short']}) · {u['phd']:,} PhD · {u['masters']:,} master's · {u['bachelor']:,} bachelor's students"
                                          f" · {u['staff']:,} academic staff ({u['staff_phd'] / u['staff']:.0%} with a PhD)" + (f" · teaches {fac}" if fac else ""),
            "cell": i, "value": u["phd"] + u["masters"], "x": round(x, 1), "y": round(y, 1)})


def _state_weights(city, world, abbr):
    """{state: share of the city's residents} from its member districts (or its own state)."""
    byid = {c["id"]: c for c in world["counties"]}
    w = {}
    for cid in city.get("counties") or []:
        c = byid.get(cid)
        if c and c.get("population"):
            w[c["state"]] = w.get(c["state"], 0) + c["population"]
    if not w:
        for s in city.get("states") or []:
            w[abbr.get(s, s)] = 1
    tot = sum(w.values())
    return {s: v / tot for s, v in w.items()} if tot else {}


def apply(data, world, cities, nation, resources, state_pop, abbr, citizens=None):
    jobs, cert, health = data["jobs"], data["cert"], data["health"]
    nat = nation["nation"]
    nat["jobs"] = {k: round(v) for k, v in jobs["Malaysia"].items() if k != "_total"}
    nat["jobs_year"] = 2025
    for k, lbl in LABELS.items():
        nation.setdefault("industries", {}).setdefault(k, lbl)
    e = nat.setdefault("education", {})
    e["degree_share"] = round(cert["Malaysia"]["degree"], 4)
    e["diploma_share"] = round(cert["Malaysia"]["diploma"], 4)
    e["phd"] = sum(u["phd"] for u in data["unis"])
    e["masters"] = sum(u["masters"] for u in data["unis"])
    e["bachelor"] = sum(u["bachelor"] for u in data["unis"])
    e.update(NATIONAL)
    h = health["Malaysia"]
    e["doctors_per_10k"] = round(1e4 / float(h["doctor_ratio_2020"]), 1)
    e["dentists_per_10k"] = round(float(h["dentists_2024"]) / sum(state_pop.values()) * 1e4, 2)

    e["staff"] = sum(u["staff"] for u in data["unis"])
    e["staff_phd"] = sum(u["staff_phd"] for u in data["unis"])
    e["phd_output"] = sum(u["phd_output"] for u in data["unis"])
    e["masters_output"] = sum(u["masters_output"] for u in data["unis"])
    e["bachelor_output"] = sum(u["bachelor_output"] for u in data["unis"])
    e["international"] = sum(u["international"] for u in data["unis"])
    e["stem_phd"], e["stem_masters"], e["stem_bachelor"], e["stem_total"] = 21221, 29811, 210049, 313588
    e["medical_schools"] = sum(1 for u in data["unis"] if u["medicine"])
    e["dental_schools"] = sum(1 for u in data["unis"] if u["dentistry"])
    # Citizens row "Education": the labour force by highest certificate, in USACiv's five figure groups
    EDU_KEYS = [("less_than_hs", "Below SPM (no certificate, UPSR or PT3)", ("no_certificate", "not_applicable", "upsr", "pt3")),
                ("high_school", "SPM", ("spm",)), ("some_college", "STPM or certificate", ("stpm", "certificate")),
                ("bachelors", "Diploma", ("diploma",)), ("graduate", "Degree (bachelor's, master's or PhD)", ("degree",))]
    def edu_row(shares_by_state, w, total):
        sh = {k: sum(wt * sum(shares_by_state[s][c] for c in cs) for s, wt in w.items() if s in shares_by_state) for k, _, cs in EDU_KEYS}
        t = sum(sh.values()) or 1
        sh = {k: v / t for k, v in sh.items()}
        return {"total": round(total), "counts": {k: round(total * v) for k, v in sh.items()},
                "shares": {k: round(v, 4) for k, v in sh.items()}, "bachelors_plus": round(sh["graduate"], 4)}
    def occ_row(w, total):
        sh = {k: sum(wt * data["occ"][s][k] for s, wt in w.items() if s in data["occ"]) for k, _, _ in OCCUPATIONS}
        t = sum(sh.values()) or 1
        sh = {k: v / t for k, v in sh.items()}
        return {"total": round(total), "counts": {k: round(total * v) for k, v in sh.items()}, "shares": {k: round(v, 4) for k, v in sh.items()}}
    if citizens is not None:
        citizens.setdefault("groups", {})["workforce"] = [{"key": k, "label": l} for k, l, _ in OCCUPATIONS]
        citizens.setdefault("figures", {})["workforce"] = 20
        citizens["national"]["workforce"] = occ_row({"Malaysia": 1}, jobs["Malaysia"]["_total"])
        citizens.setdefault("groups", {})["education"] = [{"key": k, "label": l} for k, l, _ in EDU_KEYS]
        citizens.setdefault("figures", {})["education"] = 10
        citizens["national"]["education"] = edu_row(cert, {"Malaysia": 1}, cert["Malaysia"]["_lf"])
        citizens["vintage"] = citizens.get("vintage", "") + "; labour force by highest certificate, DOSM LFS 2025 (by state)"
    nat["sectors"] = SECTOR_CONTEXT
    taken, taken_med = set(), set()
    # metros first, so a campus inside a metro is not claimed by a one-hex town in the same hex (Putrajaya)
    for c in sorted(cities, key=lambda c: not c.get("metro")):
        w = _state_weights(c, world, abbr)
        if not w:
            continue
        if c.get("employed"):
            share = {k: sum(wt * jobs[s][k] / jobs[s]["_total"] for s, wt in w.items() if s in jobs) for k in SECTIONS}
            c["jobs"] = {k: round(c["employed"] * v) for k, v in share.items() if v > 0}
            c["jobs_states"] = sorted(w, key=lambda s: -w[s])
        if c.get("employed"):
            c["banking"] = [{"state": st, "branches": sum(v for _, v in data["branches"].get(st, [])),
                             "banks": len(data["branches"].get(st, [])),
                             "top": sorted(data["branches"].get(st, []), key=lambda t: -t[1])[:5]}
                            for st in sorted(w, key=lambda s: -w[s]) if w[st] >= 0.05]
        ed = c.setdefault("education", {}) if c.get("education") is not None or c.get("metro") else None
        if ed is None:
            continue
        ed["degree_share"] = round(sum(wt * cert[s]["degree"] for s, wt in w.items() if s in cert), 4)
        ed["diploma_share"] = round(sum(wt * cert[s]["diploma"] for s, wt in w.items() if s in cert), 4)
        ed["doctors_per_10k"] = round(sum(wt * 1e4 / float(health[s]["doctor_ratio_2020"]) for s, wt in w.items() if s in health), 1)
        ed["dentists_per_10k"] = round(sum(wt * float(health[s]["dentists_2024"]) / state_pop[s] * 1e4 for s, wt in w.items() if s in health and state_pop.get(s)), 2)
        ed["cert_states"] = sorted(w, key=lambda s: -w[s])
        if citizens is not None and c["id"] in citizens["cities"] and c.get("employed"):
            lf = c["employed"] / (1 - (c.get("unemployment") or 0))
            citizens["cities"][c["id"]]["education"] = edu_row(cert, w, lf) | {"states": ed["cert_states"]}
            citizens["cities"][c["id"]]["workforce"] = occ_row(w, c["employed"])
        foot = set(c.get("footprint") or [c["cell"]])
        us = []
        for u in data["unis"]:
            if u["cell"] in foot and u["id"] not in taken:
                taken.add(u["id"])
                us.append({"name": u["name"], "short": u["short"], "campus": u["main_campus"],
                           **{k: u[k] for k in INT_COLS if u.get(k) is not None}})
        if us:
            ed["universities"] = us
        ms = []
        for k, m in enumerate(data["med"]):
            if m["cell"] in foot and k not in taken_med:
                taken_med.add(k)
                ms.append({"uni": next(u["short"] for u in data["unis"] if u["id"] == m["uni"]), "school": m["school"],
                           "campus": m["campus"], "medicine": m["medicine"], "dentistry": m["dentistry"]})
        if ms:
            ed["medical_schools"] = ms


def lenses(data, mapped, owner, state_pop):
    cert, health, unis = data["cert"], data["health"], data["unis"]
    post = {}
    for u in unis:
        post[u["state"]] = post.get(u["state"], 0) + u["phd"] + u["masters"]
    defs = [
        ("degrees", "Degrees", "of the labour force", "pct", "degrees", "l-degrees", "🎓", "dosm_lfs_ts", "good",
         "Share of the labour force whose highest certificate is a degree (bachelor's, master's or PhD; DOSM does not split them by state), 2025. Kuala Lumpur and Putrajaya lead at about a third; Sabah is near 8%. A state figure: every hex in a state shows the same value.",
         lambda s: cert[s]["degree"]),
        ("diplomas", "Diplomas", "of the labour force", "pct", "degrees", "l-degree", "📜", "dosm_lfs_ts", "good",
         "Share of the labour force whose highest certificate is a diploma, 2025. A state figure.",
         lambda s: cert[s]["diploma"]),
        ("postgrads", "Postgrads", "PhD and master's students per 10,000 residents", "float", "broadband", "i-education", "🧑‍🎓", "mohe_spt2025", "good",
         "PhD and master's students enrolled at public universities in 2025 per 10,000 residents, counted at each university's main campus. Private universities (about 18,000 PhD students more) are not included. A state figure.",
         lambda s: post.get(s, 0) / state_pop[s] * 1e4),
        ("doctors", "Doctors", "doctors per 10,000 residents", "float", "uninsured", "i-health", "🩺", "moh_pk2021", "good",
         "Registered doctors (public and private) per 10,000 residents at the end of 2020, the latest state table MOH has published openly. Putrajaya and Kuala Lumpur are high because the big hospitals and ministry are there. A state figure.",
         lambda s: 1e4 / float(health[s]["doctor_ratio_2020"])),
        ("dentists", "Dentists", "dentists per 10,000 residents", "float", "home", "i-health", "🦷", "mdc_2024", "good",
         "Active dental practitioners (with a 2024 practising certificate, public and private) per 10,000 residents. A state figure.",
         lambda s: float(health[s]["dentists_2024"]) / state_pop[s] * 1e4),
    ]
    born = data["born"]
    defs.insert(3, ("uni_students", "Uni students", "public university students per 10,000 residents, by home state", "float", "degrees", "l-degrees", "🎒", "mohe_spt2025", "good",
         "Malaysian students at public universities in 2025 per 10,000 residents of the state they were born in (MOHE, by state of birth), wherever they study. Shows which states send the most young people to public universities. A state figure.",
         lambda s: born[s]["enrolment"] / state_pop[s] * 1e4))
    veh = data["veh"]
    br = {st: sum(v for _, v in lst) for st, lst in data["branches"].items()}
    defs.append(("bank_branches", "Bank branches", "commercial bank branches per 100,000 residents", "float", "x", "i-finance", "🏦", "abm_branches", "good",
         "Commercial bank branches per 100,000 residents, 31 December 2025 (Association of Banks in Malaysia; standalone Islamic bank branches not included). Kuala Lumpur has 271 branches of 24 banks; Perlis has 8. A state figure.",
         lambda s: br.get(s, 0) / state_pop[s] * 1e5))
    out = []
    for key, name, unit, fmt, ramp, ic, em, src, hi, desc, fn in defs + [
        ("cars", "Cars", "of households own a car", "pct", "x", None, "🚗", "dosm_amenities_2022", "neutral",
         "Share of households owning at least one car, 2022 (DOSM Basic Amenities Survey). Kuala Lumpur and Putrajaya are near 97–100%; Sabah and Sarawak are about 80%. A state figure.",
         lambda s: veh[s]["car"]),
        ("motorbikes", "Motorbikes", "of households own a motorcycle or scooter", "pct", "x", None, "🛵", "dosm_amenities_2022", "neutral",
         "Share of households owning a motorcycle or scooter, 2022. Highest in the northern and east-coast states (over 90%), lowest in Sabah (45%). A state figure.",
         lambda s: veh[s]["motorcycle"]),
    ]:
        grp = "living" if key in ("cars", "motorbikes") else "economy" if key == "bank_branches" else "education"
        vals = [fn(s["name"]) if s["name"] in cert and s["name"] in state_pop else None for s in mapped]
        vv = sorted(v for v in vals if v is not None)
        hi_ = vv[-2] if len(vv) > 2 and vv[-1] > 1.5 * vv[-2] else vv[-1]  # Putrajaya would flatten the rest
        out.append({"id": key, "name": name, "group": grp, "unit": unit, "format": fmt, "scale": "linear",
                    "domain": [round(vv[0], 4), round(hi_, 4)], "ramp": ramp, "icon": ic, "emoji": em,
                    "higher_is": hi, "source": src, "description": desc,
                    "values": [round(vals[o], 4) if o >= 0 and vals[o] is not None else None for o in owner]})
    return out
