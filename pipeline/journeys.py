#!/usr/bin/env python3
"""Journeys for the map: app/data/journeys.json. Paul (Acts), Jesus (the Gospels), Abraham, Jacob, the Exodus, David,
Elijah, Jonah, the exile and return, Philip and Peter; Xenophon's Anabasis, Herodotus, Alexander (Arrian), Hannibal
(Polybius) and Caesar's Gallic War.

Hand-made: each route is a list of stops (a place on the map, with the verse that names it) and waypoints (a bend
in the line, so a voyage goes round a cape and not over the land). Coordinates come from app/data/places.json,
so run this after build.py:

  python3 pipeline/journeys.py

Voyages (by="sea") are routed round the land: the shortest way by sea between two points, on a grid over the
Natural Earth coast of app/data/basemap.json, so a waypoint is only needed to send a ship a longer way (north of
Cyprus, along the south of Crete). by="boat" is a crossing of a lake, drawn dashed and straight.

A stop marked via=True is not named in the text: the route passes it on the usual reading (Tarsus on the way to the
Cilician Gates, Thessalonica on the way back through Macedonia). by="sea" draws the leg into that point dashed.
"""
import heapq, json, math
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "app" / "data"


def S(pid, v=None, by="land", n=None, via=False, ll=None):
    return {"k": "s", "p": pid, "v": v, "by": by, "n": n, "via": via, "ll": ll}


def W(lat, lon, by="land"):
    return {"k": "w", "ll": [lat, lon], "by": by}


# ---- places used more than once ----
ANTIOCH, SELEUCIA, PISIDIAN, ICONIUM, LYSTRA, DERBE, PERGA, ATTALIA = "658381", "658483", "609307", "648647", "648699", "648620", "639048", "ob:ac744c1"
TARSUS, TROAS, PHILIPPI, NEAPOLIS, THESS, BEREA, ATHENS, CORINTH = "648789", "550434", "501482", "501523", "491741", "491546", "579885", "570182"
EPHESUS, CAESAREA, JERUSALEM, DAMASCUS = "599612", "678401", "687928", "678106"
NAZARETH, BETHLEHEM, CAPERNAUM, CANA, BETHANY, BETHANY_J = "678299", "687856", "678231", "ob:a031bda", "ob:a4f35bc", "ob:a6e060d"
BETHSAIDA, JERICHO = "678065", "687917"

GATES = [W(36.55, 36.25), S(TARSUS, n="Tarsus", via=True), W(37.28, 34.8)]   # Syrian Gates, Tarsus, Cilician Gates
PAUL = [
    {"id": "paul0", "t": "Conversion and early years", "sub": "Acts 9–12 · AD 33–46", "year": 35, "col": "#b07d12",
     "refs": ["Acts.9", "Acts.11", "Acts.12", "Gal.1"],
     "note": "Arabia (Gal 1:17) is left out: where in Arabia is not known.",
     "path": [S(JERUSALEM, "Acts.9.2"), S(DAMASCUS, "Acts.9.3"), S(JERUSALEM, "Acts.9.26"), S(CAESAREA, "Acts.9.30"),
              S(TARSUS, "Acts.9.30", by="sea"), S(ANTIOCH, "Acts.11.26"), S(JERUSALEM, "Acts.11.30"), S(ANTIOCH, "Acts.12.25")]},
    {"id": "paul1", "t": "First journey", "sub": "Acts 13–14 · AD 46–48", "year": 47, "col": "#c0392b",
     "refs": ["Acts.13", "Acts.14"],
     "path": [S(ANTIOCH, "Acts.13.1"), S(SELEUCIA, "Acts.13.4"), S("707617", "Acts.13.5", by="sea"),
              S("707586", "Acts.13.6"), W(36.55, 30.95, by="sea"), S(PERGA, "Acts.13.13"), S(PISIDIAN, n="Antioch of Pisidia", v="Acts.13.14"),
              S(ICONIUM, "Acts.13.51"), S(LYSTRA, "Acts.14.6"), S(DERBE, "Acts.14.20"), S(LYSTRA, "Acts.14.21"),
              S(ICONIUM, "Acts.14.21"), S(PISIDIAN, n="Antioch of Pisidia", v="Acts.14.21"), S(PERGA, "Acts.14.25"), S(ATTALIA, "Acts.14.25"),
              W(36.45, 31.2, by="sea"), W(35.95, 32.8, by="sea"), W(36.0, 34.6, by="sea"), S(SELEUCIA, by="sea", via=True),
              S(ANTIOCH, "Acts.14.26")]},
    {"id": "paul2", "t": "Second journey", "sub": "Acts 15:36–18:22 · AD 49–52", "year": 50, "col": "#1f6fb2",
     "refs": ["Acts.15", "Acts.16", "Acts.17", "Acts.18"],
     "path": [S(ANTIOCH, "Acts.15.35")] + GATES +
             [S(DERBE, "Acts.16.1"), S(LYSTRA, "Acts.16.1"), S(ICONIUM, "Acts.16.2"), S(PISIDIAN, n="Antioch of Pisidia", via=True),
              W(39.45, 30.4), S(TROAS, "Acts.16.8"),
              W(40.0, 26.08, by="sea"), W(40.05, 25.65, by="sea"), S("501596", "Acts.16.11", by="sea"), S(NEAPOLIS, "Acts.16.11", by="sea"),
              S(PHILIPPI, "Acts.16.12"), S("501347", "Acts.17.1"), S("491526", "Acts.17.1"), S(THESS, "Acts.17.1"),
              S(BEREA, "Acts.17.10"), W(40.38, 22.62), W(39.95, 22.9, by="sea"), W(39.55, 23.35, by="sea"), W(39.05, 23.55, by="sea"),
              W(38.75, 23.2, by="sea"), W(38.47, 23.6, by="sea"), W(38.15, 24.05, by="sea"), W(37.62, 24.1, by="sea"),
              W(37.9, 23.62, by="sea"), S(ATHENS, "Acts.17.15"),
              S(CORINTH, "Acts.18.1"), S("ob:aa31dd3", "Acts.18.18"), W(37.75, 23.35, by="sea"), W(37.62, 24.15, by="sea"),
              W(37.7, 25.6, by="sea"), W(37.88, 26.45, by="sea"), W(37.88, 27.05, by="sea"), S(EPHESUS, "Acts.18.19", by="sea"),
              W(37.55, 27.0, by="sea"), W(36.9, 27.45, by="sea"), W(36.45, 28.0, by="sea"), W(35.9, 28.4, by="sea"),
              W(34.5, 32.6, by="sea"), W(34.4, 33.4, by="sea"), S(CAESAREA, "Acts.18.22", by="sea"),
              S(JERUSALEM, "Acts.18.22"), S(CAESAREA, via=True), W(33.27, 35.22), W(34.0, 35.62), W(34.9, 35.9),
              S(ANTIOCH, "Acts.18.22")]},
    {"id": "paul3", "t": "Third journey", "sub": "Acts 18:23–21:17 · AD 53–57", "year": 55, "col": "#2e8b57",
     "refs": ["Acts.18", "Acts.19", "Acts.20", "Acts.21"],
     "note": "Between Ephesus and Corinth the stops are the usual reading of “Macedonia” and “Greece” (Acts 20:1–3) with 2 Cor 2:12–13.",
     "path": [S(ANTIOCH, "Acts.18.23")] + GATES +
             [S(DERBE, via=True), S(LYSTRA, via=True), S(ICONIUM, via=True), S(PISIDIAN, n="Antioch of Pisidia", via=True), S(EPHESUS, "Acts.19.1"),
              S(TROAS, "2Cor.2.12"), W(40.0, 26.08, by="sea"), W(40.05, 25.65, by="sea"), S(NEAPOLIS, by="sea", via=True),
              S(PHILIPPI, "Acts.20.1", via=True), S(THESS, via=True), S(BEREA, via=True), W(39.6, 22.4), W(38.9, 22.45),
              W(38.32, 23.3), S(CORINTH, "Acts.20.2", via=True), W(38.32, 23.3), W(38.9, 22.45), W(39.6, 22.4), S(BEREA, "Acts.20.4", via=True),
              S(THESS, "Acts.20.4", via=True), S(PHILIPPI, "Acts.20.6"), S(NEAPOLIS, via=True), W(40.05, 25.65, by="sea"),
              W(40.0, 26.08, by="sea"), S(TROAS, "Acts.20.6", by="sea"),
              S("550463", "Acts.20.13"), S("ob:a33910d", "Acts.20.14", by="sea"), W(38.75, 26.35, by="sea"),
              S("550497", "Acts.20.15", by="sea"), W(38.2, 26.35, by="sea"), S("599926", "Acts.20.15", by="sea"),
              W(37.6, 27.0, by="sea"), S("599799", "Acts.20.15", by="sea"), W(37.2, 27.3, by="sea"), S("599581", "Acts.21.1", by="sea"),
              W(36.65, 27.75, by="sea"), S("ob:a8c207b", "Acts.21.1", by="sea"), S("639042", "Acts.21.1", by="sea"),
              W(35.7, 30.0, by="sea"), W(34.4, 32.4, by="sea"), W(34.4, 33.5, by="sea"),
              S("ob:a160272", "Acts.21.3", by="sea"), S("678010", "Acts.21.7", by="sea"), S(CAESAREA, "Acts.21.8", by="sea"),
              S(JERUSALEM, "Acts.21.15")]},
    {"id": "paul4", "t": "Voyage to Rome", "sub": "Acts 27–28 · AD 59–60", "year": 60, "col": "#7d3c98",
     "refs": ["Acts.27", "Acts.28"],
     "path": [S(CAESAREA, "Acts.27.1"), S("678393", "Acts.27.3", by="sea"), W(35.75, 34.75, by="sea"),
              W(35.95, 33.2, by="sea"), S("639005", "Acts.27.5", by="sea"),
              S("599575", "Acts.27.7", by="sea"), S("590037", "Acts.27.7", by="sea"), W(34.9, 26.0, by="sea"),
              S("ob:aae626a", "Acts.27.8", by="sea"), S("589858", "Acts.27.16", by="sea"),
              S("462311", "Acts.28.1", by="sea", ll=[35.95, 14.42]), S("462503", "Acts.28.12", by="sea"),
              S("452416", "Acts.28.13", by="sea"), W(38.28, 15.63, by="sea"), W(38.75, 15.75, by="sea"), W(39.5, 15.7, by="sea"),
              W(40.0, 15.3, by="sea"), W(40.3, 14.7, by="sea"), W(40.5, 14.1, by="sea"), S("432815", "Acts.28.13", by="sea"),
              S("422927", "Acts.28.15"), S("423106", "Acts.28.15"), S("423025", "Acts.28.16")]},
]

