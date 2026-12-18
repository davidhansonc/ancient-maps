#!/usr/bin/env python3
"""
Build the map's data (app/data/) from open sources.

  python3 pipeline/build.py --src corpora
      corpora/pleiades.datasets   https://github.com/isawnyu/pleiades.datasets   (CC BY 3.0)
      corpora/geodata             https://github.com/AWMC/geodata                (ODbL)
      corpora/Bible-Geocoding-Data https://github.com/openbibleinfo/Bible-Geocoding-Data (CC BY 4.0)
  (pipeline/fetch.sh clones them.)

Writes
  app/data/places.json   one row per place: the map draws and searches these
  app/data/d/NN.json     the details of each place (names, description, text citations, Bible verses), in 64 shards
  app/data/layers/*.json AWMC roads, aqueducts, empires and provinces, simplified
  app/data/sources.json  what came from where, with licenses

A place is a Pleiades place with a location, or a Bible place from OpenBible.info that Pleiades does not have.
OpenBible places are joined to Pleiades by the Pleiades id or the Wikidata id they share.
Ancient text citations come from the Pleiades references that carry a CTS URN (Strabo, Pausanias, Herodotus ...):
the Greek Reader app opens them (greekreader://cite?w=tlg0099.tlg001&r=17.3.8).
Bible verses are OpenBible's (English numbering, OSIS); pipeline/inputs/eng_heb.tsv turns them into Hebrew numbering
for ANE Reader, and pipeline/inputs/greek-bible-places.json (from the Greek Bible app) adds the Septuagint's Greek name.
"""
import argparse, ast, csv, json, math, os, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "app" / "data"
csv.field_size_limit(10**8)

# The area the app is about: Spain and Britain to India and China, the Danube to Upper Egypt and Arabia.
# (pipeline/inputs/world-places.tsv adds places anywhere, for the texts of the Ancient Texts app.)
BBOX = (-20.0, -5.0, 125.0, 60.0)  # west, south, east, north

# Place types, grouped for the map's symbols and filters (Pleiades vocabulary -> group)
GROUPS = [
    ("settlement", "Cities and towns", ["settlement", "fortified-settlement", "urban", "polis", "settlement-modern", "tell", "oppidum", "station", "deme-attic", "village", "colonia", "municipium", "port", "townhouse"]),
    ("region", "Regions, peoples, provinces", ["region", "people", "province", "province-2", "label", "diocese", "satrapy", "province-roman", "province-hellenistic", "nome-egypt", "ethnic-region", "district"]),
    ("water", "Rivers, lakes and seas", ["river", "lake", "water-open", "water-inland", "spring", "bay", "estuary", "lagoon", "marsh-wetland", "strait", "canal", "oasis", "well", "reservoir"]),
    ("land", "Mountains, islands, capes", ["mountain", "island", "cape", "archipelago", "hill", "pass", "plain", "valley", "peninsula", "desert", "forest", "cave", "isthmus", "plateau", "promontory", "ridge", "volcano"]),
    ("sacred", "Temples, sanctuaries, churches", ["temple", "temple-2", "sanctuary", "shrine", "church", "church-2", "monastery", "synagogue", "mosque", "oracle", "altar", "mithraeum", "nuraghe"]),
    ("military", "Forts and camps", ["fort", "fort-2", "fortlet", "fortress", "military-installation-or-camp-temporary", "tower-defensive", "wall-2", "wall", "watchtower", "military-base", "frontier-system-limes"]),
    ("site", "Monuments, tombs and other sites", []),
]
GROUP_OF = {t: i for i, (_, _, ts) in enumerate(GROUPS) for t in ts}
OTHER = len(GROUPS) - 1
# Too small to matter on this map
SKIP_TYPES = {"city-block", "townhouse", "numbered feature", "unlabeled", "centuriation", "findspot", "villa", "bath",
              "cemetery", "tumulus", "city-gate", "architecturalcomplex", "mine", "mine-2", "quarry", "bridge", "road"}

