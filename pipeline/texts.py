#!/usr/bin/env python3
"""
The places in every text of the Ancient Texts app (davidhansonc/ancient-texts), for its "Places on the map" links
(ancientmaps://open?w=<work key>&b=<book>&r=<passage>) and for the "In Ancient Texts" list on a place's sheet.

  python3 pipeline/texts.py --packs corpora/packs        (after build.py; pipeline/fetch_packs.sh downloads the packs)

Reads
  the four library packs the app downloads: ane.db (Ancient Near East), greek-pack.db, latin-pack.db, wrr.db (World religions)
  app/data/places.json              the map's places (build.py), with their names
  pipeline/inputs/world-places.tsv  the places made by hand, and which texts each name is matched in

How a passage gets its places
  * Names in the English translation (and in the Chinese of the Chinese classics and Agamas), matched against the
    names of the map's places: whole words, starting with a capital letter, longest name first. Which places can match
    depends on the collection: the Greek, Latin, Near Eastern, Jewish and Coptic texts match the places of Pleiades
    and OpenBible that are much written about; the Buddhist, Hindu, Sikh, Chinese, Zoroastrian and Latter-day Saint texts
    match only the places made for them by hand; the Qur'an and hadith both. A name several places share goes to the
    one nearest the work's other places, or else to the best known.
  * Pleiades' citations of Greek and Latin passages (build.py) are added as they are.
  * Where a text was found or written: the provenience of each cuneiform tablet (CDLI and ORACC catalogues), the cave or
    site of each Dead Sea Scroll, the White Monastery for Shenoute and Besa, Nag Hammadi for its codices, Mecca or
    Medina for each sura (the traditional classification, as in Tanzil's metadata), and the places where the Talmuds,
    the Mishnah and the Guru Granth Sahib were compiled.
  The Hebrew Bible (bible.*) is left out: the map's Bible index (OpenBible) answers its links (ref=).

Writes
  app/data/w/NN.json  by work key (64 shards): {"w": {key: {"t": title, "i": [place ids], "o": [[index, how]...],
                      "b": {book ref or "": {passage ref: [indexes]}}}}, "f": {key: place id}} ("f": works known only
                      by where they were found, most of the tablets)
  app/data/x/NN.json  by place id (the same 64 shards as d/): {"t": {key: [title, collection]},
                      "p": {id: [[key, mentions, [[book, ref]...]]...]}, "f": {id: [[how, count, [key...]]...]}}
  app/data/wk.json    Pleiades' short CTS ids (tlg0099.tlg001) -> [the app's work key, 1 if the work is in books]
  app/data/places.json  again, with flags 4 (named in a text of the app) and 8 (texts found or written there)
"""
import argparse, json, math, os, re, sqlite3, sys, unicodedata
from collections import defaultdict, Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "app" / "data"

PACKS = ["ane", "greek-pack", "latin-pack", "wrr"]
BIBLE66 = set("""GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS
JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS
1PE 2PE 1JN 2JN 3JN JUD REV""".split())

# ---------- names ----------
APOS = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "`": "'", "´": "'", "ʾ": "'", "ʿ": "'"})
TOKEN = re.compile(r"[^\W\d_](?:[\w'\-]*\w)?")


def deacc(s):
    """No accents, ’ as ', case kept."""
    s = unicodedata.normalize("NFD", (s or "").translate(APOS))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").replace("ı", "i").replace("ł", "l").replace("ø", "o")


def akey(s):
    """A name as a lookup key: its words, lower case, without accents."""
    return " ".join(TOKEN.findall(deacc(s).lower()))


def is_cjk(s):
    return any("\u3400" <= c <= "\u9fff" or "\uf900" <= c <= "\ufaff" for c in s)


