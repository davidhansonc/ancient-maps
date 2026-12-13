# Ancient Maps

A map of the ancient Near East and the Greek and Roman world, from Spain and Britain to Persia, built from open data.
It goes with the three reading apps: Greek Bible, Greek Reader and ANE Reader.

- **28,000 places** from the [Pleiades](https://pleiades.stoa.org) gazetteer, each with its Greek, Latin, Hebrew,
  Akkadian and other ancient names, dates, description and connected places.
- **1,300 Bible places** from [OpenBible.info](https://www.openbible.info/geo/), joined to Pleiades where they are the
  same place, each with every verse that names it.
- **1,900 places cited in Greek and Latin texts** (Strabo, Pausanias, Herodotus, Thucydides, Polybius, Josephus ...),
  from the references in Pleiades.
- **Roman roads, aqueducts, canals and walls**, and **empires and provinces** (Persia, Alexander, the Hasmoneans, Herod,
  the Roman Republic and Empire at several dates) from the [Ancient World Mapping Center](https://github.com/AWMC/geodata).
- **Journeys**, each one on or off from the menu: Paul (his early years, three journeys and the voyage to Rome), Jesus
  (seven episodes), Abraham, Jacob, the Exodus, David fleeing Saul, Elijah, Jonah, the exile and the return, Philip and
  Peter; and, from the Greek and Latin historians, Xenophon's march of the Ten Thousand, Herodotus, Alexander, Hannibal
  and Caesar in Gaul. A route lists its stops with the verse or passage for each, which opens in the reading apps.
  Voyages are drawn round the coasts. Tapping a stretch of a line opens that leg: from and to, by land or sea, its
  length, dates, the verses or passages, and how we know (the sources and how they are dated). A key on the map shows
  the colours of the journeys that are on. Bible references open in Greek Bible, Greek texts in Greek Reader, and
  Caesar's Latin on Perseus (none of the apps has it).
- **Dictionary articles** when you tap a place: the Tyndale Open Bible Dictionary's article on about 780 Bible places
  (from the Aquifer Open Bible Dictionary), and William Smith's *Dictionary of Greek and Roman Geography* (1854, from
  Perseus) on about 2,900 places from Spain to Persia. Verses in them open in Greek Bible or ANE Reader, Greek authors
  in Greek Reader, Latin ones on Perseus.
- A **time bar** (3000 BC to AD 640) that shows the places attested in a year, and can switch the empire shown with it.
- Base maps: AWMC's ancient-world tiles, the Digital Atlas of the Roman Empire, OpenTopoMap, or a plain map drawn
  from Natural Earth that works offline.

## Links with the other apps

The place sheet opens verses and passages in the other apps:

| App | Link | Numbering |
| --- | --- | --- |
| Greek Bible | `greekbible://open?ref=John.4.5` | English (OSIS) |
| ANE Reader | `anereader://goto?q=GEN 12:6` (opens its Go to list: every version and manuscript of the verse) | Hebrew (New Testament: English) |
| Greek Reader | `greekreader://cite?w=tlg0099.tlg001&r=17.3.8` | the text's own |

All three take these links on Android and on the Mac. The Mac apps are the .dmg files on each repository's `app`
release: `greek-bible.dmg`, `greek-reader-mac.dmg`, `ane-reader-mac.dmg` (this app's is `Ancient-Maps.dmg` on the
`mac` release). If an app isn't installed, the map says so.

The other apps open the map with `ancientmaps://open?...` (in a browser, the same after `#`):

| Parameter | Shows |
| --- | --- |
| `place=579885` | a Pleiades place (or `ob:` + an OpenBible id) |
| `q=Ephesus` | a place by name, in English, Greek, Latin or Hebrew |
| `ref=Acts.17` or `ref=Acts.17.22` | the places named in a Bible chapter or verse (English numbering) |
| `w=tlg0525.tlg001&r=1.1` | the places cited in a passage of a Greek or Latin work |
| `journey=paul2` (`&leg=3`) | a journey, or one leg of it (ids in `app/data/journeys.json`: `paul0`–`paul4`, `jesus1`–`jesus7`, `abraham`, `exodus`, `alexander` ...) |
| `ll=37.97,23.72,10`, `year=-586`, `region=gaul` | a view, a year, a region |

A `ref=` link for a chapter that a journey covers (Acts 16, Mark 7, Genesis 12 ...) also draws that journey.

## Layout

```
app/                the app: index.html, app.js, app.css, Leaflet, and data/
  data/places.json  one row per place (what the map draws and searches)
  data/d/NN.json    each place's details, in 64 shards
  data/refs.json    Bible chapter / text passage -> places
  data/layers/      AWMC lines and areas, simplified
  data/basemap.json Natural Earth land, lakes, rivers
  data/journeys.json the journeys (from pipeline/journeys.py)
  data/a/NN.json    dictionary articles by place (Tyndale, Smith), same 64 shards as d/
pipeline/
  fetch.sh          clone the sources into corpora/
  build.py          corpora -> app/data
  basemap.py        Natural Earth -> app/data/basemap.json
  articles.py       Tyndale (Aquifer) and Smith (Perseus) articles -> app/data/a/, matched to the places
  journeys.py       the journeys, by hand: stops, verses and bends -> app/data/journeys.json (voyages routed by sea)
  inputs/           greek-bible-places.json (Greek names and Septuagint verses, from the Greek Bible app),
                    eng_heb.tsv (English -> Hebrew verse numbers, from TVTMS)
android/            the signing key for debug builds and the app icon (make_icon.py)
mac/                the Mac app: Electron around app/ (main.js, preload.js); res/icon.png
.github/workflows/  android.yml (APK -> release "apk"), mac.yml (.dmg -> release "mac"), data.yml (monthly data rebuild)
```

To rebuild the data: `pipeline/fetch.sh && python3 pipeline/build.py && python3 pipeline/basemap.py --ne corpora/natural-earth-vector/geojson && python3 pipeline/articles.py`.
To try it in a browser: `cd app && python3 -m http.server`, then open http://localhost:8000.

See `LICENSES/DATA.md` for the sources and their licenses.