SEA_GALILEE = "boat"  # a crossing of the Sea of Galilee, drawn dashed like a voyage
JESUS = [
    {"id": "jesus1", "t": "Birth and childhood", "sub": "Matthew 2, Luke 2 · c. 6 BC – AD 8", "year": -5, "col": "#d35400",
     "refs": ["Matt.2", "Luke.2"],
     "note": "Where in Egypt is not said: the line ends in the eastern Delta, on the usual reading.",
     "path": [S(NAZARETH, "Luke.2.4"), S(BETHLEHEM, "Luke.2.4"), S(JERUSALEM, "Luke.2.22"), S(BETHLEHEM, "Matt.2.1"),
              W(31.35, 34.3), W(31.05, 33.2), S(None, "Matt.2.14", n="Egypt", ll=[30.8, 31.8]), W(31.05, 33.2), W(31.35, 34.3),
              S(NAZARETH, "Matt.2.23"), S(JERUSALEM, "Luke.2.42"), S(NAZARETH, "Luke.2.51")]},
    {"id": "jesus2", "t": "Baptism and first disciples", "sub": "Matthew 3–4, John 1–2 · c. AD 27", "year": 27, "col": "#16a085",
     "refs": ["Matt.3", "Matt.4", "Mark.1", "John.1", "John.2"],
     "note": "The order of the baptism, the temptation and John 1 follows the usual harmony of the Gospels.",
     "path": [S(NAZARETH, "Mark.1.9"), S(BETHANY_J, "John.1.28"), S(None, "Matt.4.1", n="The wilderness", ll=[31.72, 35.35]),
              S(BETHANY_J, "John.1.29"), S(CANA, "John.2.1"), S(CAPERNAUM, "John.2.12")]},
    {"id": "jesus3", "t": "Judea, Samaria and back to Galilee", "sub": "John 2–4, Luke 4 · c. AD 27–28", "year": 28, "col": "#1a5276",
     "refs": ["John.2", "John.3", "John.4", "Luke.4"],
     "path": [S(CAPERNAUM, "John.2.12"), S(JERUSALEM, "John.2.13"), S("678003", "John.3.23"), S("ob:a27b472", "John.4.5"),
              S(CANA, "John.4.46"), S(NAZARETH, "Luke.4.16"), S(CAPERNAUM, "Luke.4.31")]},
    {"id": "jesus4", "t": "Around Galilee", "sub": "Mark 1–6, Luke 7–8 · c. AD 28–29", "year": 28, "col": "#689f38",
     "refs": ["Mark.1", "Mark.2", "Mark.4", "Mark.5", "Mark.6", "Luke.7", "Luke.8", "Matt.11"],
     "note": "The Gospels tell these in different orders; this is one usual reading.",
     "path": [S(CAPERNAUM, "Mark.1.21"), S("678091", "Matt.11.21"), S(CAPERNAUM, "Mark.2.1"), S("ob:aee679c", "Luke.7.11"),
              S("ob:ae8d09d", via=True, n="Magdala"), S("678093", "Mark.5.1", by=SEA_GALILEE), S(CAPERNAUM, "Mark.5.21", by=SEA_GALILEE),
              S(NAZARETH, "Mark.6.1"), S(CAPERNAUM, via=True), S(BETHSAIDA, "Luke.9.10", by=SEA_GALILEE),
              S("ob:a7de69e", "Mark.6.53", by=SEA_GALILEE), S(CAPERNAUM, "John.6.59")]},
    {"id": "jesus5", "t": "Tyre, Sidon and Caesarea Philippi", "sub": "Mark 7–9, Matthew 15–17 · c. AD 29", "year": 29, "col": "#7d6608",
     "refs": ["Mark.7", "Mark.8", "Mark.9", "Matt.15", "Matt.16", "Matt.17"],
     "path": [S(CAPERNAUM, via=True), S("ob:a160272", "Mark.7.24"), S("678393", "Mark.7.31"), W(33.45, 35.75),
              S("678185", "Mark.7.31", n="Decapolis (Hippos)"), S("ob:ae8d09d", "Mark.8.10", by=SEA_GALILEE),
              S(BETHSAIDA, "Mark.8.22", by=SEA_GALILEE), S("678324", "Mark.8.27"), S(CAPERNAUM, "Mark.9.33")]},
    {"id": "jesus6", "t": "Last journey to Jerusalem", "sub": "Luke 9–19, John 7–12 · c. AD 29–30", "year": 30, "col": "#a5245d",
     "refs": ["Luke.9", "Luke.17", "Luke.19", "John.7", "John.10", "John.11", "John.12", "Mark.10", "Mark.11"],
     "note": "Luke and John tell this part differently; the line follows a usual harmony.",
     "path": [S(CAPERNAUM, via=True), S(NAZARETH, via=True), W(32.45, 35.3), S(JERUSALEM, "John.7.10"), S(BETHANY_J, "John.10.40"),
              S(BETHANY, "John.11.17"), S("687896", "John.11.54"), W(32.45, 35.4), W(32.2, 35.55), S(JERICHO, "Luke.19.1"),
              S(BETHANY, "John.12.1"), S("ob:abff59d", "Mark.11.1"), S(JERUSALEM, "Mark.11.11")]},
    {"id": "jesus7", "t": "After the resurrection", "sub": "Luke 24, John 21 · AD 30", "year": 30, "col": "#5b2c6f",
     "refs": ["Luke.24", "John.21", "Matt.28", "Acts.1"],
     "note": "Emmaus is shown at its OpenBible site; other sites are proposed.",
     "path": [S(JERUSALEM, "Luke.24.1"), S("ob:ae7274b", "Luke.24.13"), S(JERUSALEM, "Luke.24.33"),
              S("678431", "John.21.1", n="Sea of Tiberias"), S(JERUSALEM, "Acts.1.4"), S("ob:ac2c4c5", "Acts.1.12")]},
]


