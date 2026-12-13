#!/usr/bin/env python3
"""
Dictionary articles for the place sheet: what a reference book says about the place tapped.

  python3 pipeline/articles.py --src corpora        (after build.py: it reads app/data/places.json and d/)
      corpora/AquiferOpenBibleDictionary  https://github.com/BibleAquifer/AquiferOpenBibleDictionary  (CC BY-SA 4.0)
            the Tyndale Open Bible Dictionary (© 2023 Tyndale House Publishers), as adapted by Mission Mutual
      corpora/ACAI                        https://github.com/BibleAquifer/ACAI  (CC BY-SA 4.0)
            Aquifer's Bible places: each one's dictionary article(s), OpenBible and Pleiades ids, location, verses
      corpora/canonical-pdlrefwk          https://github.com/PerseusDL/canonical-pdlrefwk  (CC BY-SA 4.0)
            William Smith, Dictionary of Greek and Roman Geography (1854), from the Perseus Digital Library
      corpora/pleiades.datasets           Pleiades' own "see further" links to Smith's entries

Writes app/data/a/NN.json (same 64 shards as d/): place id -> {"t": Tyndale article, "s": [Smith articles]},
each article {"h": headword, "x": HTML, "id": its id in the source}.

A Tyndale article goes to a place through ACAI (its OpenBible or Pleiades id, else its name and location).
A Smith entry goes to a place when Pleiades links them, else by name: one of the place's names is the headword
(Latin or Greek), and where several places share the name, the regions named at the start of the entry
("a town of Phocis") and the kind of place ("town", "river") pick one; ties are left out.
Bible references become verse links (English numbering, with the Hebrew for ANE Reader); Greek authors' references
open in Greek Reader, Latin ones on Perseus.
"""
import argparse, glob, html, json, math, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "app" / "data"
MAXLEN = 24000          # longer Smith entries (GRAECIA, ROMA ...) stop there, with a link to the rest on Perseus

OSIS = ("Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa "
        "Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor "
        "2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev").split()
USFM = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN "
        "HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL").split()

# Smith's abbreviations -> Greek works (Greek Reader) or Latin ones (Perseus)
GREEK = {"Hdt.": "tlg0016.tlg001", "Paus.": "tlg0525.tlg001", "Diod.": "tlg0060.tlg001", "Thuc.": "tlg0003.tlg001",
         "Plb.": "tlg0543.tlg001", "D. C.": "tlg0385.tlg001", "Hom. Il.": "tlg0012.tlg001", "Hom. Od.": "tlg0012.tlg002",
         "Dionys. A. R.": "tlg0081.tlg001", "Xen. Hell.": "tlg0032.tlg001", "Xen. Anab.": "tlg0032.tlg006",
         "App. BC": "tlg0551.tlg017", "J. AJ": "tlg0526.tlg001", "J. BJ": "tlg0526.tlg004", "Arr. An.": "tlg0074.tlg001",
         "Arr. Ind.": "tlg0074.tlg002", "Ptol.": "tlg0363.tlg007", "Ath.": "tlg0008.tlg001", "Apollod.": "tlg0548.tlg001",
         "Strab.": "tlg0099.tlg001", "D. L.": "tlg0004.tlg001", "Xen. Cyr.": "tlg0032.tlg007"}
LATIN = {"Plin. Nat.": "phi0978.phi001", "Liv.": "phi0914.phi001", "Tac. Ann.": "phi1351.phi005",
         "Tac. Hist.": "phi1351.phi004", "Caes. Gal.": "phi0448.phi001", "Caes. Civ.": "phi0448.phi002",
         "Verg. A.": "phi0690.phi003", "Verg. G.": "phi0690.phi002", "Amm.": "stoa0023.stoa001",
         "Ov. Met.": "phi0959.phi006", "Ov. Fast.": "phi0959.phi007", "Hor. Carm.": "phi0893.phi001",
         "Luc.": "phi0917.phi001", "Sil. Ital.": "phi1345.phi001", "Vell.": "phi1044.phi001", "Flor.": "phi1242.phi001",
         "Curt.": "phi0860.phi001", "Suet. Aug.": "phi1348.abo012", "Juv.": "phi1276.phi001", "Mart.": "phi1294.phi002",
         "Cic. Ver.": "phi0474.phi005", "Sal. Jug.": "phi0631.phi002", "Vitr.": "phi1056.phi001", "Plin. Ep.": "phi1318.phi001"}