# Names that are places but mostly mean something else in the texts (people, gods, words)
STOP = set("""adam abel cain enoch seth noah dan gad asher levi benjamin naphtali reuben simeon issachar zebulun ram
sin victoria concordia fortuna spes pax salus ara helena constantine constantina augusta julia claudia faustina
arsinoe berenice cleopatra juno minerva venus mars jupiter mercury hercules apollo isis serapis osiris hermes zeus hera
athena aphrodite artemis poseidon dionysus pan nemesis nike tyche bacchus diana neptune vesta vulcan ceres janus
flora silvanus liber hope may nice ion medea phoebe chloe priscilla lydia rhoda tabitha dorcas sharon hannah eve
paradise heaven hell eden hades tartarus elysium olympus erebus styx acheron lethe cocytus
alexander philip ptolemy antiochus seleucus demetrius antigonus lysimachus cassander attalus eumenes perseus pyrrhus
caesar augustus tiberius nero vespasian titus trajan hadrian marcus aurelius severus valerian gallienus aurelian
diocletian galerius licinius constantius julian jovian valens theodosius justinian
mark john peter paul james thomas andrew matthew luke stephen timothy titus barnabas silas philemon onesimus
joseph mary martha lazarus judas pilate herod agrippa felix festus gallio
marina rufus rufinus aquila victor felix pius maximus magnus clemens sabina valeria livia flavia aelia
abraham isaac jacob israel esau ishmael lot laban rachel leah sarah rebekah dinah tamar judah ephraim manasseh
moses aaron miriam joshua caleb samuel saul david solomon nathan elijah elisha isaiah jeremiah ezekiel daniel
jonah job ruth esther ezra nehemiah malachi micah amos hosea joel obadiah nahum habakkuk zephaniah haggai zechariah
michael gabriel raphael uriel satan lucifer
malik hasan ali umar abbas zaid anas salim yahya amir bilal sahl thabit nafi yazid khalid qais sufyan hisham
urwa ata awf aslam harith imran husain jubair asim samurah ubayy affan zuhri musa isa eisa ibrahim sulaiman
ad hud saleh salih shuaib luqman
kabir krishna rama arjuna sita lakshmana ravana bharata indra agni soma varuna mitra vayu surya yama shiva vishnu
brahma narada janaka vasishtha
mithra anahita haoma
nephi lehi alma mosiah helaman mormon moroni ether jared enos jarom omni
this river east west north south same song sung side school abide holy place viii farmstead beer leon capri
dion demeter typhon aias ajax paris varus telamon patroklos patroclus thoas iris bias hector priam achilles agamemnon
menelaus odysseus nestor diomedes aeneas memnon sarpedon glaucus orestes electra
terah nahor bilhah ephron bethuel mesha hezron elon ephah gomer zimri nimrod hamor harim immer hyde
ummah arab henna uzza sahar amid warqa sariha saida hamdan balat azza
gorgon asinius hermione vienna york mortar thora maris abia heres bileam shamir
auch mais seine leben orte dann dort denn sie die der das und les des une pour dans sur est ces mit von aus bei nach
""".split())
# Per collection: names that mean something else there
STOP_IN = {
    "lds": {"zion", "bountiful", "salem", "jershon", "desolation", "sidon", "manti", "gideon", "ammonihah", "ammon",
            "helam", "melchizedek", "mount zion", "new jerusalem", "almon"},
    "islam": {"aqaba", "rumah"},
    "jewish": {"mari", "papa", "pappa", "zeira", "hama", "adda", "sela", "shema", "rabbah", "kish", "amida", "assa", "sisi",
               "tzur", "susan", "cherub", "mathia", "gerede", "agra", "beten", "batra", "parah", "lehem", "aman", "mona",
               "saba", "nimrod", "tubal"},
    "ane": {"adda", "kuri", "anu", "dari", "duru", "durum", "suru"},
    "avesta": {"gaya", "mathra"},
}