class Sea:
    """A grid of sea cells, and the shortest way by sea between two points."""
    R = 0.025

    def __init__(self, box=(-12.0, 22.0, 45.0, 53.0)):
        B = json.load(open(DATA / "basemap.json", encoding="utf-8"))
        land = unary_union([shape(g) for g in B["land"]]).buffer(0)
        self.x0, self.y0 = box[0], box[1]
        self.nx, self.ny = int((box[2] - box[0]) / self.R), int((box[3] - box[1]) / self.R)
        xs = self.x0 + (np.arange(self.nx) + .5) * self.R
        ys = self.y0 + (np.arange(self.ny) + .5) * self.R
        X, Y = np.meshgrid(xs, ys)
        shapely.prepare(land)
        self.sea = ~shapely.contains_xy(land, X, Y)          # [row=y, col=x]

    def cell(self, ll):
        return int((ll[0] - self.y0) / self.R), int((ll[1] - self.x0) / self.R)

    def ll(self, c):
        return [round(self.y0 + (c[0] + .5) * self.R, 3), round(self.x0 + (c[1] + .5) * self.R, 3)]

    def near_sea(self, c):
        """The nearest sea cell to a port (a port's own cell is often land at this scale)."""
        for d in range(0, 40):
            best = None
            for i in range(c[0] - d, c[0] + d + 1):
                for j in range(c[1] - d, c[1] + d + 1):
                    if 0 <= i < self.ny and 0 <= j < self.nx and self.sea[i, j] and max(abs(i - c[0]), abs(j - c[1])) == d:
                        k = (i - c[0]) ** 2 + (j - c[1]) ** 2
                        if best is None or k < best[0]: best = (k, (i, j))
            if best: return best[1]
        raise SystemExit(f"no sea near {self.ll(c)}")

    def clear(self, a, b):
        n = max(abs(a[0] - b[0]), abs(a[1] - b[1])) * 2 + 1
        for t in np.linspace(0, 1, int(n) + 1):
            i, j = round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t)
            if not self.sea[i, j]: return False
        return True

    def route(self, A, B):
        """The way by sea from A to B (lat, lon), as the bends between them."""
        a, b = self.near_sea(self.cell(A)), self.near_sea(self.cell(B))
        ends = lambda c, P: [self.ll(c)] if math.hypot(self.ll(c)[0] - P[0], self.ll(c)[1] - P[1]) > .06 else []   # a port inland of the coast
        if self.clear(a, b): return ends(a, A) + ends(b, B)
        kx = math.cos(math.radians((A[0] + B[0]) / 2))       # a degree of longitude is shorter
        steps = [(di, dj, math.hypot(di, dj * kx)) for di in (-1, 0, 1) for dj in (-1, 0, 1) if di or dj]
        h = lambda c: math.hypot(c[0] - b[0], (c[1] - b[1]) * kx)
        dist, prev, q = {a: 0.0}, {}, [(h(a), a)]
        while q:
            _, c = heapq.heappop(q)
            if c == b: break
            for di, dj, w in steps:
                n = (c[0] + di, c[1] + dj)
                if not (0 <= n[0] < self.ny and 0 <= n[1] < self.nx) or not self.sea[n]: continue
                d = dist[c] + w
                if d < dist.get(n, 1e18):
                    dist[n], prev[n] = d, c
                    heapq.heappush(q, (d + h(n), n))
        if b not in prev: raise SystemExit(f"no way by sea from {A} to {B}")
        path = [b]
        while path[-1] != a: path.append(prev[path[-1]])
        path.reverse()
        out, i = [], 0                                     # pull the string tight: keep only the bends
        while i < len(path) - 1:
            j = len(path) - 1
            while j > i + 1 and not self.clear(path[i], path[j]): j -= 1
            out.append(path[j]); i = j
        return ends(a, A) + [self.ll(c) for c in out[:-1]] + ends(b, B)

def T(w, l):
    """A passage maker for a Greek or Latin work: T("tlg0032.tlg006", "Anab.")("1.2") -> a reference."""
    return lambda r: {"w": w, "r": r, "l": l}


ANAB, ARR, HDT, POLYB, BG = (T("tlg0032.tlg006", "Anab."), T("tlg0074.tlg001", "Arr. Anab."), T("tlg0016.tlg001", "Hdt."),
                             T("tlg0543.tlg001", "Polyb."), T("phi0448.phi001", "BG"))
EGYPT = [30.8, 31.8]                                     # the eastern Delta (Goshen), where "Egypt" is not more exact
HARRAN, UR, BABYLON, NINEVEH, SHECHEM, BETHEL, HEBRON, BEERSHEBA = "658427", "912985", "893951", "874621", "678403", "ob:a64f355", "687915", "687846"
SINAI, JOPPA, SAMARIA, TYANA, ISSUS, SUSA, PERSEPOLIS, ECBATANA = "746745", "ob:ae023a9", "678370", "648801", "658490", "912936", "922695", "903021"
TO_HARRAN = [W(32.0, 45.3), S(BABYLON, via=True), W(33.4, 43.6), W(34.45, 40.95), W(35.95, 39.0)]   # up the Euphrates
SYRIA_N = [W(33.51, 36.31), W(34.43, 36.55), W(35.13, 36.75), W(36.2, 37.16)]                          # Damascus, Riblah, Hamath, Aleppo
EUPHRATES_DOWN = [W(36.83, 38.01), W(35.95, 38.75), W(34.45, 40.95), W(33.4, 43.6)]                    # Carchemish down to Babylon