LANGS = {"grc": "Greek", "la": "Latin", "hbo": "Hebrew", "he": "Hebrew", "akk": "Akkadian", "sux": "Sumerian",
         "egy": "Egyptian", "arc": "Aramaic", "syc": "Syriac", "phn": "Phoenician", "hit": "Hittite", "peo": "Old Persian",
         "cop": "Coptic", "xpu": "Punic", "uga": "Ugaritic", "elx": "Elamite", "en": "English", "ar": "Arabic", "tr": "Turkish",
         "fa": "Persian", "el": "Modern Greek", "it": "Italian", "fr": "French", "es": "Spanish", "de": "German",
         "hy": "Armenian", "grc-Latn": "Greek", "la-Latn": "Latin", "cel": "Celtic", "ib": "Iberian"}
ANCIENT = {"grc", "la", "hbo", "he", "akk", "sux", "egy", "arc", "syc", "phn", "hit", "peo", "cop", "xpu", "uga", "elx", "cel"}


def rd(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def year(s):
    try:
        return int(float(s))
    except (TypeError, ValueError):
        return None


def fold(s):
    """Search key: no accents, lower case, final sigma, Greek and Latin letters kept."""
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower().replace("ς", "σ")
    return re.sub(r"[^\w ]+", " ", s).strip()


def clean_title(t):
    return re.sub(r"\s+", " ", t or "").strip()


def build_pleiades(src):
    G = src / "pleiades.datasets" / "data" / "gis"
    places = {}
    for r in rd(G / "places.csv"):
        try:
            lat, lon = float(r["representative_latitude"]), float(r["representative_longitude"])
        except ValueError:
            continue
        if not (BBOX[0] <= lon <= BBOX[2] and BBOX[1] <= lat <= BBOX[3]):
            continue
        places[r["id"]] = {"id": r["id"], "t": clean_title(r["title"]), "lat": lat, "lon": lon, "desc": r["description"].strip(),
                           "prec": r["location_precision"], "types": [], "names": [], "y0": None, "y1": None, "refs": 0, "links": 0}
    for r in rd(G / "places_place_types.csv"):
        p = places.get(r["place_id"])
        if p is not None:
            p["types"].append(r["place_type"])
    for fn in ("location_points.csv", "location_linestrings.csv", "location_polygons.csv"):
        for r in rd(G / fn):
            p = places.get(r["place_id"])
            if p is None:
                continue
            a, b = year(r["year_after_which"]), year(r["year_before_which"])
            if a is not None:
                p["y0"] = a if p["y0"] is None else min(p["y0"], a)
            if b is not None:
                p["y1"] = b if p["y1"] is None else max(p["y1"], b)
    for r in rd(G / "names.csv"):
        p = places.get(r["place_id"])
        if p is None:
            continue
        lang = r["language_tag"] or ""
        att = (r["attested_form"] or "").strip()
        rom = [x.strip() for x in (r["romanized_form_1"] or "").split(",") if x.strip()]
        p["names"].append([lang, att, rom[0] if rom else "", rom[1:], year(r["year_after_which"]), year(r["year_before_which"]), r["name_type"]])
        a, b = year(r["year_after_which"]), year(r["year_before_which"])
        if a is not None:
            p["y0"] = a if p["y0"] is None else min(p["y0"], a)
        if b is not None:
            p["y1"] = b if p["y1"] is None else max(p["y1"], b)
    # how much is said about a place: references and connections (read from the per-place JSON)
    J = src / "pleiades.datasets" / "data" / "json"
    cites = defaultdict(list)
    wikidata = {}
    conns = defaultdict(list)
    for dp, _, fns in os.walk(J):
        for fn in fns:
            if not fn.endswith(".json"):
                continue
            pid = fn[:-5]
            p = places.get(pid)
            if p is None:
                continue
            d = json.load(open(os.path.join(dp, fn), encoding="utf-8"))
            refs = d.get("references") or []
            p["refs"] = len(refs)
            p["links"] = len(d.get("connections") or []) + len(d.get("connectsWith") or [])
            for c in d.get("connections") or []:
                to = (c.get("connectsTo") or "").rsplit("/", 1)[-1]
                if to:
                    conns[pid].append([c.get("connectionType") or "", to])
            for r in refs:
                s = " ".join(str(r.get(k) or "") for k in ("accessURI", "alternateURI", "otherIdentifier"))
                for m in re.finditer(r"urn:cts:(greekLit|latinLit):([a-z]+\d+\.[a-z]+\d+)(?:\.[\w-]+)?:(\d+(?:\.\d+)*[a-z]?)", s):
                    cites[pid].append([m.group(2), m.group(3), (r.get("shortTitle") or "").split("(")[0].strip()])
    # The Pausanias alignments (an index of passages -> places) add to the citations
    pi = src / "pleiades.datasets" / "data" / "indexes" / "paus-spiro-perseus.json"
    if pi.exists():
        for urn, v in json.load(open(pi, encoding="utf-8")).items():
            m = re.search(r"urn:cts:greekLit:(tlg0525\.tlg001)\.[\w-]+:([\d.]+)", urn)
            if not m:
                continue
            for a in v.get("alignments", []):
                pid = a.rsplit("/", 1)[-1]
                if pid in places:
                    cites[pid].append([m.group(1), m.group(2), "Paus."])
    wi = src / "pleiades.datasets" / "data" / "indexes" / "wikidata.json"
    if wi.exists():
        for k, v in json.load(open(wi, encoding="utf-8")).items():
            pid = k.rsplit("/", 1)[-1]
            for a in v.get("alignments", []):
                q = re.search(r"(Q\d+)", a)
                if q and pid in places:
                    wikidata.setdefault(q.group(1), pid)
    return places, cites, wikidata, conns


def eng_heb_map():
    M = {}
    for line in open(HERE / "inputs" / "eng_heb.tsv", encoding="utf-8"):
        if line.startswith("#") or "\t" not in line:
            continue
        b, e, h = line.rstrip("\n").split("\t")
        M[(b, e)] = h
    return M


OT = set("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL "
         "AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL".split())


def build_bible(src):
    """OpenBible places: id -> {name, verses (OSIS, English numbering), usx (USFM book, Hebrew numbering in the OT), pleiades, wikidata}"""
    gb = json.load(open(HERE / "inputs" / "greek-bible-places.json", encoding="utf-8"))
    coords = {p["id"]: p for p in gb["p"]}
    EH = eng_heb_map()
    out = {}
    for line in open(src / "Bible-Geocoding-Data" / "data" / "ancient.jsonl", encoding="utf-8"):
        d = json.loads(line)
        def lit(k):
            v = d.get(k)
            if isinstance(v, str):
                try:
                    return ast.literal_eval(v)
                except Exception:
                    try:
                        return json.loads(v)
                    except Exception:
                        return v
            return v
        verses = lit("verses") or []
        ld = lit("linked_data") or {}
        pl = wd = None
        for v in (ld.values() if isinstance(ld, dict) else []):
            u = str(v.get("url", "")) + " " + str(v.get("id", ""))
            if "pleiades.stoa.org/places/" in u:
                pl = re.search(r"places/(\d+)", u).group(1)
            elif re.fullmatch(r"Q\d+", str(v.get("id", ""))):
                wd = v["id"]
        osis, heb = [], []
        for v in verses:
            o = v.get("osis")
            if not o:
                continue
            osis.append(o)
            u = (v.get("usx") or "").split()
            heb.append(u[0] + " " + EH.get((u[0], u[1]), u[1]) if len(u) == 2 and u[0] in OT else "")
        gp = coords.get(d["id"])
        sites = gp["s"] if gp else []
        types = lit("types") or []
        out[d["id"]] = {"name": d.get("friendly_id"), "osis": osis, "heb": heb, "pl": pl, "wd": wd,
                        "g": (gp or {}).get("g", ""), "lxx": (gp or {}).get("v", []), "sites": sites,
                        "type": types[0] if isinstance(types, list) and types else ""}
    return out


WORLD_GROUPS = {k: i for i, (k, _, _) in enumerate(GROUPS)}


def read_world():
    """pipeline/inputs/world-places.tsv: the places made by hand for the texts beyond Pleiades and OpenBible
    (India, China, Arabia, Iran, the Punjab, the Latter-day Saint scriptures), and other names for some Pleiades places."""
    rows = []
    cols = None
    for line in open(HERE / "inputs" / "world-places.tsv", encoding="utf-8"):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        f = line.split("\t")
        if cols is None:
            cols = f
            continue
        r = dict(zip(cols, f + [""] * (len(cols) - len(f))))
        r["aliases"] = [a.strip() for a in r["aliases"].split("|") if a.strip()]
        rows.append(r)
    return rows


def is_cjk(s):
    return any("\u3400" <= c <= "\u9fff" or "\uf900" <= c <= "\ufaff" for c in s)


def near_match(b, places, cells):
    """A Pleiades place within ~15 km whose names include the Bible place's name."""
    lon, lat = b["sites"][0][0], b["sites"][0][1]
    want = {fold(re.sub(r"\s+\d+$", "", b["name"] or ""))} | {fold(g) for g in (b["g"] or "").split(" / ") if g}
    want.discard("")
    best = None
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for pid in cells.get((int(lat * 5) + i, int(lon * 5) + j), []):
                p = places[pid]
                dd = math.hypot(p["lat"] - lat, (p["lon"] - lon) * math.cos(math.radians(lat)))
                if dd > 0.15:
                    continue
                names = {fold(x) for x in p["t"].split("/")}
                for l, att, rom, more, *_ in p["names"]:
                    names |= {fold(x) for x in [att, rom] + more if x}
                if want & names and (best is None or dd < best[0]):
                    best = (dd, pid)
    return best[1] if best else None


def dated_names(p, label):
    """For labels that follow the time bar: [[from, to] ranges of the label's own name, [[from, to, romanized, Greek, Latin], ...]
    the dated ancient names]. 0 when the place has fewer than two different dated ancient names."""
    lab, anc, seen, keys = [], [], set(), set()
    lk = name_key(label)
    for lang, att, rom, more, y0, y1, nt in p["names"]:
        if y0 is None or y1 is None:
            continue
        ancient = (lang in ANCIENT or lang in ("", "heb", "cana")) and y0 <= 700
        if ancient and any(name_key(x) == lk for x in [att, rom] + more if x):   # modern names' dates say nothing about antiquity
            lab.append([y0, y1])
        r = rom or att
        # later Arabic names and fragmentary forms (al-Urdun, ar-Riḥā, Cortin[.]) are not what the time bar is for
        if ancient and nt in ("geographic", "") and readable(r):
            e = (y0, y1, r, att if lang == "grc" else "", (att or rom) if lang == "la" else "")
            if e not in seen:
                seen.add(e)
                anc.append(list(e))
                keys.add(name_key(r))
    return [lab, anc] if len(keys) >= 2 else 0


def readable(r):
    """A name to show on the map: not a later Arabic name (al-Urdun, ar-Riḥā), not a consonant-only transliteration
    (swnw, Y-r-d-n, ʿAzza), not a fragment (Cortin[.])."""
    low = unicodedata.normalize("NFD", r).lower()
    if re.match(r"(a[lrnsdtzš]|e[ls])-", low) or re.search(r"[\[\].?ꜣꜥʿʾ]|\b\w-\w-", r) or low.startswith("me\u0323 "):
        return False
    return bool(re.search(r"[aeiouyαεηιουω]", low))


def name_key(s):
    k = fold(s).replace(" ", "")
    for a, b in (("j", "i"), ("v", "u"), ("k", "c"), ("y", "i"), ("ae", "e"), ("ph", "f"), ("ou", "u")):
        k = k.replace(a, b)
    return k[:5]


def r4(x):
    return round(x, 4)


def importance(p):
    """Which places show first when zoomed out: more is known and said about them."""
    s = math.log1p(p["refs"]) * 2 + math.log1p(p["links"]) + math.log1p(len(p["names"])) * 1.5
    g = p["g"]
    if g == 1:
        s += 3   # regions and provinces carry their names at low zoom
    if p.get("bible"):
        s += 2 + math.log1p(len(p["bible"]["osis"]))
    if p.get("cites"):
        s += math.log1p(len(p["cites"]))
    if p["prec"] == "rough":
        s -= 1
    return round(s, 2)


def pick_names(p):
    """Greek, Latin and Hebrew display names, and the search keys."""
    gr_m = la_m = False
    gr = la = he = ""
    keys = {fold(p["t"])}
    parts = {fold(x) for x in p["t"].split("/")}
    for lang, att, rom, more, *_ in p["names"]:
        if lang == "grc" and att and (not gr or (fold(rom) in parts and not gr_m)):
            gr, gr_m = att, fold(rom) in parts
        if lang == "la" and (att or rom) and (not la or fold(att or rom) in parts and not la_m):
            la, la_m = att or rom, fold(att or rom) in parts
        if lang in ("hbo", "he") and att and not he:
            he = att
        for k in [att, rom] + more:
            if k:
                keys.add(fold(k))
    if not la_m and sum(1 for n in p["names"] if n[0] == "la") > 1:
        la = ""
    return gr, la, he, keys


def simplify_line(cs, tol):
    """Douglas-Peucker on [lon, lat] lists."""
    if len(cs) < 3:
        return cs
    def d(p, a, b):
        (x, y), (x1, y1), (x2, y2) = p, a, b
        dx, dy = x2 - x1, y2 - y1
        if dx == dy == 0:
            return math.hypot(x - x1, y - y1)
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
        return math.hypot(x - x1 - t * dx, y - y1 - t * dy)
    keep = [False] * len(cs)
    keep[0] = keep[-1] = True
    st = [(0, len(cs) - 1)]
    while st:
        i, j = st.pop()
        k, m = -1, tol
        for n in range(i + 1, j):
            dd = d(cs[n], cs[i], cs[j])
            if dd > m:
                k, m = n, dd
        if k >= 0:
            keep[k] = True
            st += [(i, k), (k, j)]
    return [[round(c[0], 3), round(c[1], 3)] for c, kk in zip(cs, keep) if kk]


def simplify_geom(g, tol):
    t, c = g["type"], g["coordinates"]
    if t == "LineString":
        return {"type": t, "coordinates": simplify_line(c, tol)}
    if t == "MultiLineString":
        return {"type": t, "coordinates": [simplify_line(l, tol) for l in c]}
    if t == "Polygon":
        return {"type": t, "coordinates": [r for r in (simplify_line(r, tol) for r in c) if len(r) >= 4]}
    if t == "MultiPolygon":
        return {"type": t, "coordinates": [[r for r in (simplify_line(r, tol) for r in poly) if len(r) >= 4] for poly in c]}
    return g


# AWMC overlays: file, title, the years it shows (for "match the year"), tolerance, the property that names a feature
LAYERS = [
    ("persian", "Persian Empire (c. 500 BC)", "political_shading/persian_extent/extent_of_the_persian_empire.geojson", -550, -331),
    ("alexander", "Alexander's empire (323 BC)", "political_shading/alexanders_empire/alexanders_empire.geojson", -330, -301),
    ("hasmonean", "Hasmonean kingdom", "political_shading/hasmonean/hasmonean_kingdom.geojson", -140, -64),
    ("rome60bc", "Roman Republic, 60 BC", "political_shading/roman_empire_bce_60/roman_empire_bce_60.geojson", -100, -31),
    ("herod", "Herod's kingdom", "political_shading/herod/herods_kingdom.geojson", -37, -4),
    ("senatorial", "Senatorial provinces (Augustus)", "political_shading/senatorial_province/roman_senatorial_provinces.geojson", -30, 50),
    ("rome117", "Roman Empire, AD 117", "political_shading/roman_empire_ce_117_extent/roman_empire_ce_117_extent.geojson", 51, 160),
    ("rome200", "Roman provinces, AD 200", "political_shading/roman_empire_ce_200_provinces/roman_empire_ce_200_provinces.geojson", 161, 284),
    ("diocletian", "Provinces after Diocletian", "political_shading/roman_empire_provinces post_diocletian/roman_empire_provinces post_diocletian.geojson", 285, 640),
]
LINES = [("roads", "Roman roads", "roads/roads.geojson"), ("aqueducts", "Aqueducts", "aqueducts/aqueducts.geojson"),
         ("canals", "Canals", "canals/canals.geojson"), ("walls", "Walls", "walls/walls.geojson")]


def feature_name(pr):
    for k in ("name", "Name", "NAME", "province", "Province", "PROVINCE", "label", "en_name", "Label", "provname", "Prov_name"):
        v = pr.get(k)
        if v and str(v).strip() and str(v).strip() not in ("0", "None"):
            return str(v).strip()
    return ""


def build_layers(src):
    A = src / "geodata" / "Cultural-Data"
    (OUT / "layers").mkdir(parents=True, exist_ok=True)
    index = []
    for key, title, rel, y0, y1 in LAYERS:
        p = A / rel
        if not p.exists():
            print("missing", p, file=sys.stderr)
            continue
        d = json.load(open(p, encoding="utf-8"))
        fs = [{"type": "Feature", "properties": {"n": feature_name(f.get("properties") or {})}, "geometry": simplify_geom(f["geometry"], 0.01)}
              for f in d["features"] if f.get("geometry")]
        json.dump({"type": "FeatureCollection", "features": fs}, open(OUT / "layers" / f"{key}.json", "w"), separators=(",", ":"))
        index.append({"id": key, "kind": "area", "title": title, "y0": y0, "y1": y1})
    for key, title, rel in LINES:
        p = A / rel
        if not p.exists():
            continue
        d = json.load(open(p, encoding="utf-8"))
        fs = []
        for f in d["features"]:
            if not f.get("geometry"):
                continue
            pr = f.get("properties") or {}
            fs.append({"type": "Feature", "properties": {"n": feature_name(pr), "m": 1 if str(pr.get("Major_or_M", "")) == "1" else 0},
                       "geometry": simplify_geom(f["geometry"], 0.003)})
        json.dump({"type": "FeatureCollection", "features": fs}, open(OUT / "layers" / f"{key}.json", "w"), separators=(",", ":"))
        index.append({"id": key, "kind": "line", "title": title})
    return index


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "corpora"))
    a = ap.parse_args()
    src = Path(a.src)
    OUT.mkdir(parents=True, exist_ok=True)

    places, cites, wikidata, conns = build_pleiades(src)
    bible = build_bible(src)
    print(f"Pleiades places in the area: {len(places)}; with text citations: {len(cites)}; Bible places: {len(bible)}")

    # join Bible places to Pleiades
    index_cells = defaultdict(list)
    for pid, p in places.items():
        index_cells[(int(p["lat"] * 5), int(p["lon"] * 5))].append(pid)
    joined = 0
    extra = []
    for oid, b in bible.items():
        pid = b["pl"] if b["pl"] in places else wikidata.get(b["wd"] or "")
        if pid and pid in places:
            p = places[pid]
            if not p.get("bible") or len(b["osis"]) > len(p["bible"]["osis"]):
                p["bible"] = dict(b, ob=oid)
            joined += 1
        elif b["sites"] and near_match(b, places, index_cells):
            pid = near_match(b, places, index_cells)
            p = places[pid]
            if not p.get("bible") or len(b["osis"]) > len(p["bible"]["osis"]):
                p["bible"] = dict(b, ob=oid)
            joined += 1
        elif b["sites"]:
            lon, lat = b["sites"][0][0], b["sites"][0][1]
            if not (BBOX[0] <= lon <= BBOX[2] and BBOX[1] <= lat <= BBOX[3]):
                continue
            t = b["type"]
            extra.append({"id": "ob:" + oid, "t": b["name"], "lat": lat, "lon": lon, "desc": "", "prec": "precise" if b["sites"][0][2] >= 500 else "rough",
                          "types": [t.replace("mountain range", "mountain").replace("body of water", "water-open")], "names": [], "y0": None, "y1": None,
                          "refs": 0, "links": 0, "bible": dict(b, ob=oid), "alt": [[s[0], s[1], s[3]] for s in b["sites"][1:4]]})
    print(f"Bible places joined to Pleiades: {joined}; Bible-only places: {len(extra)}")

    # the hand-made places: new points, or more names (and a note) for a Pleiades or OpenBible place
    byid = {p["id"]: p for p in list(places.values()) + extra}
    world = 0
    for w in read_world():
        if w["same"]:
            sid = w["same"].lstrip("!")
            p = byid.get(sid) or byid.get("ob:" + sid)
            if p is None:
                print(f"  world-places: {w['id']} -> {w['same']} not found", file=sys.stderr)
                continue
            p.setdefault("walias", []).extend([w["name"]] + w["aliases"])
            p["wnote"] = w["note"]
            if w["same"].startswith("!"):
                p["wname"] = w["name"]
            continue
        p = {"id": w["id"], "t": w["name"], "lat": float(w["lat"]), "lon": float(w["lon"]), "desc": w["note"],
             "prec": w["prec"] or "precise", "types": [w["group"]], "names": [], "y0": year(w["from"]), "y1": year(w["to"]),
             "refs": 0, "links": 0, "walias": w["aliases"], "gfix": WORLD_GROUPS[w["group"]], "region": w["region"]}
        extra.append(p)
        byid[p["id"]] = p
        world += 1
    print(f"Hand-made places: {world}")

    rows, details = [], defaultdict(dict)
    bidx, tidx, obidx = defaultdict(list), defaultdict(lambda: defaultdict(list)), {}
    allp = list(places.values()) + extra
    for p in allp:
        if p["types"] and all(t in SKIP_TYPES or t == "unlocated" for t in p["types"]) and not p.get("bible") and p["id"] not in cites:
            continue
        g = OTHER
        for t in p["types"]:
            if t in GROUP_OF:
                g = min(g, GROUP_OF[t])
        if g == OTHER and p.get("bible") and p["bible"]["type"] in ("settlement", "city"):
            g = 0
        if "gfix" in p:
            g = p["gfix"]
        p["g"] = g
        # Paus. 1.1.1 (Attica) is used in Pleiades as a stand-in citation for many places outside Attica: keep it only in Attica
        attica = 37.5 <= p["lat"] <= 38.5 and 23.2 <= p["lon"] <= 24.2
        p["cites"] = [c for c in cites.get(p["id"], []) if attica or c[:2] != ["tlg0525.tlg001", "1.1.1"]]
        gr, la, he, keys = pick_names(p)
        b = p.get("bible")
        if b:
            keys.add(fold(b["name"]))
            if b["g"]:
                gr = gr or b["g"].split(" / ")[0]
                keys.add(fold(b["g"]))
        for a in p.get("walias", []):
            keys.add(fold(a))
        keys.discard("")
        keys.discard(fold(p["t"]))
        flags = (1 if b else 0) | (2 if p["cites"] else 0)
        y0 = p["y0"] if p["y0"] is not None else ""
        y1 = p["y1"] if p["y1"] is not None else ""
        en = b["name"] if b else ""
        if not en:
            ens = [rom or att for l, att, rom, *_ in p["names"] if l == "en" and (rom or att)]
            en = ens[0] if ens else p["t"].split("/")[0].strip()
        en = re.sub(r"\s+\d+$", "", en)
        if p["id"].startswith("w:"):
            en = p["t"]
        en = p.get("wname") or en
        dn = dated_names(p, en) if p["names"] and len(p["names"][0]) > 4 else 0
        rank = importance(p) if "gfix" not in p else round(4 + math.log1p(len(p["walias"])) * 1.5 + (3 if g == 1 else 0) - (1 if p["prec"] == "rough" else 0), 2)
        rows.append([p["id"], en, r4(p["lat"]), r4(p["lon"]), g, rank, y0, y1, flags, gr, la, he, "|".join(sorted(keys))[:400], dn])
        shard = shard_of(p["id"])
        det = {"t": p["t"], "d": p["desc"][:1200], "ty": p["types"], "pr": p["prec"],
               "n": [[l, att, rom] for l, att, rom, *_ in p["names"] if (att or rom)][:40]}
        if p["cites"]:
            seen, cl = set(), []
            for c in p["cites"]:
                k = (c[0], c[1])
                if k not in seen:
                    seen.add(k)
                    cl.append(c)
            det["c"] = cl[:80]
        for c in p["cites"]:
            parts = c[1].split(".")
            k = ".".join(parts[:-1]) if len(parts) > 1 else parts[0]
            if p["id"] not in tidx[c[0]][k]:
                tidx[c[0]][k].append(p["id"])
        if b:
            obidx[b["ob"]] = p["id"]
            for o in b["osis"]:
                k = o.rsplit(".", 1)[0]
                if p["id"] not in bidx[k]:
                    bidx[k].append(p["id"])
            det["b"] = {"ob": b["ob"], "name": b["name"], "osis": b["osis"][:300], "heb": b["heb"][:300], "g": b["g"]}
        if p.get("alt"):
            det["alt"] = p["alt"]
        if p.get("wnote") and p["wnote"] not in det["d"]:
            det["w"] = p["wnote"]
        if p["id"].startswith("w:"):
            det["src"] = "w"
            det["n"] = [["zh" if is_cjk(a) else "", a, ""] for a in p["walias"]][:40]
        if conns.get(p["id"]):
            det["k"] = conns[p["id"]][:30]
        details[shard][p["id"]] = det
    rows.sort(key=lambda r: -r[5])
    meta = {
        "groups": [[k, t] for k, t, _ in GROUPS],
        "cols": ["id", "title", "lat", "lon", "group", "rank", "from", "to", "flags", "greek", "latin", "hebrew", "keys", "dated names"],
        "src": "Pleiades (CC BY 3.0), pleiades.stoa.org; OpenBible.info Bible Geocoding (CC BY 4.0)",
        "p": rows,
    }
    json.dump(meta, open(OUT / "places.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    (OUT / "d").mkdir(exist_ok=True)
    for s, dd in details.items():
        json.dump(dd, open(OUT / "d" / f"{s}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"b": bidx, "t": tidx, "ob": obidx}, open(OUT / "refs.json", "w", encoding="utf-8"), separators=(",", ":"))
    layers = build_layers(src)
    json.dump({"layers": layers}, open(OUT / "layers.json", "w"), indent=1)
    print(f"Wrote {len(rows)} places, {len(layers)} layers")


def shard_of(pid):
    h = 0
    for ch in pid:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % 64


if __name__ == "__main__":
    main()