# Which places a collection's names may match, besides the hand-made ones scoped to it:
#   (Pleiades rank at least this, or with Bible or text citations; also OpenBible places)
POOL = {
    "classical": {"rank": 7.0, "cited": True, "bible": True},
    "ane": {"rank": 7.0, "cited": True, "bible": True},
    "jewish": {"rank": 8.0, "cited": True, "bible": True},
    "coptic": {"rank": 8.0, "cited": True, "bible": True},
    "islam": {"rank": 11.0, "cited": False, "bible": True},
    "lds": {"rank": 99, "cited": False, "bible": True},
}
# Regions preferred when a name is shared (lat0, lon0, lat1, lon1)
PRIOR = {
    "buddhist": (5, 60, 37, 95), "hindu": (5, 60, 37, 95), "sikh": (5, 60, 37, 95), "china": (18, 95, 45, 125),
    "islam": (10, 30, 38, 60), "avesta": (25, 44, 45, 75), "lds": (25, -100, 50, -60),
}


def collection(pack, key, group):
    """The collection a work's names are matched as."""
    g = group.split("/")[0]
    if pack in ("greek-pack", "latin-pack"):
        return "classical"
    if pack == "wrr":
        return {"Buddhism": "buddhist", "Hinduism": "hindu", "Sikhism": "sikh", "Islam": "islam", "Confucianism": "china",
                "Daoism": "china", "Zoroastrianism": "avesta", "Latter-day Saints": "lds"}.get(g, "other")
    if g == "Coptic":
        return "coptic"
    if g in ("Rabbinic Literature", "Second Temple Literature", "Dead Sea Scrolls", "Hebrew Bible"):
        return "jewish"
    if g == "Cuneiform":
        return "ane"
    return "other"


class Gazetteer:
    def __init__(self, places, world):
        self.P = {r[0]: r for r in places}
        self.by = defaultdict(list)        # akey -> [(id, scope set or None)]
        self.cjk = defaultdict(list)       # Chinese name -> [(id, scope)]
        self.maxn = 1
        hand = set()
        for w in world:
            pid = w["id"] if not w["same"] else w["same"].lstrip("!")
            if pid not in self.P and ("ob:" + pid) in self.P:
                pid = "ob:" + pid
            if pid not in self.P:
                continue
            scope = set(w["scope"].split(",")) if w["scope"] else None
            for a in [w["name"]] + w["aliases"]:
                self.add(a, pid, scope, hand=True)
                # "Vulture's Peak (Gijjhakūṭa)": the part before the brackets too
                b = re.sub(r"\s*\(.*?\)\s*", " ", a).strip()
                if b != a and len(b) > 2:
                    self.add(b, pid, scope, hand=True)
            hand.add(pid)
        self.hand = hand
        for r in places:
            if r[0] in hand and r[0].startswith("w:"):
                continue
            names = {r[1]} | set(filter(None, r[12].split("|")))
            for n in names:
                self.add(n, r[0], "pool", hand=False)

    def add(self, name, pid, scope, hand):
        if is_cjk(name):
            if (pid, scope) not in self.cjk[name]:
                self.cjk[name].append((pid, scope))
            return
        k = akey(name)
        if not k:
            return
        if not hand:
            if k in STOP or len(k) < 4 and k not in ("ur", "uz", "on", "zoan", "kish", "umma", "isin", "susa", "tyre", "gaza", "rome", "troy", "elam", "moab", "edom", "kue", "nuzi", "mari", "ebla", "uruk", "adab", "larsa", "assur"):
                return
            if len(k) < 3:
                return
        n = k.count(" ") + 1
        self.maxn = max(self.maxn, n)
        ent = (pid, scope)
        if ent not in self.by[k]:
            self.by[k].append(ent)

    def allowed(self, pid, scope, coll):
        """May this name of this place be matched in this collection?"""
        if scope == "pool":
            pool = POOL.get(coll)
            if not pool:
                return False
            r = self.P[pid]
            if pid.startswith("ob:"):
                return pool["bible"]
            if pool["bible"] and r[8] & 1:
                return True
            if pool["cited"] and r[8] & 2:
                return True
            return r[5] >= pool["rank"]
        return scope is None or coll in scope

    def candidates(self, k, coll, table):
        c = [(pid, sc) for pid, sc in table.get(k, []) if self.allowed(pid, sc, coll)]
        if not c:
            return []
        # a name made by hand for this collection wins over the general ones
        own = [pid for pid, sc in c if sc not in (None, "pool")]
        if own:
            return sorted(set(own))
        hand = [pid for pid, sc in c if sc is None]
        if hand:
            return sorted(set(hand))
        return sorted(set(pid for pid, _ in c))

    def find(self, text, coll, stop):
        """[(name key, [candidate ids])] for the names in an English (or other Latin-script) text."""
        out = []
        t = deacc(text)
        toks = [(m.group(0), m.start()) for m in TOKEN.finditer(t)]
        i, n = 0, len(toks)
        while i < n:
            w = toks[i][0]
            if not w[0].isupper():
                i += 1
                continue
            hit = None
            for L in range(min(self.maxn, n - i), 0, -1):
                k = " ".join(x[0] for x in toks[i:i + L]).lower()
                if L == 1 and k.endswith("'s"):
                    k = k[:-2]
                if k in stop:
                    continue
                c = self.candidates(k, coll, self.by)
                if c:
                    hit = (k, c, L)
                    break
            if hit:
                out.append((hit[0], hit[1]))
                i += hit[2]
            else:
                i += 1
        return out

    def find_cjk(self, text, coll):
        if not hasattr(self, "_cjkre"):
            names = sorted(self.cjk, key=len, reverse=True)
            self._cjkre = re.compile("|".join(re.escape(x) for x in names)) if names else None
        out = []
        if self._cjkre is None:
            return out
        for m in self._cjkre.finditer(text):
            c = self.candidates(m.group(0), coll, self.cjk)
            if c:
                out.append((m.group(0), c))
        return out