OT = [
    {"id": "abraham", "g": "ot", "t": "Abraham", "sub": "Genesis 11–25 · c. 2000 BC", "year": -1900, "col": "#8e5b2a",
     "refs": ["Gen.11", "Gen.12", "Gen.13", "Gen.20", "Gen.22", "Gen.23"],
     "note": "Ur is shown at Tell el-Muqayyar, the usual identification. The way from Harran into Canaan is not told; the line follows the old road by Damascus.",
     "path": [S(UR, "Gen.11.31")] + TO_HARRAN[2:] + [S(HARRAN, "Gen.11.31")] + SYRIA_N[::-1] +
             [S(SHECHEM, "Gen.12.6"), S(BETHEL, "Gen.12.8"), S(BEERSHEBA, via=True, n="The Negev"), W(31.05, 33.2),
              S(None, "Gen.12.10", n="Egypt", ll=EGYPT), W(31.05, 33.2), S(BETHEL, "Gen.13.3"), S("ob:aeb9e97", "Gen.13.18"),
              S("687907", "Gen.20.1"), S(BEERSHEBA, "Gen.21.31"), S("ob:adaf385", "Gen.22.2"), S(BEERSHEBA, "Gen.22.19"),
              S(HEBRON, "Gen.23.2")]},
    {"id": "jacob", "g": "ot", "t": "Jacob", "sub": "Genesis 28–35, 46 · c. 1850 BC", "year": -1850, "col": "#c2185b",
     "refs": ["Gen.28", "Gen.29", "Gen.31", "Gen.32", "Gen.33", "Gen.35", "Gen.46"],
     "path": [S(BEERSHEBA, "Gen.28.10"), S(BETHEL, "Gen.28.19")] + SYRIA_N[::-1][1:] + [S(HARRAN, "Gen.29.4")] + SYRIA_N[2:0:-1] + [W(33.0, 36.2),
              S("ob:ae73b90", "Gen.31.21"), S("ob:ae5bfe9", "Gen.32.2"), S("ob:a8a9ff9", "Gen.32.30", n="Penuel"), S("ob:a0905b5", "Gen.33.17"),
              S(SHECHEM, "Gen.33.18"), S(BETHEL, "Gen.35.6"), S(BETHLEHEM, "Gen.35.19", n="Ephrath (Bethlehem)"), S(HEBRON, "Gen.35.27"),
              S(BEERSHEBA, "Gen.46.1"), W(31.05, 33.2), S("ob:a60f092", "Gen.46.28")]},
    {"id": "exodus", "g": "ot", "t": "The Exodus and the wilderness", "sub": "Exodus 12 – Joshua 4 · c. 1446 or 1260 BC", "year": -1300,
     "col": "#b8860b", "refs": ["Exod.12", "Exod.14", "Exod.15", "Exod.16", "Exod.17", "Exod.19", "Num.13", "Num.20", "Num.21", "Num.33", "Deut.34", "Josh.3"],
     "note": "The traditional southern route, with Sinai at Jebel Musa. Where the sea was crossed, and where Sinai is, are not known; other routes are proposed.",
     "path": [S("905314398", "Exod.12.37"), S("ob:aa28709", "Exod.12.37"), S(None, "Exod.14.22", n="Crossing of the sea", ll=[30.0, 32.56]),
              S("746778", "Exod.15.23"), S("746713", "Exod.15.27"), S(None, "Exod.16.1", n="Wilderness of Sin", ll=[28.95, 33.25]),
              S("746805", "Exod.17.1"), S(SINAI, "Exod.19.1", n="Mount Sinai"), W(29.2, 34.4), S("687868", "Num.13.26"),
              S("ob:ad8027f", "Num.20.22"), S("746700", "Num.33.35"), W(30.3, 35.55), W(31.0, 35.75), S("697654", "Num.33.45"),
              S("697662", "Num.21.25"), S("697721", "Deut.34.1"), S("ob:ab94aea", "Josh.4.19"), S("687917", "Josh.6.1")]},
    {"id": "david", "g": "ot", "t": "David fleeing Saul", "sub": "1 Samuel 19–27 · c. 1015 BC", "year": -1015, "col": "#2e6f40",
     "refs": ["1Sam.19", "1Sam.21", "1Sam.22", "1Sam.23", "1Sam.24", "1Sam.25", "1Sam.26", "1Sam.27"],
     "path": [S("749935552", "1Sam.19.12"), S("ob:a6d57ed", "1Sam.19.18"), S("ob:afdda14", "1Sam.21.1"), S("889522884", "1Sam.21.10"),
              S("ob:af82614", "1Sam.22.1"), S("ob:ac702f1", "1Sam.22.3"), S("ob:ad9df93", "1Sam.23.5"), S("688047", "1Sam.23.14"),
              S("687965", "1Sam.23.24"), S("ob:a51df0e", "1Sam.24.1"), S("687875", "1Sam.25.2"), S("688047", "1Sam.26.1"),
              S("889522884", "1Sam.27.2"), S("ob:a0ed7ff", "1Sam.27.6")]},
    {"id": "elijah", "g": "ot", "t": "Elijah", "sub": "1 Kings 17–19, 2 Kings 2 · c. 860 BC", "year": -860, "col": "#9c2b2b",
     "refs": ["1Kgs.17", "1Kgs.18", "1Kgs.19", "2Kgs.2"],
     "note": "The brook Cherith (1 Kgs 17:3) is not located, and is left out.",
     "path": [S("ob:a4199a1", "1Kgs.17.1"), S("678374", "1Kgs.17.9"), S("678084", "1Kgs.18.19"), S("ob:ae0bf4a", "1Kgs.18.46"),
              S(BEERSHEBA, "1Kgs.19.3"), S(SINAI, "1Kgs.19.8", n="Horeb"), W(29.6, 34.9), S("ob:a5a1bdd", "1Kgs.19.16"),
              S("ob:a6399b3", "2Kgs.2.1"), S(BETHEL, "2Kgs.2.2"), S("687917", "2Kgs.2.4"), S("ob:a6e060d", "2Kgs.2.7", n="The Jordan")]},
    {"id": "jonah", "g": "ot", "t": "Jonah", "sub": "Jonah 1–3 · c. 770 BC", "year": -770, "col": "#1f7a8c",
     "refs": ["Jonah.1", "Jonah.2", "Jonah.3", "2Kgs.14"],
     "note": "Tarshish is shown at Tartessos in Spain, one usual reading; Jonah never reached it. Where the fish left him is not said.",
     "path": [S("ob:ac51cec", "2Kgs.14.25"), S(JOPPA, "Jonah.1.3"), S(None, "Jonah.1.4", n="The storm", ll=[32.4, 33.4], by="sea"),
              W(32.9, 30.5, by="sea"), S("ob:a5f43dd", "Jonah.1.3", via=True, by="sea"), S(None, "Jonah.2.10", n="Cast up on the shore", via=True, ll=[32.4, 34.86], by="sea"),
              W(33.51, 36.31)] + SYRIA_N[2:] + [W(36.83, 38.01), S(HARRAN, via=True), W(36.6, 41.0), S(NINEVEH, "Jonah.3.3")]},
    {"id": "exile", "g": "ot", "t": "Exile to Babylon", "sub": "2 Kings 25, Jeremiah 39 & 52 · 586 BC", "year": -586, "col": "#455a64",
     "refs": ["2Kgs.24", "2Kgs.25", "Jer.39", "Jer.52"],
     "path": [S(JERUSALEM, "2Kgs.25.4"), S(JERICHO, "2Kgs.25.5"), W(32.2, 35.55), W(33.0, 35.9), W(33.51, 36.31), S("431124909", "2Kgs.25.6"),
              W(35.13, 36.75), W(36.2, 37.16)] + EUPHRATES_DOWN + [S(BABYLON, "2Kgs.25.11")]},
    {"id": "return", "g": "ot", "t": "Return from exile", "sub": "Ezra 1–8, Nehemiah 2 · 538–445 BC", "year": -458, "col": "#6d8b3a",
     "refs": ["Ezra.1", "Ezra.7", "Ezra.8", "Neh.2"],
     "note": "The river Ahava (Ezra 8:15) is near Babylon; the way back is not told, and the line follows the usual road up the Euphrates.",
     "path": [S(BABYLON, "Ezra.1.11"), S("ob:a6c3859", "Ezra.8.15", via=True)] + EUPHRATES_DOWN[::-1] +
             [W(36.2, 37.16), W(35.13, 36.75), W(33.51, 36.31), W(33.0, 35.9), W(32.2, 35.55), S(JERICHO, via=True), S(JERUSALEM, "Ezra.8.32")]},
]
APOSTLES = [
    {"id": "philip", "g": "apostles", "t": "Philip", "sub": "Acts 8 · c. AD 34", "year": 34, "col": "#00838f", "refs": ["Acts.8", "Acts.21"],
     "path": [S(JERUSALEM, "Acts.8.1"), S(SAMARIA, "Acts.8.5"), S(JERUSALEM, via=True), S(None, "Acts.8.26", n="The road to Gaza", ll=[31.6, 34.85]),
              S("687838", "Acts.8.40", n="Azotus (Ashdod)"), S("687953", via=True, n="Lydda"), S(JOPPA, via=True), S(CAESAREA, "Acts.8.40")]},
    {"id": "peter", "g": "apostles", "t": "Peter", "sub": "Acts 8–12, Galatians 2 · c. AD 34–48", "year": 40, "col": "#283593",
     "refs": ["Acts.8", "Acts.9", "Acts.10", "Acts.11", "Acts.12", "Gal.2"],
     "path": [S(JERUSALEM, "Acts.8.14"), S(SAMARIA, "Acts.8.14"), S(JERUSALEM, "Acts.8.25"), S("687953", "Acts.9.32", n="Lydda"),
              S(JOPPA, "Acts.9.38"), S(CAESAREA, "Acts.10.24"), S(JERUSALEM, "Acts.11.2"), S(CAESAREA, "Acts.12.19", via=True),
              W(33.27, 35.22), W(34.0, 35.62), W(34.9, 35.9), S(ANTIOCH, "Gal.2.11")]},
]
GREEKS = [
    {"id": "anabasis", "g": "greek", "t": "Xenophon: the march of the Ten Thousand", "sub": "Xenophon, Anabasis · 401–399 BC", "year": -400,
     "col": "#a04000", "refs": [ANAB(str(i)) for i in range(1, 8)],
     "note": "Cunaxa, Thapsacus and the pass over the Kurdish mountains are not exactly located.",
     "path": [S("550867", ANAB("1.2")), S("638811", ANAB("1.2")), S("638751", ANAB("1.2"), n="Celaenae"), S("609564", ANAB("1.2"), n="Tyriaeum"),
              S(ICONIUM, ANAB("1.2")), S(TYANA, ANAB("1.2"), n="Dana (Tyana)"), W(37.28, 34.8), S(TARSUS, ANAB("1.2")),
              S(ISSUS, ANAB("1.4")), S("658541", ANAB("1.4"), n="Myriandus"), W(36.2, 37.16), S(None, ANAB("1.4"), n="Thapsacus", ll=[35.95, 38.75]),
              W(34.45, 40.95), W(33.4, 43.6), S(None, ANAB("1.8"), n="Cunaxa", ll=[33.33, 44.12]), S("894056", ANAB("2.4")),
              S("894019", ANAB("3.4"), n="Larisa (Nimrud)"), S(NINEVEH, ANAB("3.4"), n="Mespila (Nineveh)"), W(37.2, 42.6),
              S(None, ANAB("4.3"), n="River Centrites", ll=[37.93, 41.9]), W(39.0, 42.3), W(39.9, 41.3), W(40.5, 40.5),
              S(None, ANAB("4.7"), n="Mount Theches: “Thalatta!”", ll=[40.7, 39.85]), S("857359", ANAB("4.8"), n="Trapezus"),
              S("857185", ANAB("5.3"), n="Cerasus", by="sea"), S("857200", ANAB("5.5"), by="sea"), S("857321", ANAB("6.1"), by="sea"),
              S("844944", ANAB("6.2"), n="Heraclea", by="sea"), S("511285", ANAB("6.4"), n="Calpe", by="sea"),
              S("520995", ANAB("6.6")), S("520985", ANAB("7.1"), by="sea"), W(41.0, 27.5), S("501570", ANAB("7.8"), n="Lampsacus"),
              S("550812", ANAB("7.8"))]},
    {"id": "herodotus", "g": "greek", "t": "Herodotus: places he says he saw", "sub": "Herodotus, Histories · c. 450 BC", "year": -450,
     "col": "#6a1b9a", "refs": [HDT("2"), HDT("4")],
     "note": "Herodotus doesn’t say in what order he travelled. The line joins the places where he says he went or saw something himself, starting from Halicarnassus, his home.",
     "path": [S("599636", HDT("1.0")), W(31.45, 30.35, by="sea"), S("727117", HDT("2.3")), S("736963", HDT("2.99")),
              S("786017", HDT("2.143")), S("786021", HDT("2.29")), S("736963", via=True), W(31.45, 31.0), S("ob:a160272", HDT("2.44"), by="sea"),
              S("501634", HDT("2.44"), n="Thasos", by="sea"), S("857275", HDT("2.104"), n="Colchis (Phasis)", by="sea"),
              S("226546", HDT("4.81"), n="Olbia (Borysthenes)", by="sea"), S(ATHENS, HDT("5.77"), by="sea"),
              S("540726", HDT("1.51")), S("530843", HDT("2.55")), W(39.35, 20.3), S("452457", via=True, n="Thurii", by="sea")]},
    {"id": "alexander", "g": "greek", "t": "Alexander the Great", "sub": "Arrian, Anabasis of Alexander · 334–323 BC", "year": -330,
     "col": "#c62828", "refs": [ARR(str(i)) for i in range(1, 8)],
     "note": "Places east of Persia are shown where they are usually put; several (Aornos, the crossing of the Hydaspes, Patala) are disputed.",
     "path": [S("491687", ARR("1.1"), n="Pella"), S("501609", ARR("1.11")), S("550595", ARR("1.11"), by="sea"),
              S("800531031", ARR("1.13"), n="Granicus"), S("550867", ARR("1.17")), S(EPHESUS, ARR("1.17")), S("599799", ARR("1.18")),
              S("599636", ARR("1.20")), W(36.9, 30.7), S("609393", ARR("1.29")), S(TYANA, via=True), W(37.28, 34.8), S(TARSUS, ARR("2.4")),
              S(ISSUS, ARR("2.7")), S("ob:a160272", ARR("2.16")), S("687902", ARR("2.26")), S("736963", ARR("3.1")),
              S("727070", ARR("3.1")), S("716520", ARR("3.3"), n="Siwa (Ammon)"), S("736963", ARR("3.5")), S("ob:a160272", ARR("3.6")),
              W(36.2, 37.16), S(None, ARR("3.7"), n="Thapsacus", ll=[35.95, 38.75]), S("874478", ARR("3.8")), S(BABYLON, ARR("3.16")),
              S(SUSA, ARR("3.16")), S(None, ARR("3.18"), n="Persian Gates", ll=[30.65, 51.6]), S(PERSEPOLIS, ARR("3.18")),
              S(ECBATANA, ARR("3.19")), S(None, ARR("3.20"), n="Caspian Gates", ll=[35.6, 52.2]), S(None, ARR("3.25"), n="Hecatompylus", ll=[36.13, 54.4]),
              S(None, ARR("3.25"), n="Alexandria of the Arians (Herat)", ll=[34.35, 62.19]), S(None, ARR("3.28"), n="Alexandria in Arachosia (Kandahar)", ll=[31.6, 65.7]),
              S(None, ARR("3.28"), n="Alexandria in the Caucasus", ll=[35.0, 69.2]), S(None, ARR("3.29"), n="Bactra", ll=[36.76, 66.9]),
              S(None, ARR("3.30"), n="Maracanda (Samarkand)", ll=[39.65, 66.97]), S(None, ARR("4.1"), n="Alexandria Eschate", ll=[40.28, 69.62]),
              S(None, ARR("4.22"), n="Bactra", ll=[36.76, 66.9], via=True), S(None, ARR("4.22"), n="Alexandria in the Caucasus", ll=[35.0, 69.2], via=True),
              S(None, ARR("4.28"), n="Aornos", ll=[34.6, 72.6]), S(None, ARR("5.3"), n="Taxila", ll=[33.75, 72.83]),
              S(None, ARR("5.9"), n="Battle of the Hydaspes", ll=[32.9, 73.7]), S(None, ARR("5.25"), n="The Hyphasis: the army turns back", ll=[31.9, 75.3]),
              S(None, ARR("6.1"), n="Down the Hydaspes and the Indus", ll=[32.0, 72.4], via=True), W(30.3, 71.0), W(28.0, 69.4),
              S(None, ARR("6.17"), n="Patala", ll=[25.4, 68.4]), W(25.6, 66.6), S(None, ARR("6.24"), n="Through Gedrosia", ll=[25.8, 62.5], via=True),
              S(None, ARR("6.24"), n="Pura", ll=[27.2, 60.7]), S(None, ARR("6.28"), n="Carmania", ll=[28.0, 57.2]),
              S("922693", ARR("6.29")), S(PERSEPOLIS, ARR("6.30")), S(SUSA, ARR("7.4")), S("894056", ARR("7.8")), S(ECBATANA, ARR("7.14")),
              S(BABYLON, ARR("7.16"))]},
]
ROMANS = [
    {"id": "hannibal", "g": "roman", "t": "Hannibal’s march on Italy", "sub": "Polybius 3 · 218–216 BC", "year": -217, "col": "#e65100",
     "refs": [POLYB("3")],
     "note": "Which pass Hannibal took over the Alps is not known; the line crosses near the Col du Clapier, one of the proposed passes.",
     "path": [S("265849", POLYB("3.33"), n="New Carthage"), S("266021", POLYB("3.17"), via=True), S("246418", POLYB("3.35"), n="The Ebro"),
              S(None, POLYB("3.35"), n="The Pyrenees", ll=[42.45, 2.9]), S("148142", via=True), S(None, POLYB("3.42"), n="Crossing the Rhône", ll=[43.95, 4.7]),
              W(44.9, 5.1), W(45.2, 5.9), S(None, POLYB("3.50"), n="Over the Alps", ll=[45.2, 6.9]), S("383580", POLYB("3.60"), n="Taurini (Turin)"),
              S("383799", POLYB("3.65"), n="Battle of the Ticinus", ll=[45.2, 8.95]), S("383802", POLYB("3.72"), n="Battle of the Trebia", ll=[45.0, 9.6]),
              W(44.3, 10.9), S(None, POLYB("3.79"), n="Marshes of the Arno", ll=[43.75, 10.95]), S("413347", POLYB("3.84"), n="Battle of Lake Trasimene"),
              W(42.6, 13.6), W(41.8, 15.3), S("442523", POLYB("3.113"), n="Battle of Cannae")]},
    {"id": "caesar", "g": "roman", "t": "Caesar in Gaul", "sub": "Caesar, Gallic War · 58–52 BC", "year": -55, "col": "#ad1457",
     "refs": [BG(str(i)) for i in range(1, 8)],
     "note": "Only the main campaigns are drawn, year by year; Caesar went back to northern Italy most winters.",
     "path": [S("177528", BG("1.7"), n="Genava (Geneva)"), S("177473", BG("1.23")), S("177657", BG("1.38")),
              S(None, BG("1.53"), n="Battle with Ariovistus", ll=[47.85, 7.3]), S(None, BG("2.9"), n="The Aisne (Bibrax)", ll=[49.42, 3.88]),
              S("109299", BG("2.19"), n="Battle of the Sabis", ll=[50.27, 3.98]), S(None, BG("4.17"), n="Bridge over the Rhine", ll=[50.43, 7.45]),
              S("109008", BG("4.21"), n="Portus Itius (Boulogne)"), S(None, BG("4.23"), n="Landing in Britain", ll=[51.22, 1.4], by="sea"),
              S("109008", BG("5.2"), n="Portus Itius (Boulogne)", by="sea"), S(None, BG("5.9"), n="Second landing", ll=[51.22, 1.4], by="sea"), S(None, BG("5.18"), n="Over the Thames", ll=[51.45, -0.4]),
              S(None, via=True, n="Back to the ships", ll=[51.22, 1.4]), S("109008", via=True, n="Portus Itius (Boulogne)", by="sea"), S("108945", BG("6.44")), S("138207", BG("7.13")),
              S(None, BG("7.36"), n="Gergovia", ll=[45.71, 3.12]), S("177434", BG("7.68"))]},
]