WORKNAME = {"tlg0016.tlg001": "Herodotus", "tlg0525.tlg001": "Pausanias", "tlg0060.tlg001": "Diodorus", "tlg0003.tlg001": "Thucydides",
            "tlg0543.tlg001": "Polybius", "tlg0385.tlg001": "Cassius Dio", "tlg0012.tlg001": "Iliad", "tlg0012.tlg002": "Odyssey",
            "tlg0081.tlg001": "Dionysius, Roman Antiquities", "tlg0032.tlg001": "Xenophon, Hellenica", "tlg0032.tlg006": "Xenophon, Anabasis",
            "tlg0551.tlg017": "Appian, Civil Wars", "tlg0526.tlg001": "Josephus, Antiquities", "tlg0526.tlg004": "Josephus, Jewish War",
            "tlg0074.tlg001": "Arrian, Anabasis", "tlg0074.tlg002": "Arrian, Indica", "tlg0363.tlg007": "Ptolemy, Geography",
            "tlg0008.tlg001": "Athenaeus", "tlg0548.tlg001": "Apollodorus", "tlg0099.tlg001": "Strabo", "tlg0004.tlg001": "Diogenes Laertius",
            "tlg0032.tlg007": "Xenophon, Cyropaedia"}

KIND = [  # words at the start of a Smith entry -> the map's groups (build.py GROUPS)
    (0, r"\b(town|city|cities|towns|village|colony|port|capital|station|fortress|polis|municipium|colonia)\b"),
    (1, r"\b(people|tribe|district|province|country|region|territory|nation|peoples|inhabitants)\b"),
    (2, r"\b(river|lake|bay|gulf|sea|spring|fountain|stream|marsh|strait|tributary)\b"),
    (3, r"\b(mountain|mount|island|promontory|cape|range|isle|islands|plain|valley|pass|peninsula|hill)\b"),
    (4, r"\b(temple|sanctuary|oracle|shrine)\b"),
]


GENERIC = {"roman", "romae", "grec", "greec", "greci", "itine", "strab", "plini", "ptole", "steph", "pause", "liv"}
OK_KIND = {0: {0, 4, 5, 6}, 1: {1}, 2: {2}, 3: {3}, 4: {4, 6, 0}}