# ---------- where texts were found or written ----------
DSS_SITES = [  # siglum prefix -> place
    (r"^\d+Q", "688011", "Found at"),            # Qumran caves 1-11
    (r"^Mas", "687968", "Found at"),             # Masada
    (r"^Mur", "w:murabbaat", "Found at"),
    (r"^(?:X|5/6|8)?Ḥ?Hev/?Se", "w:nahalseelim", "Found at"),
    (r"^(?:X|5/6|8|XḤ|Ḥ)?Ḥ?[Hh]ev", "w:nahalhever", "Found at"),
    (r"^\d*Se", "w:nahalseelim", "Found at"),
    (r"^Mird|^KhQ", "w:khirbetmird", "Found at"),
    (r"^CD", "w:cairogenizah", "Found at"),
]
# The traditional (Tanzil) list of the suras revealed at Medina; the rest are Meccan.
MEDINAN = {2, 3, 4, 5, 8, 9, 13, 22, 24, 33, 47, 48, 49, 55, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 76, 98, 99, 110}
GROUP_ORIGINS = {  # group key prefix -> [(place, how)]
    "Coptic/Shenoute and Besa": [("w:whitemonastery", "Written at")],
    "Rabbinic Literature/Babylonian Talmud": [("w:sura", "Compiled at"), ("894043", "Compiled at")],
    "Rabbinic Literature/Jerusalem Talmud": [("678431", "Compiled at")],
    "Rabbinic Literature/Mishnah": [("678387", "Compiled at")],
}
WORK_ORIGINS = {
    "sikh.sggs": [("w:amritsar", "Compiled at"), ("w:damdama", "Completed at")],
    "sikh.dasam": [("w:anandpur", "Written at"), ("w:paonta", "Written at")],
    "analects": [("w:lu", "Compiled in")],
    "mengzi": [("w:zou", "Mencius's home")],
}