# How each route is known, and how it is dated: shown when a route or a leg of it is tapped.
HOW = {
    "paul0": "Acts 9 and 11–12, with Paul’s own account in Galatians 1–2. His conversion is usually put c. AD 33–34, counting back the “three years” and “fourteen years” of Gal 1:18 and 2:1.",
    "paul1": "Luke tells it stop by stop in Acts 13–14. No date is given: it falls between Herod Agrippa’s death (AD 44, Acts 12:23) and the council at Jerusalem (Acts 15, c. AD 49).",
    "paul2": "Acts 15:36–18:22, told in the first person (“we”) from Troas on (Acts 16:10). Dated by Claudius’ expulsion of the Jews from Rome (Acts 18:2, AD 49) and by Gallio, proconsul of Achaia (Acts 18:12), whose year in office (AD 51–52) is fixed by an inscription found at Delphi.",
    "paul3": "Acts 18:23–21:17, with the “we” passages from Philippi on (Acts 20:5), and the letters Paul wrote on the way (1 and 2 Corinthians, Romans). About three years at Ephesus (Acts 20:31); he reached Jerusalem for Pentecost (Acts 20:16), c. AD 57.",
    "paul4": "Acts 27–28, an eyewitness “we” account full of sailing detail. Dated by Festus’ arrival as governor (Acts 25:1, c. AD 59): they sailed after the Fast in October (Acts 27:9) and wintered three months on Malta (Acts 28:11).",
    "jesus1": "Matthew 2 and Luke 2, which tell different parts of the story. Herod the Great died in 4 BC (Josephus), so the birth is usually put c. 6–4 BC.",
    "jesus2": "Mark 1, Matthew 3–4, Luke 3–4 and John 1–2. Luke 3:1 dates John the Baptist’s preaching to the 15th year of Tiberius (AD 28/29, or 27 counted from his co-regency).",
    "jesus3": "Only John (2–4) tells this early ministry in Judea and the journey through Samaria; Luke 4 the visit to Nazareth. The “forty-six years” of building the temple (John 2:20) point to AD 27/28.",
    "jesus4": "Mark 1–6, with Matthew and Luke. The Gospels group these events by theme as much as by time, so the order is one usual harmony.",
    "jesus5": "Mark 7–9 and Matthew 15–17: the only journeys outside Jewish lands. The order is Mark’s.",
    "jesus6": "Luke 9:51–19 (a long journey with few place names) and John 7–12 (visits to Jerusalem for the feasts). The crucifixion is usually dated AD 30 or 33.",
    "jesus7": "Luke 24, John 20–21, Matthew 28 and Acts 1; each tells the appearances in Jerusalem and Galilee differently.",
    "abraham": "Genesis 11:31–25. The dates are traditional, counted back from the Exodus with the ages given in Genesis; the stories give no outside date.",
    "jacob": "Genesis 28–35 and 46. The dates are traditional, as for Abraham.",
    "exodus": "Exodus 12–19, Numbers 10–36 (with the list of camps in Numbers 33), Deuteronomy and Joshua 3–6. 1 Kings 6:1 (480 years before Solomon’s temple) gives c. 1446 BC; many prefer c. 1260 BC, from the city Rameses (Exod 1:11).",
    "david": "1 Samuel 19–27. David began to reign c. 1010 BC (his 40 years counted back from Solomon), a few years after his flight from Saul.",
    "elijah": "1 Kings 17–19 and 2 Kings 2, in the reign of Ahab (c. 874–853 BC; Assyrian records put Ahab at the battle of Qarqar in 853 BC).",
    "jonah": "The book of Jonah; 2 Kings 14:25 places the prophet in the reign of Jeroboam II (c. 786–746 BC).",
    "exile": "2 Kings 25, Jeremiah 39 and 52. The fall of Jerusalem is dated 587/586 BC from the Babylonian Chronicles and the years of the kings.",
    "return": "Ezra 1–8 and Nehemiah 2. Cyrus’ decree (Ezra 1:1) is 538 BC; Ezra came in the 7th year of Artaxerxes (Ezra 7:7, 458 BC), Nehemiah in his 20th (Neh 2:1, 445 BC).",
    "philip": "Acts 8:4–40, after the death of Stephen (Acts 8:1), a few years after the crucifixion.",
    "peter": "Acts 8–12 and Galatians 2:11. Herod Agrippa died in AD 44 (Acts 12:23, Josephus); the quarrel at Antioch came after the council at Jerusalem, c. AD 49.",
    "anabasis": "Xenophon’s own account: he marched with the Greek mercenaries and led the retreat. Dated by the battle of Cunaxa, 401 BC.",
    "herodotus": "Herodotus’ own words in the Histories, where he says he went somewhere or saw something himself. His travels fall c. 460–430 BC.",
    "alexander": "Arrian’s Anabasis (2nd century AD), written from the histories of Ptolemy and Aristobulus, who marched with Alexander. He crossed into Asia in 334 BC and died at Babylon in June 323 BC (Babylonian records).",
    "hannibal": "Polybius book 3, written some 70 years later from earlier histories, after walking the route over the Alps himself (3.48). From New Carthage in 218 BC to Cannae in 216 BC.",
    "caesar": "Caesar’s own Gallic War, a book for each year, 58–52 BC. Where several of the battles were fought is argued over.",
}
# Dates and notes for single stops: (route, the stop's verse or passage) -> note. The first stop with that verse gets it.
NOTES = {
    ("paul0", "Acts.9.26"): "Three years after his conversion (Gal 1:18).",
    ("paul0", "Acts.11.26"): "A whole year teaching at Antioch with Barnabas (Acts 11:26); here the disciples are first called Christians.",
    ("paul1", "Acts.13.13"): "John Mark leaves them here and goes back to Jerusalem (Acts 13:13).",
    ("paul1", "Acts.14.6"): "Paul is stoned at Lystra and left for dead (Acts 14:19).",
    ("paul1", "Acts.14.26"): "They stay “no little time” at Antioch (Acts 14:28).",
    ("paul2", "Acts.16.8"): "The vision of the man of Macedonia (Acts 16:9); the narrator’s “we” begins (16:10).",
    ("paul2", "Acts.16.11"): "A night at Samothrace and Neapolis the next day: two days’ sail with the wind (Acts 16:11). The return took five (20:6).",
    ("paul2", "Acts.17.10"): "Sent away by night from Thessalonica after three sabbaths there (Acts 17:2, 10).",
    ("paul2", "Acts.17.15"): "The speech on the Areopagus (Acts 17:22).",
    ("paul2", "Acts.18.1"): "A year and six months at Corinth (Acts 18:11), c. AD 50–52. Gallio was proconsul (18:12) in AD 51–52.",
    ("paul2", "Acts.18.19"): "A short stay; Priscilla and Aquila stay on at Ephesus (Acts 18:19–21).",
    ("paul3", "Acts.19.1"): "Two years and three months at Ephesus (Acts 19:8, 10), “three years” in all (20:31), c. AD 53–56. 1 Corinthians is written here.",
    ("paul3", "Acts.20.2"): "Three months in Greece (Acts 20:3), the winter of AD 56/57; Romans is written from Corinth.",
    ("paul3", "Acts.20.6"): "Sails after the days of Unleavened Bread, spring AD 57 (Acts 20:6).",
    ("paul3", "Acts.20.13"): "Paul walks from Troas to Assos while the others sail round (Acts 20:13).",
    ("paul3", "Acts.21.15"): "In time for Pentecost (Acts 20:16), AD 57; Paul is arrested in the temple (Acts 21:33).",
    ("paul4", "Acts.27.8"): "“The Fast” (the Day of Atonement, in October) was already past (Acts 27:9).",
    ("paul4", "Acts.27.16"): "Fourteen days adrift in the storm (Acts 27:27).",
    ("paul4", "Acts.28.1"): "Three months on Malta (Acts 28:11), the winter of AD 59/60.",
    ("paul4", "Acts.28.16"): "Two whole years under guard in his own rented house (Acts 28:30), AD 60–62.",
    ("jesus1", "Matt.2.14"): "In Egypt until Herod died (Matt 2:15), 4 BC.",
    ("jesus1", "Luke.2.42"): "At twelve years old (Luke 2:42), c. AD 7–8.",
    ("jesus2", "Matt.4.1"): "Forty days in the wilderness (Matt 4:2).",
    ("jesus2", "John.2.1"): "The wedding at Cana, the first sign (John 2:11).",
    ("jesus3", "John.2.13"): "Passover: the first of the three Passovers in John (2:13, 6:4, 11:55).",
    ("jesus3", "John.4.5"): "The Samaritan woman at Jacob’s well; two days there (John 4:40).",
    ("jesus4", "Mark.5.1"): "The man with a legion of demons (Mark 5:1–20). Mark has Gerasenes, Matthew Gadarenes, some manuscripts Gergesenes.",
    ("jesus4", "Luke.9.10"): "The feeding of the five thousand, near Passover (John 6:4).",
    ("jesus5", "Mark.8.27"): "Peter’s confession (Mark 8:29); the transfiguration six days later (9:2).",
    ("jesus6", "John.7.10"): "The Feast of Tabernacles, in the autumn (John 7:2).",
    ("jesus6", "John.10.40"): "After the Feast of Dedication, in winter (John 10:22).",
    ("jesus6", "John.11.17"): "Lazarus raised (John 11:43).",
    ("jesus6", "John.12.1"): "Six days before Passover (John 12:1).",
    ("jesus6", "Mark.11.11"): "The entry into Jerusalem; crucified that Passover week, AD 30 or 33.",
    ("jesus7", "Luke.24.13"): "Emmaus is 60 stadia (about 11 km) from Jerusalem (Luke 24:13).",
    ("jesus7", "Acts.1.12"): "Forty days after the resurrection (Acts 1:3).",
    ("abraham", "Gen.12.6"): "Abram is 75 when he leaves Harran (Gen 12:4).",
    ("jacob", "Gen.29.4"): "Twenty years with Laban (Gen 31:38).",
    ("exodus", "Exod.19.1"): "In the third month after leaving Egypt (Exod 19:1); about a year at Sinai (Num 10:11).",
    ("exodus", "Num.13.26"): "The spies are sent out; 38 years in the wilderness from here (Deut 2:14).",
    ("exodus", "Deut.34.1"): "Moses dies on Nebo, seeing the land (Deut 34).",
    ("david", "1Sam.24.1"): "David spares Saul in the cave (1 Sam 24).",
    ("david", "1Sam.27.6"): "A year and four months among the Philistines (1 Sam 27:7).",
    ("elijah", "1Kgs.18.19"): "The contest with the prophets of Baal (1 Kgs 18).",
    ("elijah", "1Kgs.19.8"): "Forty days and nights to Horeb (1 Kgs 19:8).",
    ("jonah", "Jonah.3.3"): "“A great city, three days’ journey across” (Jonah 3:3).",
    ("exile", "2Kgs.25.6"): "Zedekiah is judged and blinded at Riblah (2 Kgs 25:6–7), 586 BC.",
    ("return", "Ezra.8.32"): "Ezra’s journey took four months (Ezra 7:9), 458 BC.",
    ("anabasis", "1.8"): "Battle of Cunaxa, 401 BC: Cyrus is killed.",
    ("anabasis", "4.7"): "“Thalatta, thalatta!”: the sea at last (4.7.24).",
    ("alexander", "1.13"): "Battle of the Granicus, 334 BC.",
    ("alexander", "2.7"): "Battle of Issus, 333 BC.",
    ("alexander", "3.8"): "Battle of Gaugamela, 1 October 331 BC.",
    ("alexander", "7.16"): "Alexander dies at Babylon, June 323 BC (7.25–28).",
    ("hannibal", "3.50"): "Over the Alps in fifteen days (3.56), autumn 218 BC.",
    ("hannibal", "3.84"): "Lake Trasimene, June 217 BC.",
    ("hannibal", "3.113"): "Cannae, 2 August 216 BC.",
    ("caesar", "1.7"): "58 BC: the Helvetii try to cross into Gaul.",
    ("caesar", "4.23"): "55 BC: the first landing in Britain.",
    ("caesar", "7.68"): "52 BC: the siege of Alesia; Vercingetorix surrenders.",
}


