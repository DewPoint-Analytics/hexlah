"""Terrain and cartographic features for the Malaysia renderer."""
from functools import lru_cache
from math import asin, asinh, degrees, pi, radians, tan
from PIL import Image
from shapely.geometry import LineString, box

TILE_ZOOM = 6
TILE_COUNT = 2 ** TILE_ZOOM


class MissingTile(FileNotFoundError):
    pass

def add_terrain(world, tile_dir, earth, cos_lat, north, step_x, step_y):
    @lru_cache
    def tile(x, y):
        path = tile_dir / f"{x}-{y}.png"
        if not path.exists():
            raise MissingTile(f"Missing elevation tile {path.name}: download "
                             f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{TILE_ZOOM}/{x}/{y}.png "
                             f"and save it as {path}")
        with Image.open(path) as src:
            return src.convert("RGB")

    def elevation(x, y):
        lon = 97 + degrees(x / (earth * cos_lat))
        lat = degrees(asin(north - y * cos_lat / earth))
        px = (lon + 180) / 360 * TILE_COUNT * 256
        py = (1 - asinh(tan(radians(lat))) / pi) / 2 * TILE_COUNT * 256
        tx, ix = divmod(int(px), 256)
        ty, iy = divmod(int(py), 256)
        r, g, b = tile(tx, ty).getpixel((ix, iy))
        return r * 256 + g + b / 256 - 32768

    cols = world["grid"]["cols"]
    radius = world["grid"]["radius"]
    offsets = [(0, 0)] + [(a*radius, b*radius) for a,b in
                           ((.5,0),(-.5,0),(.25,.48),(.25,-.48),(-.25,.48),(-.25,-.48))]
    peaks = []
    for i, water in enumerate(world["water"]):
        row, col = divmod(i, cols)
        x, y = step_x*(col+0.5*(row%2)), step_y*row
        values = [elevation(x+dx, y+dy) for dx,dy in offsets]
        samples = [v for v in values if v > 0] if not water else [v for v in values if v <= 0]
        mean = round(sum(samples)/len(samples)) if samples else 0
        peak = round(max(samples, default=0)) if not water else 0
        world["elev"][i] = mean
        peaks.append(peak)
        if not water:
            spread = peak - min(samples,default=0)
            world["relief"][i] = 3 if peak>=2300 else 2 if peak>=900 or spread>=650 else 1 if peak>=250 or spread>=200 else 0
    world["elev_max"] = peaks

def places(features, world, project, step_x, step_y):
    cols = world["grid"]["cols"]
    states = {s["name"]:s["abbr"] for s in world["states"]}
    aliases = {"Kelang":"Klang","Keluang":"Kluang","Kota Baharu":"Kota Bharu","Malacca":"Melaka"}
    regions = {"Trengganu":"Terengganu","Kuala Lumpur":"W.P. Kuala Lumpur","Putrajaya":"W.P. Putrajaya"}
    land = [i for i,o in enumerate(world["owner"]) if o>=0]
    def center(i):
        row,col=divmod(i,cols)
        return step_x*(col+.5*(row%2)),step_y*row
    out = []
    for feature in features:
        p=feature["properties"]
        original=p["NAME"]
        name=aliases.get(original,original)
        state=regions.get(original,regions.get(p["ADM1NAME"],p["ADM1NAME"]))
        x,y=project(*feature["geometry"]["coordinates"][:2])
        cell=min(land,key=lambda i:(center(i)[0]-x)**2+(center(i)[1]-y)**2)
        out.append({"id":str(p["NE_ID"]),"name":name,"full":name+", "+state,"states":[states[state]],
                    "x":round(x,1),"y":round(y,1),"cell":cell,"capital":name=="Kuala Lumpur",
                    "population":p["POP_MAX"],"metro":False})
    return sorted(out,key=lambda city:city["population"],reverse=True)

def rivers(features, world, project):
    edges = box(0,0,world["width"],world["height"])
    out = []
    for feature in features:
        geo=feature["geometry"]
        lines=[geo["coordinates"]] if geo["type"]=="LineString" else geo["coordinates"]
        for line in lines:
            clipped=LineString([project(*c[:2]) for c in line]).intersection(edges)
            parts=list(clipped.geoms) if hasattr(clipped,"geoms") else [clipped]
            for part in parts:
                if part.geom_type!="LineString" or part.is_empty or part.length<8:
                    continue
                out.append({"name":feature["properties"]["name"] or "","rank":feature["properties"]["scalerank"] or 1,
                            "pts":[round(v,2) for xy in part.coords for v in xy]})
    return out
