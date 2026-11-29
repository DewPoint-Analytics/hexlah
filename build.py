"""Generate Malaysian v2 map data for the USACiv browser renderer."""
import csv
import json
from math import ceil, cos, radians, sqrt
from numpy import sin
from pathlib import Path
import sqlite3

from geography import MissingTile, add_terrain, places, rivers
import districts
import mapart

from shapely.geometry import Polygon, shape
from shapely.strtree import STRtree
from shapely import make_valid, transform, union_all

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "inputs"
OUTPUT = ROOT / "docs/data"
RADIUS = 10.0
W, H = sqrt(3) * RADIUS, 1.5 * RADIUS
EARTH = 6371.0088
COS_LAT = cos(radians(4))
ALIASES = {"Penang": "Pulau Pinang", "Malacca": "Melaka",
           **{name: f"W.P. {name}" for name in ("Kuala Lumpur", "Labuan", "Putrajaya")}}
REGIONS = [
    ("01","JHR","Johor"), ("02","KDH","Kedah"), ("03","KTN","Kelantan"),
    ("04","MLK","Melaka"), ("05","NSN","Negeri Sembilan"), ("06","PHG","Pahang"),
    ("07","PNG","Pulau Pinang"), ("08","PRK","Perak"), ("09","PLS","Perlis"),
    ("10","SGR","Selangor"), ("11","TRG","Terengganu"), ("12","SBH","Sabah"),
    ("13","SWK","Sarawak"), ("14","KUL","W.P. Kuala Lumpur"),
    ("15","LBN","W.P. Labuan"), ("16","PJY","W.P. Putrajaya"),
]
SOURCES = [
    {"id":"dosm_gdp","name":"DOSM real GDP by state","url":"https://data.gov.my/data-catalogue/gdp_state_real_supply","license":"CC BY 4.0"},
    {"id":"dosm_pop","name":"DOSM population by state","url":"https://open.dosm.gov.my/data-catalogue/population_state","license":"CC BY 4.0"},
    {"id":"boundaries","name":"geoBoundaries Malaysia ADM1 · © OpenStreetMap contributors","url":"https://www.geoboundaries.org/api/current/gbOpen/MYS/ADM1/","license":"ODbL 1.0"},
    {"id":"ne","name":"Natural Earth neighbouring land","url":"https://www.naturalearthdata.com/about/terms-of-use/","license":"Public domain"},
]

def read(name):
    return json.loads((INPUT / name).read_text())

def write(name, value):
    (OUTPUT / f"{name}.json").write_text(json.dumps(value, separators=(",", ":"), allow_nan=False))

def project(lon, lat, _=None):
    # Lambert cylindrical equal-area projection, standard parallel 4° N.
    return EARTH * (lon - 97) * radians(1) * COS_LAT, EARTH * (sin(radians(8.5)) - sin(lat * radians(1))) / COS_LAT

def geometry(feature):
    return make_valid(transform(shape(feature["geometry"]), project, interleaved=False))

def world_data(states):
    boundaries = {ALIASES.get(f["properties"]["shapeName"], f["properties"]["shapeName"]): geometry(f)
                  for f in read("boundaries.geojson")["features"]}
    assert set(boundaries) == {s["name"] for s in states}
    domestic = [boundaries[s["name"]] for s in states]
    foreign = union_all([geometry(f) for f in read("ne-neighbours.geojson")["features"]]).difference(union_all(domestic))
    tree = STRtree(domestic)
    cols, rows = ceil(2700 / W) + 1, ceil(960 / H) + 1
    corners = [(RADIUS*cos(radians(60*k-30)), RADIUS*sin(radians(60*k-30))) for k in range(6)]
    owner, water, options = [], [], [[] for _ in states]
    for row in range(rows):
        for col in range(cols):
            x, y = W*(col + 0.5*(row%2)), H*row
            tile = Polygon([(x+dx, y+dy) for dx,dy in corners])
            overlap = [(tile.intersection(domestic[i]).area,int(i)) for i in tree.query(tile)]
            overlap = [(a,i) for a,i in overlap if a > 0.01]
            foreign_area = tile.intersection(foreign).area
            land_area = sum(a for a,_ in overlap) + foreign_area
            for area,i in overlap:
                options[i].append((area,len(owner)))
            if land_area >= tile.area / 2:
                owner.append(max(overlap + [(foreign_area,-2)])[1])
                water.append(0)
            else:
                owner.append(-1)
                water.append(2 if land_area > 0.01 else 1)
    # At this resolution tiny regions can otherwise disappear. Reserve one
    # maximum-overlap tile only when a region has no normally assigned tile.
    reserved = set()
    for i,candidates in sorted(enumerate(options),key=lambda item:len(item[1])):
        if i in owner:
            continue
        available = [(a,j) for a,j in candidates if j not in reserved and
                     (owner[j] < 0 or owner.count(owner[j]) > 1)]
        if not available:
            continue
        _,cell = max(available)
        owner[cell],water[cell] = i,0
        reserved.add(cell)
    print("Regions below tile resolution:", [states[i]["name"] for i in range(len(states)) if i not in owner])
    n = len(owner)
    result = {"version":2,"grid":{"radius":RADIUS,"cols":cols,"rows":rows},
              "width":W*(cols-0.5),"height":H*(rows-1)+RADIUS,"margin":0,
              "states":states,"owner":owner,"water":water,"county":[-1]*n,
              "elev":[0]*n,"relief":[0]*n,"cover":[0]*n,"rivers":[],"counties":[]}
    try:
        add_terrain(result, INPUT / "terrarium", EARTH, COS_LAT, sin(radians(8.5)), W, H)
    except MissingTile as err:
        # Reuse the terrain of the last full build when the grid is unchanged, so a missing tile is not fatal.
        old_path = OUTPUT / "world.json"
        old = json.loads(old_path.read_text()) if old_path.exists() else {}
        if old.get("grid") != result["grid"] or len(old.get("elev", [])) != n:
            raise SystemExit(str(err))
        print(f"WARNING: {err}\n         Reusing elevation from the existing docs/data/world.json.")
        for key in ("elev", "relief", "elev_max"):
            result[key] = old[key]
    result["rivers"] = rivers(read("rivers.geojson")["features"], result, project)
    return result, dict(zip((s["name"] for s in states), domestic))