def main():
    sea = Sea()
    P = json.load(open(DATA / "places.json", encoding="utf-8"))["p"]
    ob = json.load(open(DATA / "refs.json", encoding="utf-8")).get("ob", {})
    by_id = {r[0]: r for r in P}
    out = []
    for group, routes in (("paul", PAUL), ("jesus", JESUS), (None, OT), (None, APOSTLES), (None, GREEKS), (None, ROMANS)):
        for r in routes:
            stops, legs, prev = [], [], None
            for x in r["path"]:
                ll = x["ll"]
                if x["k"] == "s":
                    pid = x["p"]
                    if pid and pid not in by_id and pid.startswith("ob:"):
                        pid = ob.get(pid[3:], pid)          # an OpenBible place joined to Pleiades
                    row = by_id.get(pid) if pid else None
                    if pid and not row:
                        raise SystemExit(f"{r['id']}: no place {x['p']}")
                    ll = x["ll"] or [row[2], row[3]]
                    s = {"n": x["n"] or row[1], "ll": [round(ll[0], 4), round(ll[1], 4)]}
                    if row: s["p"] = pid
                    if isinstance(x["v"], dict): s.update(x["v"])      # a passage of a Greek or Latin work
                    elif x["v"]: s["v"] = x["v"]
                    if x["via"]: s["via"] = 1
                    key = x["v"] if isinstance(x["v"], str) else x["v"] and x["v"]["r"]
                    if (r["id"], key) in NOTES: s["d"] = NOTES.pop((r["id"], key))
                if prev is not None:                   # a leg: from one stop to the next, one way of going
                    i = len(stops) - 1
                    if not legs or legs[-1]["by"] != x["by"] or legs[-1]["i"] != i:
                        legs.append({"by": x["by"], "i": i, "c": [prev]})
                    if x["by"] == "sea":
                        legs[-1]["c"].extend(sea.route(prev, ll))
                    legs[-1]["c"].append(ll)
                if x["k"] == "s": stops.append(s)
                prev = [round(ll[0], 4), round(ll[1], 4)]
            o = {k: r[k] for k in ("id", "t", "sub", "year", "col", "refs")}
            o["g"] = group or r["g"]
            if r.get("note"): o["note"] = r["note"]
            o["how"] = HOW[r["id"]]
            o["stops"] = stops
            o["legs"] = [dict({"i": l["i"], "c": l["c"]}, **({"sea": 1} if l["by"] in ("sea", "boat") else {})) for l in legs]
            out.append(o)
    data = {"groups": [{"id": "paul", "t": "Paul’s journeys"}, {"id": "jesus", "t": "Jesus’ travels"},
                       {"id": "ot", "t": "Old Testament journeys"}, {"id": "apostles", "t": "Philip and Peter"},
                       {"id": "greek", "t": "Xenophon, Herodotus, Alexander"}, {"id": "roman", "t": "Hannibal and Caesar"}], "routes": out,
            "src": "Routes drawn by hand from the Bible and the ancient historians; places from Pleiades and OpenBible.info."}
    if NOTES: raise SystemExit(f"notes for no stop: {list(NOTES)}")
    (DATA / "journeys.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {DATA / 'journeys.json'}: {len(out)} routes")


if __name__ == "__main__":
    main()