# Cuneiform proveniences that the map's place names don't give by themselves (after accents are dropped)
PROV = {
    "puzris-dagan": "Drehem", "garsana": None, "irisagrig": None, "irisagrig ": None, "du-enlila": None, "dur-abi-esuh": None,
    "gasur/nuzi": "Nuzi", "kanesh": "Kanesh", "esnunna": "Eshnunna", "saduppum": "Tell Harmal", "tuttul": "Tuttul",
    "zabalam": "Zabalam", "suruppak": "Shuruppak", "nerebtum": "Ishchali", "pi-kasi": None, "kutalla": "Tell Sifr",
    "sippar-yahrurum": "Sippar", "sippar-amnanum": "Tell ed-Der", "kalhu": "Kalhu", "nimrud": "Kalhu", "nagar": "Tell Brak",
    "babili": "Babylon", "parsa": "Persepolis", "me-turan": "Tell Haddad", "kesh": None, "urkesh": "Urkesh",
    "sirara": None, "qattara": "Tell al-Rimah", "hattusa": "Hattusa", "dur-untas": "Chogha Zanbil",
    "tarbisu": "Tarbisu", "dilmun": "Qal'at al-Bahrain", "kabnak": "Haft Tepe", "susarra": "Shemshara",
    "bad-tibira": "Bad-tibira", "gissa": None, "maskan-sapir": "Mashkan-shapir", "subat-enlil": "Tell Leilan",
    "huzirina": "Sultantepe", "dur-katlimmu": "Dur-Katlimmu", "tell sheikh hamad": "Dur-Katlimmu", "guzana": "Guzana",
    "tell halaf": "Guzana", "imgur-enlil": "Imgur-Enlil", "balawat": "Imgur-Enlil", "dur-sarrukin": "Dur-Sharrukin",
    "khorsabad": "Dur-Sharrukin", "akhetaten": "Akhetaten", "el-amarna": "Akhetaten", "kar-tukulti-ninurta": "Kar-Tukulti-Ninurta",
    "sibaniba": "Tell Billa", "burmarina": "Tell Shiukh Fawqani", "marqasu": "Germanicia", "kutha": "Kutha",
    "harbe": "Tell Chuera", "kuyunjik": "Nineveh", "qalat sherqat": "Assur", "assur": "Assur", "ashur": "Assur",
    "tema": "814739", "tayma": "814739", "ecbatana": "Ecbatana", "lagaba": None, "sagub": None,
}
SKIP_PROV = {"uncertain", "unknown", "unclear", "", "—", "-"}


# ---------- the work ----------
def load_world():
    rows, cols = [], None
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


def shard_of(s):
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % 64


def dist(a, b):
    return math.hypot(a[0] - b[0], (a[1] - b[1]) * math.cos(math.radians((a[0] + b[0]) / 2)))


