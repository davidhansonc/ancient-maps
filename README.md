# Ancient Maps

A map of the ancient Near East and the Greek and Roman world, from Spain and Britain to Persia, and of India, China and
Arabia for the world's scriptures, built from open data. It goes with the reading apps Greek Bible and Ancient Texts
(which joins Greek Reader, ANE Reader and World Religion Reader): every text in Ancient Texts can show its places here.

- **28,000 places** from the [Pleiades](https://pleiades.stoa.org) gazetteer, each with its Greek, Latin, Hebrew,
  Akkadian and other ancient names, dates, description and connected places.
- **1,300 Bible places** from [OpenBible.info](https://www.openbible.info/geo/), joined to Pleiades where they are the
  same place, each with every verse that names it.
- **Every text of the Ancient Texts app** (pipeline/texts.py): the places each passage names, read from the English
  translations (and the Chinese of the Chinese classics and Āgamas), for about 9,000 works: Greek and Latin literature,
  the Talmuds, Mishnah, Midrash, Josephus and Philo, Coptic texts, cuneiform texts with English, the Pali Canon,
  the Rigveda, Ramayana and Gita, the Guru Granth Sahib and Dasam Granth, the Qur'an and hadith, the Analects and
  Mencius, the Avesta and the Latter-day Saint scriptures. Also **where 104,000 tablets and scrolls were found** (the
  CDLI and ORACC catalogues, the Dead Sea Scroll caves), where each sura was revealed (Mecca or Medina), and where the
  Talmuds, the Mishnah and the Guru Granth Sahib were compiled. A place's sheet lists the passages that name it and
  the texts found there, and each opens in Ancient Texts.
- **230 places made by hand** (pipeline/inputs/world-places.tsv) for the texts beyond Pleiades and OpenBible: the
  Buddha's India, the epics' and the Vedas' India, the Sikh Gurus' Punjab, the Zhou states of the Chinese classics,
  the Arabia of the Qur'an and hadith, the lands of the Avesta, and the places of the Latter-day Saint scriptures.
- **Roman roads, aqueducts, canals and walls**, and **empires and provinces** (Persia, Alexander, the Hasmoneans, Herod,
  the Roman Republic and Empire at several dates) from the [Ancient World Mapping Center](https://github.com/AWMC/geodata).
- **Journeys**, each one on or off from the menu: Paul (his early years, three journeys and the voyage to Rome), Jesus
  (seven episodes), Abraham, Jacob, the Exodus, David fleeing Saul, Elijah, Jonah, the exile and the return, Philip and
  Peter; and, from the Greek and Latin historians, Xenophon's march of the Ten Thousand, Herodotus, Alexander, Hannibal
  and Caesar in Gaul. A route lists its stops with the verse or passage for each, which opens in the reading apps.
  Voyages are drawn round the coasts. Tapping a stretch of a line opens that leg: from and to, by land or sea, its
  length, dates, the verses or passages, and how we know (the sources and how they are dated). A key on the map shows
  the colours of the journeys that are on. Bible references open in Greek Bible, Greek and Latin texts in Ancient Texts.
- **Dictionary articles** when you tap a place: the Tyndale Open Bible Dictionary's article on about 780 Bible places
  (from the Aquifer Open Bible Dictionary), and William Smith's *Dictionary of Greek and Roman Geography* (1854, from
  Perseus) on about 2,900 places from Spain to Persia. Verses in them open in Greek Bible or Ancient Texts, Greek and
  Latin authors in Ancient Texts.
- A **time bar** (3000 BC to AD 640) that shows the places attested in a year, and can switch the empire shown with it.
- Base maps: AWMC's ancient-world tiles, the Digital Atlas of the Roman Empire, OpenTopoMap, or a plain map drawn
  from Natural Earth that works offline.
- **E-ink mode** (the switch at the top of ☰, this device only): black and dark greys on white with no animations, for a black and
  white e-ink screen. Kinds of place become shapes, journeys get numbers, empires are hatched and water has grey dashes. It
  starts on the plain base map and remembers its own choice; the tile maps are shown in high-contrast grey.

## Links with the other apps

The place sheet opens verses and passages in the other apps:

| App | Link | Numbering |
| --- | --- | --- |
| Greek Bible | `greekbible://open?ref=John.4.5` | English (OSIS) |
| Ancient Texts | `ancienttexts://open?w=<work key>&b=<book>&r=<passage>`, e.g. `w=urn:cts:greekLit:tlg0099.tlg001.perseus-grc2&b=17&r=3.8`; Bible verses `ancienttexts://goto?q=GEN 12:6` (its Go to list: every version and manuscript of the verse) | the text's own; Bible: Hebrew |

Both take these links on Android and on the Mac. The Mac apps are the .dmg files on each repository's `app`
release: `greek-bible.dmg`, `ancient-texts-mac.dmg` (this app's is `Ancient-Maps.dmg` on the `mac` release). If an
app isn't installed, the map says so. A verse list on a place's sheet can open in either app (the choice is kept).

The other apps open the map with `ancientmaps://open?...` (in a browser, the same after `#`):

| Parameter | Shows |
| --- | --- |
| `place=579885` | a Pleiades place (or `ob:` + an OpenBible id) |
| `q=Ephesus` | a place by name, in English, Greek, Latin or Hebrew |
| `ref=Acts.17` or `ref=Acts.17.22` | the places named in a Bible chapter or verse (English numbering) |
| `w=<work key>&b=<book>&r=<passage>&t=<title>` | the places of a passage of any Ancient Texts work (else of its book, else of the work), and where it was found or written; `b`, `r` and `t` are optional |
| `w=tlg0525.tlg001&r=1.1` | the same for a Greek or Latin work by its short id (Greek Reader's links) |
| `journey=paul2` (`&leg=3`) | a journey, or one leg of it (ids in `app/data/journeys.json`: `paul0`–`paul4`, `jesus1`–`jesus7`, `abraham`, `exodus`, `alexander` ...) |
| `ll=37.97,23.72,10`, `year=-586`, `region=gaul` | a view, a year, a region (also `arabia`, `iran`, `india`, `china`, `america`) |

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
  data/w/NN.json    by Ancient Texts work key: the places of each passage, and where it was found (pipeline/texts.py)
  data/x/NN.json    by place, same shards as d/: the passages of Ancient Texts that name it, the texts found there
  data/wk.json      Pleiades' short ids of Greek and Latin works -> Ancient Texts work keys
pipeline/
  fetch.sh          clone the sources into corpora/
  build.py          corpora -> app/data
  basemap.py        Natural Earth -> app/data/basemap.json
  articles.py       Tyndale (Aquifer) and Smith (Perseus) articles -> app/data/a/, matched to the places
  journeys.py       the journeys, by hand: stops, verses and bends -> app/data/journeys.json (voyages routed by sea)
  fetch_packs.sh    download the Ancient Texts library packs into corpora/packs/
  texts.py          the packs -> app/data/w/, x/, wk.json, and flags and ranks in places.json (run it last)
  inputs/           world-places.tsv (the places made by hand, and which texts each name is matched in),
                    greek-bible-places.json (Greek names and Septuagint verses, from the Greek Bible app),
                    eng_heb.tsv (English -> Hebrew verse numbers, from TVTMS)
android/            the signing key for debug builds and the app icon (make_icon.py)
mac/                the Mac app: Electron around app/ (main.js, preload.js); res/icon.png
.github/workflows/  android.yml (APK -> release "apk"), mac.yml (.dmg -> release "mac"), data.yml (monthly data rebuild)
```

To rebuild the data: `pipeline/fetch.sh && pipeline/fetch_packs.sh && python3 pipeline/build.py && python3 pipeline/basemap.py --ne corpora/natural-earth-vector/geojson && python3 pipeline/articles.py && python3 pipeline/texts.py`.
To try it in a browser: `cd app && python3 -m http.server`, then open http://localhost:8000.

See `LICENSES/DATA.md` for the sources and their licenses.