def fold(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower().replace("ς", "σ")
    return re.sub(r"\s+", " ", re.sub(r"[^\w ]+", " ", s)).strip()


def stem(w):
    """Region words compared loosely: Aegyptus / Egypt, Phrygia / Frygia, Cilicia / Kilikia."""
    for a, b in (("ae", "e"), ("oe", "e"), ("k", "c"), ("y", "i"), ("ph", "f"), ("ch", "c"), ("th", "t")):
        w = w.replace(a, b)
    return w[:5]


def km(a, b):
    return 111 * math.hypot(a[0] - b[0], (a[1] - b[1]) * math.cos(math.radians(a[0])))


# ---------- beta code (Perseus' Greek) ----------
BL = dict(zip("abgdezhqiklmncoprstufxyw", "αβγδεζηθικλμνξοπρστυφχψω"))
BM = {")": "̓", "(": "̔", "/": "́", "\\": "̀", "=": "͂", "|": "ͅ", "+": "̈"}


def beta(b):
    out, i = [], 0
    b = b.replace("&apos;", "'")
    while i < len(b):
        c = b[i]
        if c == "*":                                       # capital: *)/a -> Ἄ
            m = re.match(r"\*([)(/\\=|+]*)([a-z])", b[i:])
            if m:
                out.append(BL.get(m.group(2), m.group(2)).upper() + "".join(BM[x] for x in m.group(1)))
                i += len(m.group(0)); continue
            i += 1; continue
        if c in BL: out.append(BL[c])
        elif c in BM: out.append(BM[c])
        elif c == "'": out.append("’")
        else: out.append(c)
        i += 1
    s = "".join(out)
    s = re.sub(r"σ(?=$|[^\ẁ-ͯ])", "ς", s)
    return unicodedata.normalize("NFC", s)


# ---------- the app's places ----------
def load_places():
    P = json.load(open(OUT / "places.json", encoding="utf-8"))
    rows = P["p"]
    det = {}
    for f in (OUT / "d").glob("*.json"):
        det.update(json.load(open(f, encoding="utf-8")))
    return rows, det


def shard_of(pid):
    h = 0
    for ch in pid:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % 64


# ---------- Tyndale (Aquifer Open Bible Dictionary) ----------
def eng_heb():
    M = {}
    for line in open(HERE / "inputs" / "eng_heb.tsv", encoding="utf-8"):
        if line.startswith("#") or "\t" not in line: continue
        b, e, h = line.rstrip("\n").split("\t"); M[(b, e)] = h
    return M


def tyndale(src, rows, det, byid):
    EH = eng_heb()
    arts = {}
    for f in sorted(glob.glob(str(src / "AquiferOpenBibleDictionary" / "eng" / "json" / "*.content.json"))):
        for x in json.load(open(f, encoding="utf-8")):
            arts[str(x["content_id"])] = x
    ob = {}                                                # OpenBible id -> place
    for pid, d in det.items():
        if d.get("b"): ob[d["b"]["ob"]] = pid
    for r in rows:
        if r[0].startswith("ob:"): ob.setdefault(r[0][3:], r[0])
    keys = defaultdict(list)                               # folded name -> places
    for r in rows:
        for k in set(r[12].split("|")) | {fold(r[1])}:
            if k: keys[k].append(r)

    def place_of(e):
        alt = e.get("alternate_sources") or {}
        for o in alt.get("obi") or []:
            if o in ob: return ob[o], "openbible"
        for u in alt.get("pleiades") or []:
            m = re.search(r"(\d+)", str(u))
            if m and m.group(1) in byid: return m.group(1), "pleiades"
        g = e.get("geocoordinates")
        loc = None
        if isinstance(g, dict): g = list(g.values()) if all(isinstance(v, dict) for v in g.values()) else [g]
        for x in g or []:
            try:
                loc = (float(x.get("latitude", x.get("lat"))), float(x.get("longitude", x.get("lon")))); break
            except (TypeError, ValueError, AttributeError):
                pass
        if not loc: return None, None
        eng = (e.get("localizations") or {}).get("eng") or {}
        pref = fold(re.sub(r"\s*\(.*\)$", "", eng.get("preferred_label", "")))
        names = {pref} | {fold(re.sub(r"\s*\(.*\)$", "", n)) for n in eng.get("alternate_labels") or []}
        best = None
        for n in names:
            for r in keys.get(n, []):
                dd = km(loc, (r[2], r[3]))
                k = (n != pref, r[0].startswith("ob:"), dd)        # its own name, a Pleiades place, the nearest
                if dd < 25 and (best is None or k < best[0]): best = (k, r[0])
        return (best[1], "name") if best else (None, None)

    def verse(num):
        num = str(num)
        if len(num) < 7: return None
        b, c, v = int(num[:-6]), int(num[-6:-3]), int(num[-3:])
        if not 1 <= b <= 66: return None
        heb = ""
        if b <= 39:
            u = USFM[b - 1]; heb = u + " " + EH.get((u, f"{c}:{v}"), f"{c}:{v}")
        return f"{OSIS[b - 1]}.{c}.{v}", heb

    out, how, art_place = {}, defaultdict(int), {}
    for f in sorted(glob.glob(str(src / "ACAI" / "places" / "json" / "*.json"))):
        e = json.load(open(f, encoding="utf-8"))
        cands = []
        for s in (e.get("alternate_sources") or {}).get("aquifer", []):
            cid, title, res = (s.split("|") + ["", ""])[:3]
            if res.startswith("Tyndale") and cid in arts: cands.append(cid)
        if not cands: continue
        label = re.sub(r"\s*\(.*\)$", "", ((e.get("localizations") or {}).get("eng") or {}).get("preferred_label") or "")
        def rank(cid):
            t = arts[cid]["title"]; base = re.sub(r"\s*\(.*\)$", "", t).lower()
            return (base == label.lower() and "(Place)" in t, t.lower() == label.lower(), base == label.lower(), "(Person)" not in t)
        cid = max(cands, key=rank)
        pid, by = place_of(e)
        if not pid: continue
        out.setdefault(pid, []).append((cid, label, by))

    for pid, cs in list(out.items()):                       # Jerusalem: "Jerusalem", not "Ariel"
        r = byid[pid]; want = {fold(r[1]), fold(re.sub(r"\s*\d+$", "", ((det.get(pid) or {}).get("b") or {}).get("name") or ""))}
        cs.sort(key=lambda c: (fold(c[1]) not in want, fold(re.sub(r"\s*\(.*\)$", "", arts[c[0]]["title"])) not in want, c[2] == "name"))
        out[pid] = cs[0][0]; how[cs[0][2]] += 1
        for c in cs: art_place.setdefault(c[0], pid)

    def render(cid):
        x = arts[cid]; h = x["content"]
        h = re.sub(r"<h1>.*?</h1>", "", h, count=1, flags=re.S)
        def bible(m):
            v = verse(m.group(1)); t = m.group(2)
            if not v: return t
            return f'<a href="#" data-osis="{v[0]}"' + (f' data-heb="{v[1]}"' if v[1] else "") + f">{t}</a>"
        def other(m):
            p = art_place.get(m.group(1)); t = m.group(2)
            return f'<a href="#" data-go="{html.escape(p)}">{t}</a>' if p else t
        h = re.sub(r'<data class="bible-ref" data-start-ref="(\d+)"[^>]*>(.*?)</data>', bible, h, flags=re.S)
        h = re.sub(r'<data class="resource-ref" data-content-id="(\d+)"[^>]*>(.*?)</data>', other, h, flags=re.S)
        h = re.sub(r"<data[^>]*>(.*?)</data>", r"\1", h, flags=re.S)
        h = re.sub(r"<a (?!href=\"#\" data-)[^>]*>(.*?)</a>", r"\1", h, flags=re.S)
        h = re.sub(r"<(/?)h[1-6]>", r"<\1h4>", h)
        return {"h": x["title"], "id": cid, "x": h}

    for pid in [p for p in out if p.startswith("ob:")]:     # a Bible place not joined to Pleiades: the Pleiades one there too
        r = byid[pid]
        for q in keys.get(fold(re.sub(r"\s*\d+$", "", r[1])), []):
            if not q[0].startswith("ob:") and q[0] not in out and km((r[2], r[3]), (q[2], q[3])) < 5:
                out[q[0]] = out[pid]; how["beside"] += 1
    print(f"Tyndale: {len(out)} places with an article ({dict(how)})", file=sys.stderr)
    return {pid: render(cid) for pid, cid in out.items()}


# ---------- Smith, Dictionary of Greek and Roman Geography ----------
ENT = {"amp", "lt", "gt", "quot", "apos"}


def smith_entries(src):
    f = src / "canonical-pdlrefwk" / "data" / "viaf88890045" / "002" / "viaf88890045.002.xml"
    s = f.read_text(encoding="utf-8")
    s = re.sub(r"&acute;|&grave;|&breve;|&macr;", "", s)
    s = re.sub(r"&(\w+);", lambda m: m.group(0) if m.group(1) in ENT else html.escape(html.unescape(m.group(0)), quote=False), s)
    root = etree.fromstring(s.encode("utf-8"), etree.XMLParser(recover=True, huge_tree=True))
    ns = "{http://www.tei-c.org/ns/1.0}"
    X = "{http://www.w3.org/XML/1998/namespace}"
    out = []
    for ent in root.iter(ns + "div"):
        if ent.get("type") != "entry": continue
        eid = ent.get(X + "id") or ""
        head = re.sub(r"\s+", " ", "".join((ent.find(ns + "head").itertext())) if ent.find(ns + "head") is not None else "").strip()
        subs = [d for d in ent if d.tag == ns + "div" and d.get("type") == "subentry"
                and re.match(r"^\s*\d+\.?\s*$", "".join(d.find(ns + "head").itertext()) if d.find(ns + "head") is not None else "")]
        intro = [c for c in ent if c.tag == ns + "p"]
        own = re.sub(r"\s+", " ", " ".join("".join(c.itertext()) for c in intro)).strip()
        slen = [len("".join(d.itertext())) for d in subs]
        if subs and len(own) > len(head) + 40 and (len(own) > 1200 or max(slen) > 4000):
            subs = []                                      # numbered sections of one place (BABYLON), not places
        if subs:
            for k, sd in enumerate(subs, 1):
                out.append({"id": sd.get(X + "id") or f"{eid}-{k}", "entry": eid, "head": f"{head.rstrip('.')} ({k})",
                            "base": head, "els": [c for c in sd if c.tag != ns + "head"], "intro": intro})
        else:
            out.append({"id": eid, "entry": eid, "head": head, "base": head, "els": [c for c in ent if c.tag != ns + "head"], "intro": []})
    for e in out:                                          # its names: ALEXANDREIA, ALEXANDRIA, or ALEXANDREA (Ἀλεξάνδρεια)
        ps = [c for c in e["intro"] + e["els"] if c.tag == ns + "p"][:2]
        e["names"] = set()
        for p in ps:
            for lb in p.iter(ns + "label"):
                t = "".join(lb.itertext()).strip(" ,.:;")
                t = beta(t) if lb.get(X + "lang") == "greek" else t
                if 2 < len(t) < 40: e["names"].add(fold(t))
    return out, ns


def smith_html(els, ns, link):
    """TEI -> the app's HTML: Greek from beta code, references as links, figures and notes left out."""
    def inner(el):
        return "".join(node(c) for c in el) if len(el) else ""

    def text(t):
        return html.escape(t or "", quote=False)

    def node(el):
        tag = el.tag.replace(ns, "") if isinstance(el.tag, str) else ""
        tail = text(el.tail)
        lang = el.get("{http://www.w3.org/XML/1998/namespace}lang")
        if tag in ("pb", "figure", "note", "table", "milestone", "lb"):
            return (" " if tag == "lb" else "") + tail
        if lang == "greek":
            g = beta("".join(el.itertext()))
            return f'<span lang="grc">{html.escape(g, quote=False)}</span>' + tail
        body = text(el.text) + inner(el)
        if tag == "bibl":
            return link(el.get("n") or "", body) + tail
        if tag == "title": return f"<i>{body}</i>" + tail
        if tag == "hi" and el.get("rend") == "smallcaps": return body.upper() + tail
        if tag == "hi" or tag == "emph": return f"<i>{body}</i>" + tail
        if tag == "p": return f"<p>{body}</p>"
        if tag == "l": return body + "<br>" + tail
        if tag in ("quote", "q", "cit"): return body + tail
        if tag == "list": return "<ul>" + inner(el) + "</ul>" + tail
        if tag == "item": return f"<li>{body}</li>"
        if tag == "head": return f"<h4>{body}</h4>"
        if tag == "div": return text(el.text) + inner(el) + tail
        return body + tail

    h = "".join(node(e) for e in els)
    h = re.sub(r"[ \t\r\n]+", " ", h)
    h = re.sub(r"<p>\s*</p>", "", h).replace(" </p>", "</p>").replace("<p> ", "<p>")
    return h.strip()


def bibl_link(n, body):
    m = re.match(r"(.+?)\s+(\d[\d.]*)$", n)
    if not m: return body
    au, r = m.group(1), m.group(2).rstrip(".")
    if au in GREEK:
        w = GREEK[au]; lbl = WORKNAME.get(w, au) + " " + r
        u = f"greekreader://cite?w={w}&r={r}&l=" + re.sub(r" ", "%20", lbl)
        return f'<a href="#" data-app="Greek Reader" data-u="{html.escape(u)}">{body}</a>'
    if au in LATIN:
        u = f"https://scaife.perseus.org/reader/urn:cts:latinLit:{LATIN[au]}.perseus-lat2:{r}/"
        return f'<a href="{html.escape(u)}" target="_blank" rel="noopener">{body}</a>'
    return body


def smith(src, rows, det, byid):
    ents, ns = smith_entries(src)
    # Pleiades' own links: place -> Smith entry
    plink = defaultdict(set)                               # entry id -> places
    for f in glob.glob(str(src / "pleiades.datasets" / "data" / "json" / "**" / "*.json"), recursive=True):
        s = open(f, encoding="utf-8").read()
        if "1999.04.0064" not in s: continue
        d = json.loads(s)
        if d["id"] not in byid: continue
        for r in d.get("references") or []:
            m = re.search(r"1999\.04\.0064:entry=([\w-]+)", r.get("accessURI") or "")
            if m and r.get("type") == "seeFurther": plink[m.group(1)].add(d["id"])

    keys = defaultdict(list)
    for r in rows:
        if r[0].startswith("ob:"): continue
        for k in set(r[12].split("|")) | {fold(r[1]), fold(r[9]), fold(r[10])}:
            if k: keys[k].append(r)
    regions = [r for r in rows if r[4] == 1 and not r[0].startswith("ob:")]
    cell = defaultdict(list)
    for r in regions: cell[(int(r[2]), int(r[3]))].append(r)

    def region_words(r, radius=130):
        ws = set()
        for i in range(-3, 4):
            for j in range(-3, 4):
                for q in cell.get((int(r[2]) + i, int(r[3]) + j), []):
                    if km((r[2], r[3]), (q[2], q[3])) < radius:
                        for k in q[12].split("|") + [fold(q[1])]:
                            for w in k.split():
                                if len(w) > 3: ws.add(stem(w))
        for c in (det.get(r[0]) or {}).get("k") or []:     # the places it is connected to (often "in Phocis")
            q = byid.get(c[1])
            if q:
                for w in fold(q[1]).split():
                    if len(w) > 3: ws.add(stem(w))
        return ws

    byhead = defaultdict(list)                             # "ARMORICA" -> entries
    for e in ents: byhead[fold(e["base"])].append(e)

    def resolve(e, depth=0):
        """A cross-reference ("AREMORICA [ARMORICA.]", "In Pontus. [SEBASTIA]") -> the entry it points to."""
        t = re.sub(r"<[^>]+>", " ", smith_html(e["els"], ns, lambda n, b: b))
        m = re.search(r"\[([A-Z][A-Z ,.']*?)\.?\]", t)
        if not m or len(re.sub(r"\[.*?\]", "", t).strip()) > len(e["base"]) + 40 or depth > 2: return e
        for x in byhead.get(fold(m.group(1).split(",")[0]), []):
            if x is not e: return resolve(x, depth + 1)
        return e

    out, how = defaultdict(list), defaultdict(int)
    taken = set()
    for e0 in ents:
        e = resolve(e0)
        cand = []
        for x in {id(e0): e0, id(e): e}.values():
            for pid in set(plink.get(x["id"], ())) | (plink.get(x["entry"], set()) if x["id"] == x["entry"] else set()):
                if byid[pid] not in cand: cand.append(byid[pid])
        first = smith_html(e["els"][:2], ns, lambda n, b: b)
        plain = re.sub(r"<[^>]+>", " ", first)[:500]
        if cand and len(cand) == 1:
            r, by, best = cand[0], "pleiades", 100
        else:
            names = {fold(re.sub(r"\s*\(\d+\)$", "", x["base"])) for x in (e0, e)} | e0["names"] | e["names"]
            for g in re.findall(r'<span lang="grc">([^<]+)</span>', smith_html(e["intro"] + e["els"][:1], ns, lambda n, b: b))[:2]:
                names.add(fold(g))
            names = {n for n in names if len(n) > 2}
            cs = {}
            for n in names:
                for q in keys.get(n, []): cs[q[0]] = q
            if not cs: continue
            pool = list(cs.values())
            if cand: pool = [q for q in pool if q[0] in {c[0] for c in cand}] or cand
            words = {stem(fold(w)) for w in re.findall(r"\b[A-Z][a-z]{3,}", plain)} - GENERIC - {stem(w) for n in names for w in n.split()}
            main = lambda q: bool(names & {fold(q[1]), fold(q[9]), fold(q[10]), fold(re.sub(r"\s*\(.*\)$", "", q[1]))})
            kind = None
            low = re.sub(r"^[^(]{0,80}\([^)]{0,600}\)", "", plain.strip()).lower()[:250]   # after "TYRUS (Τύρος, Hdt. ...)"
            pos = [(m.start(), g) for g, rx in KIND for m in [re.search(rx, low)] if m]
            if pos: kind = min(pos)[1]
            def score(q):
                s = len(words & region_words(q))
                if kind is not None and q[4] == kind: s += 2
                return s + min(q[5], 20) / 40            # a little for the better known place
            sc = sorted(((score(q), q) for q in pool), key=lambda t: -t[0])
            if len(sc) > 1 and sc[0][0] - sc[1][0] < 0.3 and km(sc[0][1][2:4], sc[1][1][2:4]) > 15: continue   # can't tell which
            if sc[0][0] < 1 and len(sc) > 1: continue
            if kind is not None and sc[0][1][4] not in OK_KIND[kind]: continue
            reg = len(words & region_words(sc[0][1]))
            if not cand and (reg < 1 and (kind is None or not main(sc[0][1]))): continue   # nothing says it is this one
            if not cand and not main(sc[0][1]) and reg < 2: continue                         # an old name of another place
            r, by, best = sc[0][1], "name", sc[0][0]
        if (r[0], e["id"]) in taken: continue
        taken.add((r[0], e["id"]))
        body = smith_html(e["els"], ns, bibl_link)
        if len(body) > MAXLEN:
            cut = body.rfind("</p>", 0, MAXLEN)
            body = body[:cut + 4 if cut > 0 else MAXLEN] + '<p class="small">The rest of this entry is on Perseus (below).</p>'
        out[r[0]].append({"h": e["head"], "id": e["entry"], "x": body, "_s": best, "_b": fold(e["base"])})
        how[by] += 1
    print(f"Smith: {len(ents)} entries, {sum(how.values())} placed ({dict(how)}), on {len(out)} places", file=sys.stderr)
    for pid, es in out.items():                            # one entry a name (Athens: not the Athenae of Boeotia), best first
        keep = {}
        for x in sorted(es, key=lambda x: -x["_s"]):
            keep.setdefault(x["_b"], x)
        out[pid] = [{k: v for k, v in x.items() if not k.startswith("_")} for x in sorted(keep.values(), key=lambda x: -x["_s"])][:3]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=str(ROOT / "corpora"))
    a = ap.parse_args()
    src = Path(a.src)
    rows, det = load_places()
    byid = {r[0]: r for r in rows}
    T = tyndale(src, rows, det, byid)
    S = smith(src, rows, det, byid)
    shards = defaultdict(dict)
    for pid in set(T) | set(S):
        o = {}
        if pid in T: o["t"] = T[pid]
        if pid in S: o["s"] = S[pid]
        shards[shard_of(pid)][pid] = o
    D = OUT / "a"; D.mkdir(exist_ok=True)
    for old in D.glob("*.json"): old.unlink()
    for n in range(64):
        (D / f"{n}.json").write_text(json.dumps(shards.get(n, {}), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    sz = sum(p.stat().st_size for p in D.glob("*.json")) // 1024
    print(f"Wrote articles for {len(set(T) | set(S))} places ({sz} KB)")


if __name__ == "__main__":
    main()