class Builder:
    def __init__(self, gz, rows):
        self.gz = gz
        self.P = gz.P
        self.works = {}                                  # key -> record
        self.place_refs = defaultdict(lambda: defaultdict(list))   # pid -> key -> [(book, ref)]
        self.place_count = defaultdict(Counter)          # pid -> key -> mentions
        self.found = defaultdict(lambda: defaultdict(list))        # pid -> how -> [key]
        self.titles = {}
        self.unknown_prov = Counter()
        self.name_hits = defaultdict(Counter)            # collection -> name -> hits (for checking)
        self.prov_cache = {}
        self.found_only = {}

    # names
    def resolve(self, hits_by_ref, coll):
        """Pick one place for each name, near the work's other places."""
        sure = [c[0] for hits in hits_by_ref.values() for _, c in hits if len(c) == 1]
        pts = [(self.P[i][2], self.P[i][3]) for i in sure]
        if pts:
            pts.sort()
            lat = pts[len(pts) // 2][0]
            lon = sorted(p[1] for p in pts)[len(pts) // 2]
            centre = (lat, lon)
        else:
            centre = None
        box = PRIOR.get(coll)
        out = {}
        for ref, hits in hits_by_ref.items():
            ids = []
            for name, c in hits:
                if len(c) > 1:
                    if box:
                        inb = [i for i in c if box[0] <= self.P[i][2] <= box[2] and box[1] <= self.P[i][3] <= box[3]]
                        c = inb or c
                    if len(c) > 1 and centre:
                        ds = sorted((dist(centre, (self.P[i][2], self.P[i][3])), -self.P[i][5], i) for i in c)
                        c = [ds[0][2]] if ds[0][0] < 0.6 * ds[1][0] else sorted(c, key=lambda i: -self.P[i][5])[:1]
                    else:
                        c = sorted(c, key=lambda i: -self.P[i][5])[:1]
                self.name_hits[coll][name] += 1
                if c[0] not in ids:
                    ids.append(c[0])
            out[ref] = ids
        return out

    def add_work(self, key, title, coll, group, refs, origins):
        """refs: {(book, ref): [ids]}"""
        rec = {"t": title}
        idx = {}
        b = defaultdict(dict)
        for (book, ref), ids in refs.items():
            if not ids:
                continue
            ix = []
            for i in ids:
                if i not in idx:
                    idx[i] = len(idx)
                ix.append(idx[i])
                self.place_count[i][key] += 1
                # Buddhist texts: the sutta (book) is the reference; its segments mean nothing to a reader
                e = [book or "", "" if coll == "buddhist" and book else ref]
                if len(self.place_refs[i][key]) < 40 and e not in self.place_refs[i][key]:
                    self.place_refs[i][key].append(e)
            b[book or ""][ref] = ix
        o = []
        for pid, how in origins:
            if pid not in self.P:
                continue
            if pid not in idx:
                idx[pid] = len(idx)
            o.append([idx[pid], how])
            self.found[pid][how].append(key)
        if not idx:
            return
        self.titles[key] = [title, group]
        if not b and len(o) == 1 and o[0][1] == "Found at":
            self.found_only[key] = list(idx)[0]          # most tablets: only where they were found
            return
        rec["i"] = list(idx)
        if o:
            rec["o"] = o
        if b:
            rec["b"] = b
        self.works[key] = rec

    # provenience of a tablet: "Umma (mod. Tell Jokha) ?" -> place id
    def provenience(self, s):
        if s in self.prov_cache:
            return self.prov_cache[s]
        res = None
        s0 = s.strip().rstrip("?").strip()
        cands = []
        m = re.match(r"(.*?)\s*\(mod\.\s*(.*?)\)", s0)
        if m:
            cands += [m.group(1), m.group(2)]
        else:
            m = re.match(r"(.*?)\s*\((.*?)\)", s0)
            cands += [m.group(1), m.group(2)] if m else [s0]
        for c in cands:
            for part in re.split(r"[/,]", c):
                k = akey(part).replace(" ", "-") if "-" in deacc(part) else akey(part)
                kk = akey(part)
                if kk in SKIP_PROV or not kk:
                    continue
                alias = PROV.get(k, PROV.get(kk, ""))
                if alias is None:
                    continue
                for q in ([alias] if alias else []) + [part]:
                    if re.fullmatch(r"\d+", q or ""):
                        res = q if q in self.P else None
                    else:
                        res = self.lookup_site(q)
                    if res:
                        break
                if res:
                    break
            if res:
                break
        if not res and akey(s0) not in SKIP_PROV:
            self.unknown_prov[s0] += 1
        self.prov_cache[s] = res
        return res

    def lookup_site(self, name):
        """A Near Eastern site by name (any of its names), the best known if several."""
        variants = {name, name.replace("š", "sh").replace("Š", "Sh"), name.replace("ḫ", "kh").replace("Ḫ", "Kh"),
                    name.replace("š", "sh").replace("ḫ", "h"), name.replace("ḫ", "h")}
        best = None
        for v in variants:
            for pid, sc in self.gz.by.get(akey(v), []):
                r = self.P[pid]
                if not (20 <= r[2] <= 42 and 25 <= r[3] <= 62):
                    continue
                if best is None or r[5] > self.P[best][5]:
                    best = pid
        return best


def iter_works(db):
    c = sqlite3.connect(db)
    q = "SELECT w.id, w.key, w.title, w.info, g.key FROM works w JOIN groups g ON g.id = w.group_id ORDER BY w.id"
    for row in c.execute(q):
        yield c, row


def passages(c, wid, langs):
    q = ("SELECT b.ref, p.ref, p.text, v.language FROM passages p JOIN books b ON b.id = p.book_id "
         "JOIN versions v ON v.id = p.version_id WHERE b.work_id = ? AND v.language IN (%s) ORDER BY b.ord, p.ord"
         % ",".join("?" * len(langs)))
    return c.execute(q, (wid, *langs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--packs", default=str(ROOT / "corpora" / "packs"))
    ap.add_argument("--report", action="store_true", help="print the most matched names of each collection")
    a = ap.parse_args()
    packs = Path(a.packs)
    meta = json.load(open(OUT / "places.json", encoding="utf-8"))
    rows = meta["p"]
    for r in rows:                                  # the ranks build.py gave (without what an earlier run of this added)
        r[5] = round(r[5] - meta.get("textRank", {}).get(r[0], 0), 2)
    meta["textRank"] = {}
    world = load_world()
    gz = Gazetteer(rows, world)
    print(f"names: {len(gz.by)} (+{len(gz.cjk)} Chinese); longest {gz.maxn} words")
    B = Builder(gz, rows)

    # Pleiades' citations of Greek and Latin passages, by short id (tlg0099.tlg001)
    cites = defaultdict(list)
    for s in range(64):
        f = OUT / "d" / f"{s}.json"
        if f.exists():
            for pid, d in json.load(open(f, encoding="utf-8")).items():
                for c in d.get("c", []):
                    cites[c[0]].append((c[1], pid))
    wk = {}

    for pack in PACKS:
        db = packs / f"{pack}.db"
        if not db.exists():
            print(f"  {db} missing: skipped", file=sys.stderr)
            continue
        n_works = n_hits = 0
        cn = sqlite3.connect(db)
        langs_of = defaultdict(set)
        for wid, lang in cn.execute("SELECT work_id, language FROM versions"):
            langs_of[wid].add(lang)
        books_of = defaultdict(list)
        for wid, ref in cn.execute("SELECT work_id, ref FROM books ORDER BY work_id, ord"):
            books_of[wid].append(ref)
        for c, (wid, key, title, info, group) in iter_works(db):
            if key.startswith("bible.") and key[6:] in BIBLE66:
                continue                                 # the Bible index answers these (ref=); the deuterocanon is read here
            coll = collection(pack, key, group)
            origins = []
            # where it was found or written
            if key.startswith(("cdli.", "oracc.")) and info:
                parts = [p.strip() for p in info.split(";")]
                cand = [parts[0]] if key.startswith("cdli.") else parts[:2]
                for pv in cand:
                    pid = B.provenience(pv)
                    if pid:
                        origins.append((pid, "Found at"))
                        break
            elif key.startswith("dss."):
                sig = key[4:]
                for rx, pid, how in DSS_SITES:
                    if re.match(rx, sig):
                        origins.append((pid, how))
                        break
            elif key == "quran":
                pass                                     # per sura, below
            for g, o in GROUP_ORIGINS.items():
                if group.startswith(g):
                    origins += o
            origins += WORK_ORIGINS.get(key, [])
            if group.startswith("Coptic/Apocrypha and Nag Hammadi") and "nag" in (key + " " + (info or "") + " " + title).lower():
                origins.append(("w:nagHammadi", "Found at"))

            # names in the text
            hits = {}
            langs = langs_of[wid]
            use = [l for l in ("en",) if l in langs]
            if coll in ("china", "buddhist") and not use:
                use = [l for l in ("lzh", "zh") if l in langs]
            elif coll == "china":
                use += [l for l in ("lzh", "zh") if l in langs]
            if use and coll != "other":
                stop = STOP_IN.get(coll, set())
                for book, ref, text, lang in passages(c, wid, use):
                    found = gz.find_cjk(text, coll) if lang in ("lzh", "zh") else gz.find(text, coll, stop)
                    if found:
                        hits.setdefault((book, ref), []).extend(found)
            refs = B.resolve(hits, coll) if hits else {}
            # sura by sura: Mecca or Medina
            if key == "quran":
                for b in books_of[wid]:
                    if b and b.isdigit():
                        pid = "814688" if int(b) in MEDINAN else "w:mecca"
                        refs.setdefault((b, ""), [])
                        if pid not in refs[(b, "")]:
                            refs[(b, "")].append(pid)
                origins += [("w:mecca", "Revealed at"), ("814688", "Revealed at")]
            # Pleiades' citations (Greek and Latin)
            m = re.match(r"urn:cts:(?:greekLit|latinLit):([a-z]+\d+\.[a-z]+\d+)\.", key)
            if m:
                short = m.group(1)
                bk = [b for b in books_of[wid] if b]
                if short not in wk or len(bk) > wk[short][1]:
                    wk[short] = [key, len(bk)]
                for ref, pid in cites.get(short, []):
                    if bk and "." in ref:
                        book, rest = ref.split(".", 1)
                    elif bk:
                        book, rest = ref, ""
                    else:
                        book, rest = None, ref
                    lst = refs.setdefault((book, rest), [])
                    if pid not in lst:
                        lst.append(pid)
            n_hits += sum(len(v) for v in refs.values())
            B.add_work(key, title, coll, group, refs, origins)
            n_works += key in B.works or key in B.found_only
        print(f"{pack}: {n_works} works with places, {n_hits} passage-places")

    # write
    for d in ("w", "x"):
        (OUT / d).mkdir(exist_ok=True)
        for f in (OUT / d).glob("*.json"):
            f.unlink()
    ws = defaultdict(lambda: {"w": {}, "f": {}})
    for k, rec in B.works.items():
        ws[shard_of(k)]["w"][k] = rec
    for k, pid in B.found_only.items():
        ws[shard_of(k)]["f"][k] = pid
    for s, d in ws.items():
        json.dump(d, open(OUT / "w" / f"{s}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    xs = defaultdict(lambda: {"t": {}, "p": {}, "f": {}})
    for pid, byk in B.place_count.items():
        sh = xs[shard_of(pid)]
        lst = []
        for k, n in sorted(byk.items(), key=lambda x: (-x[1], x[0]))[:80]:
            lst.append([k, n, B.place_refs[pid][k][:30]])
            sh["t"][k] = B.titles[k]
        sh["p"][pid] = lst
    for pid, byhow in B.found.items():
        sh = xs[shard_of(pid)]
        out = []
        for how, keys in byhow.items():
            # English first: those are the ones a reader can follow
            keys = sorted(keys, key=lambda k: (0 if k in B.works else 1, k))
            out.append([how, len(keys), keys[:40]])
            for k in keys[:40]:
                sh["t"][k] = B.titles[k]
        sh["f"][pid] = out
    for s, d in xs.items():
        json.dump(d, open(OUT / "x" / f"{s}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump({k: [v[0], 1 if v[1] else 0] for k, v in sorted(wk.items())}, open(OUT / "wk.json", "w", encoding="utf-8"), separators=(",", ":"))
    # flags on the map's places: 4 = named in a text of the app, 8 = texts were found or written there
    # and the places the texts name often show (and are labelled) first
    new = {}
    for r in rows:
        r[8] = (r[8] & 3) | (4 if r[0] in B.place_count else 0) | (8 if r[0] in B.found else 0)
        n = sum(B.place_count[r[0]].values()) if r[0] in B.place_count else 0
        add = round(math.log1p(n) * (1.5 if r[0].startswith("w:") else 0.6), 2)
        r[5] = round(r[5] + add, 2)
        if add:
            new[r[0]] = add
    meta["textRank"] = new
    rows.sort(key=lambda r: -r[5])
    json.dump(meta, open(OUT / "places.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    size = sum(f.stat().st_size for d in ("w", "x") for f in (OUT / d).glob("*.json"))
    print(f"wrote {len(B.works)} works and {len(B.found_only)} findspots of tablets and scrolls, {len(B.place_count)} places with passages, {len(B.found)} findspots; {size // 1024} KB")
    if B.unknown_prov:
        print("proveniences not placed:", ", ".join(f"{k} ({n})" for k, n in B.unknown_prov.most_common(40)), file=sys.stderr)
    if a.report:
        for coll, c in B.name_hits.items():
            print(f"\n== {coll}: " + ", ".join(f"{k}:{n}" for k, n in c.most_common(250)))


if __name__ == "__main__":
    main()