def metrics():
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        db.executescript("CREATE TABLE gdp(series,date,state,sector,value REAL); CREATE TABLE population(state PRIMARY KEY,population REAL);")
        with (INPUT/"gdp.csv").open(newline="") as src:
            db.executemany("INSERT INTO gdp VALUES (:series,:date,:state,:sector,:value)",
                           (r for r in csv.DictReader(src) if r["date"][:4] in ("2024","2025")))
        with (INPUT/"population.csv").open(newline="") as src:
            db.executemany("INSERT INTO population VALUES (:state,:population)",
                           (r for r in csv.DictReader(src) if (r["date"],r["sex"],r["age"],r["ethnicity"]) ==
                            ("2025-01-01","both","overall","overall")))
        return {r["state"]:dict(r) for r in db.execute((ROOT/"metrics.sql").read_text())}

def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    records = metrics()
    states = [{"fips":code,"abbr":abbr,"name":name} for code,abbr,name in REGIONS]
    world, boundaries = world_data(states)
    district_lenses, n_districts = districts.build(world, states, boundaries, INPUT, project)
    owner = world["owner"]
    sectors = ("agriculture","mining","manufacturing","construction","services")
    mapped = []
    for state in states:
        row = records[state["name"]]
        gdp = row["gold"] * 1e9
        mapped.append({**state,"population":round(row["people"]*1e6),"gdp":gdp,"gdp_year":2025,
                       "yields":{"gold":gdp},"growth":row["growth"]/100,"growth_years":[2024,2025],
                       "growth_label":"Real GDP growth","growth_short":"GDP","growth_source":"DOSM real GDP at constant 2015 prices",
                       "gdp_by_industry":{key:row[key]*1e6 for key in sectors}})
    # Header yields beyond Gold: Food and Production from DOSM GDP by sector, Culture from hotel guests,
    # unemployment from the district labour force survey summed by state.
    econ = {r["state"]: r for r in csv.DictReader((INPUT / "state_economy.csv").open(encoding="utf-8"))}
    lf, unemp, emp = {}, {}, {}
    for r in csv.DictReader((INPUT / "dosm" / "lfs_district.csv").open(encoding="utf-8")):
        if r["date"] == "2024-01-01" and r["lf"]:
            lf[r["state"]] = lf.get(r["state"], 0) + float(r["lf"])
            unemp[r["state"]] = unemp.get(r["state"], 0) + float(r["lf_unemployed"] or 0)
            emp[r["state"]] = emp.get(r["state"], 0) + float(r["lf_employed"] or 0)
    for state in mapped:
        g = state["gdp_by_industry"]
        e = econ[state["name"]]
        state["yields"]["food"] = g["agriculture"]
        state["yields"]["production"] = g["manufacturing"] + g["mining"] + g["construction"]
        state["yields"]["culture"] = int(e["hotel_guests_domestic_2024"]) + int(e["hotel_guests_international_2024"])
        if lf.get(state["name"]):
            state["unemployment"] = round(unemp[state["name"]] / lf[state["name"]], 4)
            state["employed"] = round(emp[state["name"]] * 1000)
    for key in ("gold", "food", "production", "culture"):
        val = (lambda s: s["gdp"]) if key == "gold" else (lambda s, k=key: s["yields"][k])
        for rank, state in enumerate(sorted(mapped, key=val, reverse=True), 1):
            state.setdefault("ranks", {})[key] = rank
    total = sum(s["gdp"] for s in mapped)
    population = sum(s["population"] for s in mapped)
    write("world", world)
    infrastructure, wonders, resources, trade = mapart.build(world, INPUT, project)
    write("trade", trade)
    write("infrastructure", infrastructure)
    write("wonders", wonders)
    write("resources", resources)
    write("cities", places(read("cities.geojson")["features"], world, project, W, H))
    write("states", mapped)
    write("nation", {"vintage":"DOSM 2025 · 16 mapped regions","unemployment_source":"DOSM Labour Force Survey 2024 (national rate; states summed from districts, no data for Perlis and the Federal Territories)","year":2025,"gdp_vintage":"DOSM real GDP, 2025 preliminary",
                     "nation":{"population":population,"gdp":total,"gdp_year":2025,
                               "yields":{"gold":total,**{k:sum(s["yields"][k] for s in mapped) for k in ("food","production","culture")}},
                               "gdp_by_industry":{k:sum(s["gdp_by_industry"][k] for s in mapped) for k in sectors},
                               "unemployment":0.032,"employed":16_370_000},
                     "yields":[
                        {"key":"food","icon":"y-food","emoji":"🌾","label":"Food","color":"#8fc93a","unit":"rm","industries":["agriculture"],
                         "description":"Agriculture, forestry and fishing GDP: palm oil, rubber, rice, fruit, fish and timber.","source":"DOSM real GDP by state, 2025"},
                        {"key":"production","icon":"y-production","emoji":"⚙️","label":"Production","color":"#e8823a","unit":"rm","industries":["manufacturing","mining","construction"],
                         "description":"Manufacturing (chips and electronics included), mining (oil and gas) and construction GDP.","source":"DOSM real GDP by state, 2025"},
                        {"key":"gold","icon":"y-gold","emoji":"💰","label":"Gold","color":"#f2c94c","unit":"rm",
                         "industries":[],"description":"Real GDP in ringgit at constant 2015 prices. Mapped regional total excludes unallocated Supra GDP."},
                        {"key":"culture","icon":"y-culture","emoji":"🎭","label":"Culture","color":"#b98be0","unit":"guests","industries":[],
                         "description":"Hotel guests in 2024, domestic plus international. Culture is tourism: who comes to stay.","source":"Tourism Malaysia, hotel guests by state, 2024"}],
                     "industries":{},"gdp_industries":{k:k.title() for k in sectors}})
    lenses = []
    for key,name,unit,field,source in [
        ("population","State population","residents","population","dosm_pop"),
        ("gold","State GDP","RM billion","gdp","dosm_gdp"),
        ("growth","State GDP growth","%","growth","dosm_gdp"),
    ]:
        factor = {"gold":1e-9,"growth":100}.get(key,1)
        values = [s[field]*factor for s in mapped]
        lenses.append({"id":key,"name":name,"group":"regions","unit":unit,"format":"int" if key=="population" else "float",
                       "scale":"linear","domain":[min(values),max(values)],"ramp":["#302554","#85447c","#efae62","#fff4b9"],
                       "higher_is":"neutral","source":source,
                       "description":"DOSM 2025 regional value repeated across its tiles. Each tile displays the value of its region.",
                       "values":[values[o] if o>=0 else None for o in owner]})
    # Faith: every mosque in the open masjid list, counted per hex and per district resident.
    grid = mapart.Grid(world)
    mosque_cell = [0] * len(owner)
    for r in csv.DictReader((INPUT / "faith" / "masjid_malaysia_2026.csv").open(encoding="utf-8")):
        i = grid.cell_at(*project(float(r["lon"]), float(r["lat"])))
        if i < 0 or owner[i] < 0:
            x, y = project(float(r["lon"]), float(r["lat"]))
            i = grid.nearest_owned(x, y)
        mosque_cell[i] += 1
    county, counties = world["county"], world["counties"]
    per_county = [0] * len(counties)
    for i, n in enumerate(mosque_cell):
        if county[i] >= 0:
            per_county[county[i]] += n
    lenses.append({"id":"mosques","name":"Mosques","group":"faith","unit":"mosques in this hex","format":"int","scale":"log",
                   "domain":[1, max(mosque_cell)],"ramp":["#13261f","#1e5a45","#2f8f68","#9ccf8a","#f3f0c0"],"higher_is":"neutral","source":"masjid",
                   "description":"Mosques in each hex (about 260 km²), from an open list of 6,921 mosques. Surau are not included; the list is not an official register.",
                   "values":[mosque_cell[i] if owner[i] >= 0 else None for i in range(len(owner))]})
    rate = [per_county[j] / counties[j]["population"] * 1e4 if counties[j].get("population") else None for j in range(len(counties))]
    vals = [rate[county[i]] if owner[i] >= 0 and county[i] >= 0 else None for i in range(len(owner))]
    fv = sorted(v for v in vals if v is not None)
    lenses.append({"id":"mosques_pc","name":"Mosques per 10k","group":"faith","unit":"mosques per 10,000 residents","format":"float","scale":"linear",
                   "domain":[round(fv[int(len(fv)*.02)],2), round(fv[int(len(fv)*.98)],2)],"ramp":["#13261f","#1e5a45","#2f8f68","#9ccf8a","#f3f0c0"],"higher_is":"neutral","source":"masjid",
                   "description":"Mosques per 10,000 residents of each district (all residents, not only Muslims). Rural districts rank highest; big Selangor districts like Petaling and Hulu Langat have fewer, larger mosques. The open list is fuller in some states than others (Sabah lists 1,149, Selangor 448), so it is best compared within a state.",
                   "values":[None if v is None else round(v, 3) for v in vals]})
    extra = {r["state"]: r for r in csv.DictReader((INPUT / "state_economy.csv").open(encoding="utf-8"))}
    land = {s["name"]: boundaries[s["name"]].area for s in mapped}
    for key,name,group,unit,fmt,ramp,source,desc,value in [
        ("oil_palm","Oil palm","food","of land","pct",["#2a2a1a","#3f5a22","#6f8f2e","#b5c84a","#f1f0a0"],"mpob_area",
         "Share of each state's land planted with oil palm in December 2024 (MPOB). A state figure: every hex in a state shows the same value. Kuala Lumpur, Labuan and Putrajaya have none listed.",
         lambda s: int(extra[s["name"]]["oil_palm_ha_2024"]) / 100 / land[s["name"]]),
        ("tourism","Tourism","economy","hotel guests per resident","float",["#1d2140","#2f5c8a","#3aa39a","#f2c94c","#fff1c1"],"tourism_hotels",
         "Hotel guests in 2024 (domestic plus international, Tourism Malaysia) per resident. A state figure: every hex in a state shows the same value.",
         lambda s: (int(extra[s["name"]]["hotel_guests_domestic_2024"]) + int(extra[s["name"]]["hotel_guests_international_2024"])) / s["population"]),
    ]:
        values = [value(s) for s in mapped]
        lenses.append({"id":key,"name":name,"group":group,"unit":unit,"format":fmt,"scale":"linear",
                       "domain":[round(min(values),4),round(max(values),4)],"ramp":ramp,"higher_is":"neutral","source":source,
                       "description":desc,"values":[round(values[o],4) if o>=0 else None for o in owner]})
    write("lenses",{"vintage":"DOSM, latest district and state releases","groups":districts.GROUPS,
                    "lenses":district_lenses+lenses})
    SOURCES.extend(districts.SOURCES)
    SOURCES.extend(mapart.SOURCES)
    SOURCES.append({"id":"mpob_area","name":"MPOB, oil palm planted area by state, December 2024","url":"https://bepi.mpob.gov.my/images/area/2024/Area_summary2024.pdf","license":"Government publication"})
    SOURCES.append({"id":"tourism_hotels","name":"Tourism Malaysia, hotel guests by state, January-December 2024","url":"https://data.tourism.gov.my/frontend/pdf/infographic_paid_accommodation_survey_performance_january-december_2024_final.pdf","license":"Government publication"})
    SOURCES.append({"id":"lada","name":"Langkawi Development Authority (LADA), visitor arrivals 2023",
                    "url":"https://lada.gov.my/en/statistics","license":"Government publication"})
    SOURCES.append({"id":"mot_ports","name":"Ministry of Transport, Transport Statistics Malaysia 2024 (Tables 3.1 and 3.5)",
                    "url":"https://www.mot.gov.my/en/Statistik%20Tahunan%20Pengangkutan/Transport%20Statistics%20Malaysia%202024.pdf",
                    "license":"Government publication"})
    SOURCES.extend([
        {"id":"terrarium","name":"Mapzen Terrarium elevation","url":"https://registry.opendata.aws/terrain-tiles/","license":"See data source terms"},
        {"id":"ne_detail","name":"Natural Earth populated places and rivers","url":"https://www.naturalearthdata.com/downloads/10m-cultural-vectors/","license":"Public domain"},
    ])
    write("sources", [{"id":s["id"],"title":s["name"],"homepage":s["url"],
                       "publisher":s["name"],"license":s["license"],"description":""}
                      for s in SOURCES])
    print(f"{len(owner)} cells; {sum(o>=0 for o in owner)} Malaysian cells; {len(states)} regions; {n_districts} districts")

if __name__ == "__main__":
    main()
