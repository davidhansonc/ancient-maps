/* Ancient Maps: places of the ancient Near East and the Greek and Roman world, from open data.
   Places: Pleiades (CC BY 3.0) and OpenBible.info (CC BY 4.0). Lines and empires: AWMC (ODbL).
   Links out to the reading apps:
     Greek Bible   greekbible://open?ref=John.4.5               (English verse numbering, OSIS)
     Ancient Texts ancienttexts://open?w=<work key>&b=<book>&r=<passage>   (every text of the app; the Bible by its Go to:
                   ancienttexts://goto?q=GEN%2012%3A6, Hebrew numbering)
   Links in (the same parameters work after # in a browser, or in ancientmaps://open?...):
     place=<Pleiades id | ob:OpenBible id>   q=<name>   ref=<OSIS chapter or verse, e.g. Acts.17 or Acts.17.22>
     journey=<route id, e.g. paul2 or jesus4: a journey from data/journeys.json, drawn and listed>[&leg=<n, from 1>]
     at=<OSIS verse>  (with place: the verse the place was read in; the time bar moves to that book's time)
     w=<an Ancient Texts work key>[&b=<book>][&r=<passage>][&t=<title>]  (or w=tlg0099.tlg001&r=17.3, as before)   ll=<lat>,<lon>[,<zoom>]   year=<-586 | 30>   region=<key> */
(function(){
"use strict";
var $=function(id){return document.getElementById(id)};
var NATIVE=!!(window.Capacitor&&Capacitor.isNativePlatform&&Capacitor.isNativePlatform());
var S=load();                                   // settings, kept between visits
function load(){try{return Object.assign(defaults(),JSON.parse(localStorage.getItem("am-settings")||"{}"))}catch(e){return defaults()}}
function defaults(){return {base:"ancient",areas:[],lines:["roads"],groups:[0,1,2,3,4,5,6],onlyBible:false,onlyTexts:false,labelLang:"en",density:500,
  allTime:true,year:30,matchYear:false,view:null,journeys:[],ink:false,inkBase:"none"}}
function save(){try{localStorage.setItem("am-settings",JSON.stringify(S))}catch(e){}}
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})}
function toast(t,ms){var el=$("toast"); el.textContent=t; el.hidden=false; clearTimeout(toast.t); toast.t=setTimeout(function(){el.hidden=true},ms||2600)}
function fold(s){return String(s||"").normalize("NFD").replace(/[̀-֑ͯ-ׇ]/g,"").toLowerCase().replace(/ς/g,"σ").replace(/[^\p{L}\p{N} ]+/gu," ").replace(/\s+/g," ").trim()}
function yr(y){y=+y; return y<0?(-y)+" BC":"AD "+y}

var BASES={
  ancient:{t:"Ancient world (AWMC)",u:"https://cawm.lib.uiowa.edu/tiles/{z}/{x}/{y}.png",o:{maxNativeZoom:10,maxZoom:14,attribution:'Tiles <a href="https://awmc.unc.edu/">Ancient World Mapping Center</a> / <a href="https://cawm.lib.uiowa.edu">CAWM</a> (CC BY 4.0)'}},
  imperium:{t:"Roman Empire (DARE)",u:"https://dh.gu.se/tiles/imperium/{z}/{x}/{y}.png",o:{maxNativeZoom:11,maxZoom:14,attribution:'Tiles <a href="https://imperium.ahlfeldt.se/">Digital Atlas of the Roman Empire</a>, Johan Åhlfeldt (CC BY 4.0)'}},
  terrain:{t:"Terrain (OpenTopoMap)",u:"https://tile.opentopomap.org/{z}/{x}/{y}.png",o:{maxNativeZoom:16,maxZoom:16,attribution:'<a href="https://opentopomap.org">OpenTopoMap</a> (CC BY-SA), © OpenStreetMap contributors'}},
  none:{t:"Plain (works offline)",u:null}
};
var REGIONS=[
  ["all","Whole map",[[22,-10],[50,60]]],["ane","Near East",[[24,30],[40,58]]],["mesopotamia","Mesopotamia",[[29,38],[38,49]]],
  ["egypt","Egypt",[[22,25],[32,35]]],["holyland","Holy Land",[[29.5,33.8],[33.5,36.9]]],["asia","Asia Minor",[[35.5,25.5],[42.5,45]]],
  ["greece","Greece",[[34.8,19.3],[41.8,28.5]]],["italy","Italy",[[36.5,6.5],[47,18.8]]],["rome","Rome",[[41.75,12.3],[42.05,12.7]]],
  ["gaul","Gaul",[[42.3,-5],[51.5,8.5]]],["spain","Hispania",[[35.8,-9.8],[43.9,3.5]]],["britain","Britain",[[49.8,-6],[56,2]]],
  ["africa","Africa",[[29,-1],[37.6,25]]],["arabia","Arabia",[[12,34],[32,60]]],["iran","Iran",[[24,44],[42,72]]],
  ["india","India",[[6,66],[34,92]]],["china","China",[[22,104],[42,124]]],["america","America",[[36,-96],[46,-72]]]
];
var GCOL=["#8a3b12","#5b4a8a","#2c6e9b","#6b7a2d","#b0602a","#7a2a2a","#6f675c"];
var PERIODS=[["Bronze Age",-1800],["Exodus–Judges",-1200],["Kingdom of Israel",-950],["Assyria",-700],["Babylon & exile",-586],
  ["Persia",-450],["Classical Greece",-430],["Alexander",-323],["Maccabees",-160],["Late Republic",-50],["Jesus & the apostles",30],
  ["Trajan",117],["Severans",200],["Constantine",330],["Justinian",540]];

var map=L.map("map",{zoomControl:false,worldCopyJump:false,minZoom:3,maxZoom:14,preferCanvas:true,attributionControl:true});
L.control.zoom({position:"topright"}).addTo(map);
L.control.scale({imperial:false,position:"bottomleft"}).addTo(map);
map.attributionControl.setPrefix(false);

// ---- e-ink mode (S.ink): black and dark greys on white. Colours become shapes, dashes, hatching and numbers; nothing moves by itself ----
// Kinds of place, in the order of GCOL: [shape, filled]
var ISHAPE=[["circle",1],["circle",0],["diamond",0],["triangle",1],["cross",1],["square",1],["square",0]];
var IPOLY={diamond:[[0,-1.25],[1.25,0],[0,1.25],[-1.25,0]],triangle:[[0,-1.2],[1.2,1],[-1.2,1]],square:[[-.95,-.95],[.95,-.95],[.95,.95],[-.95,.95]],
  cross:[[-.4,-1.2],[.4,-1.2],[.4,-.4],[1.2,-.4],[1.2,.4],[.4,.4],[.4,1.2],[-.4,1.2],[-.4,.4],[-1.2,.4],[-1.2,-.4],[-.4,-.4]]};
var InkMark=L.CircleMarker.extend({_updatePath:function(){
  var rr=this._renderer, c=rr._ctx, p=this._point, k=this._radius, sh=ISHAPE[this.options.kind], pts=IPOLY[sh[0]];
  if(!rr._drawing||this._empty()) return;
  c.beginPath();
  if(pts) pts.forEach(function(q,i){c[i?"lineTo":"moveTo"](p.x+q[0]*k,p.y+q[1]*k)}); else c.arc(p.x,p.y,k,0,Math.PI*2);
  c.closePath();
  c.setLineDash([]); c.lineJoin="miter"; c.globalAlpha=1;
  c.strokeStyle="#fff"; c.lineWidth=4; c.stroke();
  c.fillStyle=sh[1]?"#000":"#fff"; c.fill();
  c.strokeStyle="#000"; c.lineWidth=1.4; c.stroke();
}});
function swatch(i){                                        // a kind of place in a list: its colour, or its shape in e-ink mode (app.css shows one)
  var sh=ISHAPE[i], pts=IPOLY[sh[0]], a=' fill="'+(sh[1]?"#000":"#fff")+'" stroke="#000" stroke-width="1.4"';
  return '<span class="sw" style="background:'+GCOL[i]+'"></span><svg class="isw" viewBox="-8 -8 16 16" width="16" height="16" aria-hidden="true">'+
    (pts?'<polygon points="'+pts.map(function(q){return q[0]*5+","+q[1]*5}).join(" ")+'"'+a+'/>':'<circle r="5"'+a+'/>')+'</svg>';
}
function pattern(w,h,paint){                               // a repeating pattern of mid grey lines on nothing, as a canvas fill
  var c=document.createElement("canvas"); c.width=w; c.height=h;
  var x=c.getContext("2d"); x.strokeStyle="#888"; x.lineWidth=1; paint(x);
  return x.createPattern(c,"repeat");
}
var HATCH={};
function hatch(k){                                         // empires: four slants and spacings, so two shown together can be told apart
  if(!HATCH[k]) HATCH[k]=pattern([16,16,12,24][k],[16,16,24,12][k],function(x){
    var w=x.canvas.width, h=x.canvas.height, up=k%2;
    x.beginPath(); for(var i=-1;i<=1;i++){x.moveTo(i*w,up?h:0); x.lineTo((i+1)*w,up?0:h)} x.stroke();
  });
  return HATCH[k];
}
function waterFill(){return waterFill.p||(waterFill.p=pattern(20,12,function(x){x.beginPath(); x.moveTo(0,2.5); x.lineTo(4,2.5); x.moveTo(10,8.5); x.lineTo(14,8.5); x.stroke()}))}   // as #map in app.css
var tryZoom=map._tryAnimatedZoom, panBy=map.panBy, moves={zoomAnimation:map.options.zoomAnimation,inertia:map.options.inertia,fade:map._fadeAnimated};
map._tryAnimatedZoom=function(){return S.ink?false:tryZoom.apply(map,arguments)};
map.panBy=function(o,opt){return panBy.call(map,o,S.ink?Object.assign({},opt,{animate:false}):opt)};
function inkMap(){                                         // zoom, pan and tiles without animation
  map.options.zoomAnimation=S.ink?false:moves.zoomAnimation; map.options.inertia=S.ink?false:moves.inertia; map._fadeAnimated=S.ink?false:moves.fade;
}
function inkPage(){
  document.documentElement.classList.toggle("ink",S.ink);
  document.querySelector('meta[name="theme-color"]').content=S.ink?"#ffffff":"#efe6d2";
  inkMap();
  var SB=NATIVE&&window.Capacitor.Plugins&&Capacitor.Plugins.SystemBars;   // Android: dark status bar icons on the white map
  if(SB&&(S.ink||inkPage.was)) SB.setStyle({style:S.ink?"LIGHT":"DEFAULT"}).catch(function(){});
  inkPage.was=S.ink;
}
inkPage();
function setInk(on){
  S.ink=on; save(); inkPage();
  setBase(S.ink?S.inkBase:S.base); styleGround();
  Object.keys(AREAS).forEach(function(id){AREAS[id].then(function(g){g.setStyle(areaStyle(id))})});
  Object.keys(LINES).forEach(function(id){LINES[id].then(function(g){g.setStyle(lineStyle(id))})});
  routesOn.clearLayers(); routeLayers={}; syncRoutes();
  draw(); ring();
}

var base0=map.createPane("ambase"); base0.style.zIndex=150;
var areaPane=map.createPane("amareas"); areaPane.style.zIndex=350;
var linePane=map.createPane("amlines"); linePane.style.zIndex=360;
var canvas=L.canvas({padding:.3,tolerance:6});
if(S.view) map.setView([S.view[0],S.view[1]],S.view[2]); else map.fitBounds(REGIONS[0][2]);

var P=null, COLS=null, BYID={}, REFS=null, DET={}, ART={}, LAYERS=[], AREAS={}, LINES={}, tiles=null;

var GROUND={};
function styleGround(){
  if(!GROUND.land) return;
  var cs=getComputedStyle(document.documentElement), ink=S.ink;
  function v(k,d){return cs.getPropertyValue(k).trim()||d}
  GROUND.land.setStyle({stroke:ink,color:"#000",weight:1.3,opacity:1,fillColor:v("--land","#ece3cc"),fillOpacity:1});
  GROUND.lake.setStyle({stroke:ink,color:"#000",weight:1,opacity:1,fillColor:ink?waterFill():v("--sea","#c9d8dc"),fillOpacity:1});
  GROUND.river.setStyle({color:ink?"#888":"#8fb0bb",weight:1,fill:false});
}
// ---- offline base (Natural Earth, public domain): land, lakes and rivers drawn under the tiles ----
fetch("data/basemap.json").then(function(r){return r.json()}).then(function(B){
  function fc(a){return {type:"FeatureCollection",features:(a||[]).map(function(g){return {type:"Feature",geometry:g}})}}
  ["land","lake","river"].forEach(function(k){GROUND[k]=L.geoJSON(fc(B[k]),{pane:"ambase",interactive:false}).addTo(map)});
  styleGround();
}).catch(function(){});

function setBase(k){
  if(!BASES[k]) k="none";
  S[S.ink?"inkBase":"base"]=k; save();       // each look keeps its own base map: e-ink starts on the plain one
  if(tiles){map.removeLayer(tiles); tiles=null}
  if(BASES[k].u){tiles=L.tileLayer(BASES[k].u,BASES[k].o).addTo(map); tiles.on("tileerror",function(){if(!setBase.warned){setBase.warned=1; toast("Map tiles need the internet. The plain map still works.")}})}
  [].forEach.call(document.querySelectorAll("#bases input"),function(i){i.checked=i.value===k});
}

// ---- places ----
var dots=L.layerGroup().addTo(map), labels=L.layerGroup().addTo(map), hilite=L.layerGroup().addTo(map);
var focus=null;                                       // ids to show whatever the filters (a passage's places)
var sel=null;                                         // the open place: always drawn and labelled, whatever the filters
function unselect(){hilite.clearLayers(); if(sel){sel=null; draw()}}
function visible(r){
  if(focus) return focus[r[0]];
  if(S.groups.indexOf(r[4])<0) return false;
  if(S.onlyBible&&!(r[8]&1)) return false;
  if(S.onlyTexts&&!(r[8]&14)) return false;
  if(!S.allTime){var a=r[6],b=r[7]; if(a!==""&&a>S.year) return false; if(b!==""&&b<S.year) return false}
  return true;
}
function label(r){
  var t=timeName(r); if(t) return t;
  if(S.labelLang==="grc"&&r[9]) return r[9];
  if(S.labelLang==="la"&&r[10]) return r[10];
  return r[1];
}
// With the time bar on: when the label's own name isn't attested in the year but another ancient name is (Pleiades'
// dated names), show that one, the newest such name. r[13] = [ranges of the label's name, [[from,to,romanized,Greek,Latin]...]].
function nkey(s){var k=fold(s).replace(/ /g,""); [["j","i"],["v","u"],["k","c"],["y","i"],["ae","e"],["ph","f"],["ou","u"]].forEach(function(x){k=k.split(x[0]).join(x[1])}); return k.slice(0,5)}
function timeName(r){
  var dn=r[13]; if(S.allTime||!dn) return "";
  var Y=S.year, col=S.labelLang==="grc"?3:S.labelLang==="la"?4:2, cur=col===3?r[9]:col===4?r[10]:r[1];
  var own=col===2?dn[0]:dn[1].filter(function(n){return n[col]&&nkey(n[col])===nkey(cur)}).map(function(n){return [n[0],n[1]]});
  if(!own.length||own.some(function(x){return x[0]<=Y&&Y<=x[1]})) return "";
  var best=null;
  var ck=nkey(cur).slice(0,3);                      // a spelling of the same name (Sardis, Sardeis) is not a new name
  dn[1].forEach(function(n){if(n[0]<=Y&&Y<=n[1]&&(n[col]||n[2])&&nkey(n[col]||n[2]).slice(0,3)!==ck&&(!best||n[0]>best[0])) best=n});
  return best?(best[col]||best[2]):"";
}
function draw(){
  if(!P) return;
  dots.clearLayers(); labels.clearLayers();
  var b=map.getBounds().pad(.05), z=map.getZoom(), n=focus?100000:Math.round(S.density*(z>=9?2:S.ink&&z<=6?.5:1)), out=[];
  var S0=sel&&BYID[sel]; if(S0) out.push(S0);
  for(var i=0;i<P.length&&out.length<n;i++){var r=P[i]; if(r===S0||r[2]<b.getSouth()||r[2]>b.getNorth()||r[3]<b.getWest()||r[3]>b.getEast()) continue; if(visible(r)) out.push(r)}
  var nl=z<=4?18:z<=5?35:z<=7?60:110, boxes=[], tp=map.getSize();
  out.forEach(function(r,k){
    var big=r===S0||(k<12&&z<=6), reg=r[4]===1&&r!==S0;
    var m=S.ink?new InkMark([r[2],r[3]],{renderer:canvas,radius:big?5.5:k<nl?4.5:3.2,kind:r[4]}):L.circleMarker([r[2],r[3]],{renderer:canvas,radius:reg?3:big?5.5:k<nl?4.2:3,color:"#fff",weight:1,fillColor:GCOL[r[4]],fillOpacity:reg?.55:.95});
    m.on("click",function(){openPlace(r[0])});
    m.bindTooltip(esc(label(r)),{direction:"top",offset:[0,-4]});
    dots.addLayer(m);
    if(k<nl){
      var t=label(r), pt=map.latLngToContainerPoint([r[2],r[3]]), w=t.length*(big?8.5:S.ink?7.6:7)+6, h=16;
      var bx=[pt.x-w/2,pt.y-h-6,pt.x+w/2,pt.y-4];
      if(boxes.some(function(o){return !(bx[2]<o[0]||bx[0]>o[2]||bx[3]<o[1]||bx[1]>o[3])})) return;
      boxes.push(bx);
      labels.addLayer(L.marker([r[2],r[3]],{interactive:false,icon:L.divIcon({className:"plabel"+(big?" big":"")+(reg?" reg":""),
        html:esc(t),iconSize:[w,h],iconAnchor:[w/2,h+5]})}));
    }
  });
}
map.on("moveend",function(){var c=map.getCenter(); S.view=[+c.lat.toFixed(4),+c.lng.toFixed(4),map.getZoom()]; save(); draw()});

// ---- the place sheet ----
var WORKS={"tlg0099.tlg001":"Strabo, Geography","tlg0525.tlg001":"Pausanias, Description of Greece","tlg0016.tlg001":"Herodotus, Histories",
  "tlg0003.tlg001":"Thucydides, History","tlg0081.tlg001":"Dionysius of Halicarnassus, Roman Antiquities","tlg0543.tlg001":"Polybius, Histories",
  "tlg0074.tlg001":"Arrian, Anabasis","tlg0074.tlg002":"Arrian, Indica","tlg0060.tlg001":"Diodorus Siculus, Library","tlg0012.tlg001":"Homer, Iliad",
  "tlg0012.tlg002":"Homer, Odyssey","tlg0548.tlg001":"Apollodorus, Library","tlg0526.tlg001":"Josephus, Jewish Antiquities","tlg0526.tlg004":"Josephus, Jewish War",
  "tlg0032.tlg001":"Xenophon, Hellenica","tlg0032.tlg006":"Xenophon, Anabasis","tlg0385.tlg001":"Cassius Dio, Roman History","tlg0551.tlg017":"Appian, Civil Wars",
  "stoa0023.stoa001":"Ammianus Marcellinus","phi0690.phi003":"Vergil, Aeneid","tlg0020.tlg001":"Hesiod, Theogony","tlg0014.tlg001":"Demosthenes",
  "tlg1389.tlg001":"Harpocration, Lexicon","tlg0363.tlg007":"Ptolemy, Geography","tlg0004.tlg001":"Diogenes Laertius, Lives"};
function workName(w,lbl){
  if(WORKS[w]) return WORKS[w];
  if(/^tlg0007\./.test(w)) return "Plutarch, "+(lbl&&lbl!=="Plut."?lbl:"Lives");
  return lbl||w;
}
var BOOKS={Gen:"Genesis",Exod:"Exodus",Lev:"Leviticus",Num:"Numbers",Deut:"Deuteronomy",Josh:"Joshua",Judg:"Judges",Ruth:"Ruth","1Sam":"1 Samuel","2Sam":"2 Samuel",
  "1Kgs":"1 Kings","2Kgs":"2 Kings","1Chr":"1 Chronicles","2Chr":"2 Chronicles",Ezra:"Ezra",Neh:"Nehemiah",Esth:"Esther",Job:"Job",Ps:"Psalms",Prov:"Proverbs",
  Eccl:"Ecclesiastes",Song:"Song of Songs",Isa:"Isaiah",Jer:"Jeremiah",Lam:"Lamentations",Ezek:"Ezekiel",Dan:"Daniel",Hos:"Hosea",Joel:"Joel",Amos:"Amos",
  Obad:"Obadiah",Jonah:"Jonah",Mic:"Micah",Nah:"Nahum",Hab:"Habakkuk",Zeph:"Zephaniah",Hag:"Haggai",Zech:"Zechariah",Mal:"Malachi",Matt:"Matthew",Mark:"Mark",
  Luke:"Luke",John:"John",Acts:"Acts",Rom:"Romans","1Cor":"1 Corinthians","2Cor":"2 Corinthians",Gal:"Galatians",Eph:"Ephesians",Phil:"Philippians",Col:"Colossians",
  "1Thess":"1 Thessalonians","2Thess":"2 Thessalonians","1Tim":"1 Timothy","2Tim":"2 Timothy",Titus:"Titus",Phlm:"Philemon",Heb:"Hebrews",Jas:"James","1Pet":"1 Peter",
  "2Pet":"2 Peter","1John":"1 John","2John":"2 John","3John":"3 John",Jude:"Jude",Rev:"Revelation"};
var OTB="Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal".split(" ");
var SHORT={Gen:"Gen",Exod:"Exod",Lev:"Lev",Num:"Num",Deut:"Deut",Josh:"Josh",Judg:"Judg","1Sam":"1 Sam","2Sam":"2 Sam","1Kgs":"1 Kgs","2Kgs":"2 Kgs",
  "1Chr":"1 Chr","2Chr":"2 Chr",Esth:"Esth",Ps:"Ps",Prov:"Prov",Eccl:"Eccl",Song:"Song",Isa:"Isa",Jer:"Jer",Lam:"Lam",Ezek:"Ezek",Obad:"Obad",
  Zeph:"Zeph",Zech:"Zech",Matt:"Matt","1Cor":"1 Cor","2Cor":"2 Cor",Eph:"Eph",Phil:"Phil","1Thess":"1 Thess","2Thess":"2 Thess","1Tim":"1 Tim",
  "2Tim":"2 Tim",Phlm:"Phlm","1Pet":"1 Pet","2Pet":"2 Pet","1John":"1 John","2John":"2 John","3John":"3 John",Rev:"Rev"};
function shortBook(b){return SHORT[b]||BOOKS[b]||b}
var LANGN={grc:"Greek",la:"Latin",hbo:"Hebrew",he:"Hebrew",akk:"Akkadian",sux:"Sumerian",egy:"Egyptian",arc:"Aramaic",syc:"Syriac",phn:"Phoenician",
  hit:"Hittite",peo:"Old Persian",cop:"Coptic",xpu:"Punic",uga:"Ugaritic",elx:"Elamite",en:"English",ar:"Arabic",arb:"Arabic",tr:"Turkish",fa:"Persian",
  el:"Modern Greek",it:"Italian",fr:"French",es:"Spanish",de:"German",hy:"Armenian",ota:"Ottoman Turkish","":"Romanized"};

function shard(id){var h=0; for(var i=0;i<id.length;i++) h=(Math.imul(h,31)+id.charCodeAt(i))>>>0; return h%64}
function details(id){
  var s=shard(id);
  if(!DET[s]) DET[s]=fetch("data/d/"+s+".json").then(function(r){return r.json()});
  return DET[s].then(function(d){return d[id]||{}});
}

function articles(id){                                     // dictionary articles (pipeline/articles.py), same shards
  var s=shard(id);
  if(!ART[s]) ART[s]=fetch("data/a/"+s+".json").then(function(r){return r.ok?r.json():{}}).catch(function(){return {}});
  return ART[s].then(function(d){return d[id]||{}});
}
function artHtml(a,name,src,link){
  return '<h3>'+name+(a.h?' · '+esc(a.h):'')+'</h3><div class="art clip">'+a.x+'</div>'+
    '<button type="button" class="more">Read the whole article</button><p class="small">'+src+(link?' · '+link:'')+'</p>';
}
function articlesHtml(a){
  var h="";
  if(a.t) h+=artHtml(a.t,"Tyndale Bible Dictionary",'Tyndale Open Bible Dictionary © 2023 Tyndale House Publishers, as adapted in the '+
    '<a href="https://github.com/BibleAquifer/AquiferOpenBibleDictionary" target="_blank" rel="noopener">Aquifer Open Bible Dictionary</a> (CC BY-SA 4.0)');
  (a.s||[]).forEach(function(x){
    h+=artHtml(x,"Smith’s Dictionary of Greek and Roman Geography",'William Smith (1854), from the '+
      '<a href="https://github.com/PerseusDL/canonical-pdlrefwk" target="_blank" rel="noopener">Perseus Digital Library</a> (CC BY-SA 4.0)',
      '<a href="http://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.04.0064:entry='+encodeURIComponent(x.id)+'" target="_blank" rel="noopener">on Perseus</a>');
  });
  return h;
}

// A Bible verse opens in Greek Bible; where Greek Bible isn't installed, in Ancient Texts (its Go to). Every other text
// opens in Ancient Texts, and on Perseus where Ancient Texts doesn't have it.
var GB_PKG="org.david.greeknt";                             // Greek Bible's Android package (greek-bible android/)
function goUrl(o,heb){                                      // OSIS (John.4.5) -> Ancient Texts Go to, OT in Hebrew numbering
  var p=o.split("."), q=heb||(p[0]+" "+p[1]+(p[2]?":"+p[2]:""));
  return "ancienttexts://goto?q="+encodeURIComponent(q);
}
function launch(url,name){
  if(window.AMNative) return AMNative.openUrl(url);         // Mac app (mac/): false when no app takes the link
  try{location.href=url}catch(e){}
  setTimeout(function(){if(document.visibilityState==="visible") toast("If nothing opened, "+name+" isn't installed or is too old.",3500)},1500);
  return true;
}
function openApp(url,name,heb){
  var m=/^greekreader:\/\/cite\?w=([^&]+)&r=([^&]+)/.exec(url);   // dictionary articles (pipeline/articles.py) cite Greek Reader's way
  if(m){
    var w=decodeURIComponent(m[1]), r=decodeURIComponent(m[2]), u=WK&&citeUrl(w,r);
    if(u){url=u; name="Ancient Texts"}
    else{window.open("https://scaife.perseus.org/reader/urn:cts:"+(/^tlg/.test(w)?"greekLit":"latinLit")+":"+w+":"+r+"/","_blank","noopener"); return}
  }
  var g=/^greekbible:\/\/open\?ref=([^&]+)/.exec(url), alt=g&&goUrl(decodeURIComponent(g[1]),heb);
  if(!window.AMNative&&!NATIVE){toast(name+" opens from the Android or Mac app.",3500); return}
  if(alt){
    var AL=window.Capacitor&&Capacitor.Plugins&&Capacitor.Plugins.AppLauncher;
    if(window.AMNative){if(!AMNative.openUrl(url)&&!AMNative.openUrl(alt)) toast("Neither Greek Bible nor Ancient Texts is installed on this Mac.",5000); return}
    if(AL){AL.canOpenUrl({url:GB_PKG}).then(function(r){launch(r&&r.value?url:alt,r&&r.value?name:"Ancient Texts")},function(){launch(url,name)}); return}
  }
  if(!launch(url,name)) toast(name+" isn't installed on this Mac. Its Mac app is the .dmg on the app's GitHub \"app\" release.",5000);
}
document.addEventListener("click",function(e){
  var p=e.target.closest&&e.target.closest('a[href^="https://scaife.perseus.org/reader/urn:cts:"]');
  if(p&&WK){                                               // a Latin or Greek passage on Perseus that Ancient Texts has
    var m=/urn:cts:\w+:([a-z]+\d+\.[a-z]+\d+)(?:\.[\w-]+)?:([\w.]+)/.exec(p.getAttribute("href")), u=m&&citeUrl(m[1],m[2]);
    if(u){e.preventDefault(); openApp(u,"Ancient Texts"); return}
  }
  var a=e.target.closest&&e.target.closest("[data-app]"); if(!a) return;
  e.preventDefault(); openApp(a.dataset.u,a.dataset.app,a.dataset.heb);
});

function verseUrl(o){return ["greekbible://open?ref="+encodeURIComponent(o),"Greek Bible"]}
// ---- Ancient Texts: every text of the app (pipeline/texts.py) ----
var WK=null;                                               // Pleiades' short ids (tlg0099.tlg001) -> [work key, in books]
function wk(){if(!wk.p) wk.p=fetch("data/wk.json").then(function(r){return r.json()}).then(function(j){WK=j; return j}).catch(function(){WK={}; return WK}); return wk.p}
wk();
function atUrl(key,book,ref){
  return "ancienttexts://open?w="+encodeURIComponent(key)+(book?"&b="+encodeURIComponent(book):"")+(ref?"&r="+encodeURIComponent(ref):"");
}
// A Greek or Latin citation (tlg0099.tlg001, 17.3.8) as an Ancient Texts link: the first level is the book where the work has books.
function citeUrl(short,r){
  var k=WK&&WK[short]; if(!k) return null;
  r=String(r||"");
  if(k[1]){var i=r.indexOf("."); return atUrl(k[0],i<0?r:r.slice(0,i),i<0?"":r.slice(i+1))}
  return atUrl(k[0],"",r);
}
function citeLink(short,r,label,title){
  var u=citeUrl(short,r);
  if(u) return '<a href="#" data-app="Ancient Texts" data-u="'+esc(u)+'"'+(title?' title="'+esc(title)+'"':'')+'>'+label+'</a>';
  var g=/^tlg/.test(short);
  return '<a href="https://scaife.perseus.org/reader/urn:cts:'+(g?"greekLit":"latinLit")+':'+esc(short)+':'+esc(r)+'/" target="_blank" rel="noopener">'+label+'</a>';
}
function wshard(key){var s=shard(key); if(!WSH[s]) WSH[s]=fetch("data/w/"+s+".json").then(function(r){return r.ok?r.json():{w:{},f:{}}}).catch(function(){return {w:{},f:{}}}); return WSH[s]}
function xshard(id){var s=shard(id); if(!XSH[s]) XSH[s]=fetch("data/x/"+s+".json").then(function(r){return r.ok?r.json():{t:{},p:{},f:{}}}).catch(function(){return {t:{},p:{},f:{}}}); return XSH[s]}
var WSH={}, XSH={};
function refText(b,r){return b&&r?b+"."+r:b||r||""}
function textsHtml(id,x){                                 // a place's sheet: the passages of Ancient Texts that name it, the texts found there
  var h="", T=x.t||{};
  (x.f[id]||[]).forEach(function(f){
    h+='<h3>'+esc(f[0]==="Found at"?"Texts found here":f[0]==="Revealed at"?"Revealed here":f[0]+" here")+' · '+f[1].toLocaleString()+'</h3><div class="refs">'+
      f[2].map(function(k){return '<a href="#" data-app="Ancient Texts" data-u="'+esc(atUrl(k))+'">'+esc((T[k]||[k])[0])+'</a>'}).join("")+
      (f[1]>f[2].length?'<span class="small">and '+(f[1]-f[2].length).toLocaleString()+' more</span>':'')+'</div>';
  });
  var p=x.p[id]||[];
  if(p.length){
    h+='<h3>In Ancient Texts</h3>';
    var shown=p.slice(0,25);
    shown.forEach(function(e){
      var k=e[0], t=T[k]||[k,""], refs=e[2].slice().sort(function(a,b){return refText(a[0],a[1]).localeCompare(refText(b[0],b[1]),undefined,{numeric:true})});
      h+='<div class="tw"><b>'+esc(t[0])+'</b> <span class="small">'+esc(String(t[1]).split("/").slice(-1)[0])+'</span><div class="refs">'+
        refs.map(function(x){var l=refText(x[0],x[1])||"open"; return '<a href="#" data-app="Ancient Texts" data-u="'+esc(atUrl(k,x[0],x[1]))+'">'+esc(l)+'</a>'}).join("")+
        (e[1]>refs.length?'<span class="small">'+e[1]+' passages in all</span>':'')+'</div></div>';
    });
    if(p.length>shown.length) h+='<details><summary>'+(p.length-shown.length)+' more texts</summary>'+p.slice(shown.length).map(function(e){
      var t=T[e[0]]||[e[0]]; return '<a href="#" class="chip" data-app="Ancient Texts" data-u="'+esc(atUrl(e[0],e[2][0]&&e[2][0][0],e[2][0]&&e[2][0][1]))+'">'+esc(t[0])+' ('+e[1]+')</a>'}).join(" ")+'</details>';
    h+='<p class="small">Passages open in Ancient Texts. Places are found by their names in the English (and the Chinese of the Chinese classics), so a few may be another place or person of the same name.</p>';
  }
  return h;
}
function ring(){                                          // round the open place
  var r=sel&&BYID[sel]; if(!r) return;
  hilite.clearLayers();
  if(S.ink) L.circleMarker([r[2],r[3]],{radius:12,color:"#fff",weight:7,opacity:1,fill:false,interactive:false}).addTo(hilite);
  L.circleMarker([r[2],r[3]],{radius:S.ink?12:11,color:S.ink?"#000":"#8a3b12",weight:S.ink?3.5:2.5,opacity:1,fill:false,interactive:false}).addTo(hilite);
}
function openPlace(id,fly){
  var r=BYID[id]; if(!r) return;
  hilite.clearLayers(); sel=id;
  ring();
  if(fly) centerOn([r[2],r[3]],Math.max(map.getZoom(),r[4]===1?6:10));   // close enough to tell a village from the city next to it
  draw();
  var tn=timeName(r);
  $("sTitle").textContent=tn?tn+" ("+r[1]+")":r[1];
  $("sBody").innerHTML='<p class="muted">Loading…</p>';
  $("sheet").hidden=false;
  setHash("place="+encodeURIComponent(id));
  Promise.all([details(id),articles(id),xshard(id),wk()]).then(function(x){
    if(sel!==id) return;                                   // another place was opened meanwhile
    var d=x[0], h="", nm=[];
    if(r[9]) nm.push('<span lang="grc">'+esc(r[9])+'</span>');
    if(r[10]) nm.push('<span lang="la"><i>'+esc(r[10])+'</i></span>');
    if(r[11]) nm.push('<span lang="he" dir="rtl">'+esc(r[11])+'</span>');
    if(nm.length) h+='<div class="names">'+nm.join("")+'</div>';
    var meta=[];
    if(d.t&&d.t!==r[1]) meta.push(esc(d.t));
    if(d.ty&&d.ty.length) meta.push(esc(d.ty.filter(function(t){return t!=="unknown"&&t!=="unlocated"}).map(function(t){return t.replace(/-2$/,"").replace(/-/g," ")}).join(", ")));
    if(r[6]!==""||r[7]!=="") meta.push("attested "+(r[6]!==""?yr(r[6]):"?")+" – "+(r[7]!==""?(r[7]>640?"later":yr(r[7])):"?"));
    if(d.pr==="rough") meta.push("location approximate");
    if(meta.length) h+='<p class="muted">'+meta.join(" · ")+'</p>';
    if(d.d) h+="<p>"+esc(d.d)+"</p>";
    if(d.w) h+='<p>'+esc(d.w)+'</p>';
    h+=articlesHtml(x[1]);
    if(d.b&&d.b.osis&&d.b.osis.length){
      var B=d.b, hebL=B.heb||[];
      h+='<h3>In the Bible'+(B.g?' · <span lang="grc">'+esc(B.g)+'</span>':'')+'</h3>';
      h+='<div class="refs">'+B.osis.map(function(o,i){
        var p=o.split("."), u=verseUrl(o);
        return '<a href="#" data-app="'+u[1]+'" data-u="'+esc(u[0])+'"'+(hebL[i]?' data-heb="'+esc(hebL[i])+'"':'')+'>'+esc(shortBook(p[0])+" "+p[1]+":"+p[2])+'</a>'}).join("")+'</div>';
      h+='<p class="small">Verses from <a href="https://www.openbible.info/geo/ancient/'+esc(B.ob)+'" target="_blank" rel="noopener">OpenBible.info</a> (English numbering; the apps convert it).</p>';
    }
    h+=textsHtml(id,x[2]);
    var cw=(d.c||[]).filter(function(c){return !(WK&&WK[c[0]])});   // Pleiades' citations of works Ancient Texts doesn't have
    if(cw.length){
      var byW={};
      cw.forEach(function(c){(byW[c[0]]=byW[c[0]]||{l:c[2],r:[]}).r.push(c[1])});
      h+='<h3>Cited in</h3>';
      Object.keys(byW).forEach(function(w){
        var o=byW[w];
        o.r.sort(function(a,b){return a.localeCompare(b,undefined,{numeric:true})});
        h+='<div><b>'+esc(workName(w,o.l))+'</b><div class="refs">'+o.r.map(function(x){return citeLink(w,x,esc(x))}).join("")+'</div></div>';
      });
      h+='<p class="small">Citations from Pleiades, on Perseus (web).</p>';
    }
    if(d.n&&d.n.length){
      var by={};
      d.n.forEach(function(n){var l=LANGN[n[0]]||n[0]; (by[l]=by[l]||[]).push(n[1]&&n[2]&&n[1]!==n[2]?n[1]+" ("+n[2]+")":(n[1]||n[2]))});
      h+='<details><summary>All names ('+d.n.length+')</summary><div class="altn">'+Object.keys(by).map(function(l){
        return '<div><i>'+esc(l)+'</i> '+by[l].map(esc).join(", ")+'</div>'}).join("")+'</div></details>';
    }
    if(d.alt&&d.alt.length) h+='<p class="small">Other proposed sites: '+d.alt.map(function(a){return esc(a[2])}).join(", ")+'</p>';
    if(d.k&&d.k.length){
      var ks=d.k.map(function(k){var o=BYID[k[1]]; return o?'<button type="button" class="chip" data-go="'+esc(k[1])+'">'+esc(o[1])+'</button>':""}).filter(Boolean);
      if(ks.length) h+='<h3>Connected places</h3><div class="refs">'+ks.join("")+'</div>';
    }
    var near=nearby(r,8);
    if(near.length) h+='<h3>Nearby</h3><div class="refs">'+near.map(function(o){return '<button type="button" class="chip" data-go="'+esc(o[0])+'">'+esc(o[1])+'</button>'}).join("")+'</div>';
    var src=/^ob:/.test(id)?'<a href="https://www.openbible.info/geo/ancient/'+esc(id.slice(3))+'" target="_blank" rel="noopener">OpenBible.info</a>'
      :'<a href="https://pleiades.stoa.org/places/'+esc(id)+'" target="_blank" rel="noopener">Pleiades '+esc(id)+'</a>';
    h+='<p class="small">'+src+' · '+r[2].toFixed(3)+', '+r[3].toFixed(3)+'</p>';
    $("sBody").innerHTML=h;
    [].forEach.call($("sBody").querySelectorAll(".art.clip"),function(el){   // short articles need no "Read the whole article"
      if(el.scrollHeight<=el.clientHeight+24){el.classList.remove("clip"); el.nextElementSibling.hidden=true}
    });
  });
}
$("sBody").addEventListener("click",function(e){
  var m=e.target.closest(".more"); if(m){var a=m.previousElementSibling; a.classList.toggle("clip"); m.textContent=a.classList.contains("clip")?"Read the whole article":"Show less"; if(a.classList.contains("clip")) a.scrollIntoView({block:"nearest"}); return}
  var v=e.target.closest("[data-osis]"); if(v){e.preventDefault(); var u=verseUrl(v.dataset.osis); openApp(u[0],u[1],v.dataset.heb); return}
  var g=e.target.closest("[data-go]"); if(g){e.preventDefault(); openPlace(g.dataset.go,true); return}
});
function nearby(r,n){
  var out=[], c=Math.cos(r[2]*Math.PI/180);
  for(var i=0;i<P.length&&out.length<400;i++){var o=P[i]; if(o===r||o[4]===1) continue; var d=Math.hypot(o[2]-r[2],(o[3]-r[3])*c); if(d<.35) out.push([d,o])}
  return out.slice(0,60).sort(function(a,b){return a[0]-b[0]}).slice(0,n).map(function(x){return x[1]});
}

// ---- search ----
function search(q){
  var f=fold(q); if(!f) return [];
  var a=[],b=[],c=[];
  for(var i=0;i<P.length;i++){
    var r=P[i], t=fold(r[1]);
    if(t===f||fold(r[9])===f||fold(r[10])===f) a.push(r);
    else if(t.indexOf(f)===0||fold(r[9]).indexOf(f)===0||fold(r[10]).indexOf(f)===0) b.push(r);
    else if(("|"+r[12]).indexOf("|"+f)>=0) c.push(r);
    else if(f.length>3&&r[12].indexOf(f)>=0) c.push(r);
    if(a.length+b.length>60) break;
  }
  return a.concat(b,c).slice(0,40);
}
var GN=["city","region","water","land","sacred","fort","site"];
function showHits(list){
  var el=$("hits");
  if(!list){el.hidden=true; return}
  el.innerHTML=list.length?list.map(function(r){
    return '<button type="button" data-id="'+esc(r[0])+'">'+swatch(r[4])+' '+esc(r[1])+
      (r[9]?' <span lang="grc">'+esc(r[9])+'</span>':'')+' <small>'+esc((r[10]&&r[10]!==r[1]?r[10]+" · ":"")+GN[r[4]]+((r[8]&1)?" · Bible":""))+'</small></button>'}).join("")
    :'<button type="button" disabled>No place by that name</button>';
  el.hidden=false;
}
$("q").addEventListener("input",function(){var v=this.value; clearTimeout(this.t); this.t=setTimeout(function(){showHits(v.trim()?search(v):null)},120)});
$("q").addEventListener("keydown",function(e){if(e.key==="Enter"){var f=$("hits").querySelector("button[data-id]"); if(f) f.click()} if(e.key==="Escape"){this.value=""; showHits(null)}});
$("hits").addEventListener("click",function(e){var b=e.target.closest("button[data-id]"); if(!b) return; showHits(null); $("q").blur(); clearFocus(); openPlace(b.dataset.id,true)});

// ---- a passage's places (from another app: ref=Acts.17 or w=tlg0099.tlg001&r=17.3) ----
function sheetW(){return window.innerWidth>640?Math.min(440,window.innerWidth):0}
function sheetH(){return window.innerWidth>640?0:Math.round(window.innerHeight*.62)}   // the sheet's max-height on a phone (app.css)
function topH(){                                           // the search bar and region chips over the top of the map
  var t=0; ["bar","regions"].forEach(function(k){var el=$(k); if(el&&el.offsetParent!==null){var b=el.getBoundingClientRect(); if(b.top<window.innerHeight/3) t=Math.max(t,b.bottom)}});
  return t||90;
}
function centerOn(ll,z){                                   // put a place in the middle of the part of the map the sheet doesn't cover
  map.invalidateSize(false);
  var sz=map.getSize(), w=sheetW(), h=sheetH(), t=Math.min(topH(),sz.y/3);
  var vx=(sz.x-w)/2, vy=(t+sz.y-h)/2;                       // the middle of what can be seen
  map.setView(map.unproject(map.project(ll,z).add([sz.x/2-vx,sz.y/2-vy]),z),z,{animate:false});
}
function fitPad(o){var w=sheetW(); return Object.assign(o||{},w?{paddingBottomRight:[w,0],paddingTopLeft:[10,topH()]}:{paddingBottomRight:[0,sheetH()],paddingTopLeft:[10,topH()]})}
function clearFocus(){if(focus){focus=null; draw()}}
function showSet(ids,title){
  ids=ids.filter(function(i){return BYID[i]});
  if(!ids.length){toast("No mapped places for "+title); return false}
  focus={}; ids.forEach(function(i){focus[i]=1});
  var bb=L.latLngBounds(ids.map(function(i){return [BYID[i][2],BYID[i][3]]}));
  map.fitBounds(bb.pad(.2),fitPad({maxZoom:9}));
  draw();
  $("sTitle").textContent=title;
  $("sBody").innerHTML='<p class="muted">'+ids.length+' place'+(ids.length>1?'s':'')+'. Only these are on the map.</p><div class="refs">'+
    ids.map(function(i){return '<button type="button" class="chip" data-go="'+esc(i)+'">'+esc(BYID[i][1])+'</button>'}).join("")+
    '</div><div class="apps"><button type="button" id="showAll">Show all places again</button></div>';
  $("sheet").hidden=false;
  $("showAll").onclick=function(){clearFocus(); clearTempRoutes(); $("sheet").hidden=true; setHash("")};
  return true;
}
function bibleSet(ref){
  var p=ref.replace(/[ :]/g,".").split("."), ch=p[0]+"."+p[1], ids=(REFS.b[ch]||[]).slice();
  var title=(BOOKS[p[0]]||p[0])+" "+p[1]+(p[2]?":"+p[2]:"");
  if(p[2]){                                                // a verse: its places first, then the chapter's
    return Promise.all(ids.map(function(i){return details(i).then(function(d){return [i,d]})})).then(function(L2){
      var v=L2.filter(function(x){return x[1].b&&x[1].b.osis.indexOf(ref)>=0}).map(function(x){return x[0]});
      return showSet(v.length?v:ids,v.length?title:(BOOKS[p[0]]||p[0])+" "+p[1]);
    });
  }
  return showSet(ids,title);
}
// A passage of an Ancient Texts work (w=<key>&b=<book>&r=<passage>): its places, else its book's, else the work's;
// and where the text was found or written.
function workSet(key,b,r,title){
  return Promise.all([wshard(key),wk()]).then(function(a){
    var S0=a[0], rec=S0.w[key], f=S0.f[key];
    if(!rec&&f) rec={i:[f],o:[[0,"Found at"]]};
    if(!rec){toast("No places mapped for "+(title||"this text")+" yet"); return false}
    var name=title||rec.t||key, B=rec.b||{}, ids=[], lvl="";
    function add(ix){ix.forEach(function(i){var id=rec.i[i]; if(ids.indexOf(id)<0) ids.push(id)})}
    var bk=b||"", books=b?[bk]:Object.keys(B);
    if(r&&B[bk]){
      if(B[bk][r]) add(B[bk][r]);
      if(!ids.length) Object.keys(B[bk]).forEach(function(k){if(k.indexOf(r+".")===0||r.indexOf(k+".")===0) add(B[bk][k])});
      if(ids.length) lvl=refText(b,r);
    }
    if(!ids.length&&b&&B[bk]){Object.keys(B[bk]).forEach(function(k){add(B[bk][k])}); if(ids.length) lvl=b}
    if(!ids.length) books.forEach(function(x){if(B[x]) Object.keys(B[x]).forEach(function(k){add(B[x][k])})});
    var origins=(rec.o||[]).map(function(o){return [rec.i[o[0]],o[1]]}).filter(function(o){return BYID[o[0]]});
    origins.forEach(function(o){if(ids.indexOf(o[0])<0) ids.push(o[0])});
    var t=name+(lvl?" "+lvl:"");
    if(!showSet(ids,t)) return false;
    var h='';
    if(origins.length) h+='<p>'+origins.map(function(o){return esc(o[1])+' <button type="button" class="chip" data-go="'+esc(o[0])+'">'+esc(BYID[o[0]][1])+'</button>'}).join(" ")+'</p>';
    if((b||r)&&!lvl&&rec.b) h+='<p class="small">No place is named in '+esc(refText(b,r))+': these are the places of the whole '+(b&&B[bk]?"book":"text")+'.</p>';
    h+='<div class="apps"><button type="button" data-app="Ancient Texts" data-u="'+esc(atUrl(key,b,r))+'">Read in Ancient Texts</button></div>';
    $("sBody").insertAdjacentHTML("afterbegin",h);
    return true;
  });
}
function textSet(w,r){                                    // w=tlg0099.tlg001&r=17.3 (Greek Reader's links): the work in Ancient Texts
  return wk().then(function(){
    var k=WK[w]; if(k){var i=String(r||"").indexOf("."); return k[1]&&r?workSet(k[0],i<0?r:r.slice(0,i),i<0?"":r.slice(i+1)):workSet(k[0],"",r||"")}
    if(REFS.t[w]) return pleiadesSet(w,r);
    return workSet(w,"",r||"");
  });
}
function pleiadesSet(w,r){
  var T=REFS.t[w]; if(!T){toast("No places mapped for this work yet"); return}
  var p=String(r||"").split("."), ids=[];
  while(p.length&&!ids.length){var k=p.join("."); ids=(T[k]||[]).slice(); if(!ids.length){Object.keys(T).forEach(function(x){if(x===k||x.indexOf(k+".")===0) ids=ids.concat(T[x])})} p.pop()}
  if(!r) Object.keys(T).forEach(function(x){ids=ids.concat(T[x])});
  ids=ids.filter(function(x,i){return ids.indexOf(x)===i});
  showSet(ids,workName(w)+(r?" "+r:""));
}

// ---- links in ----
function setHash(h){try{history.replaceState(null,"",h?"#"+h:location.pathname+location.search)}catch(e){}}
function params(s){var o={}; String(s||"").replace(/^[^?#]*[?#]/,"").split("&").forEach(function(kv){if(!kv) return; var i=kv.indexOf("="); o[decodeURIComponent(i<0?kv:kv.slice(0,i))]=i<0?"":decodeURIComponent(kv.slice(i+1).replace(/\+/g," "))}); return o}
// About when each book's events take place, for the time bar when a link comes from a verse.
var ERA={Gen:-1850,Exod:-1300,Lev:-1300,Num:-1250,Deut:-1250,Josh:-1200,Judg:-1150,Ruth:-1100,"1Sam":-1050,"2Sam":-1000,
  "1Kgs":-900,"2Kgs":-750,"1Chr":-1000,"2Chr":-850,Ezra:-450,Neh:-440,Esth:-470,Job:-1000,Ps:-1000,Prov:-950,Eccl:-950,Song:-950,
  Isa:-700,Jer:-600,Lam:-586,Ezek:-580,Dan:-550,Hos:-750,Joel:-800,Amos:-760,Obad:-586,Jonah:-770,Mic:-720,Nah:-620,Hab:-600,
  Zeph:-630,Hag:-520,Zech:-520,Mal:-450,Tob:-700,Jdt:-600,"1Macc":-160,"2Macc":-165,"3Macc":-210,"4Macc":-170,Bar:-580,Sir:-190,
  Wis:-50,"1Esd":-450,Matt:30,Mark:30,Luke:30,John:30,Acts:50};
function eraOf(osis){var b=String(osis||"").split(".")[0]; if(b in ERA) return ERA[b]; return /^(Rom|1Cor|2Cor|Gal|Eph|Phil|Col|1Thess|2Thess|1Tim|2Tim|Titus|Phlm|Heb|Jas|1Pet|2Pet|1John|2John|3John|Jude|Rev)$/.test(b)?60:null}
function setYear(y){if(y==null||isNaN(y)) return; y=Math.max(-3000,Math.min(640,Math.round(y))); if(y===S.year&&!S.allTime) return; S.allTime=false; S.year=y; syncTime(); save(); syncAreas(); draw()}
// A place opened from a link: move the time bar to when it is read about (at=), or into its own dates,
// or to the time of the first verse that names it (Bible places).
function placeYear(id,at){
  var r=BYID[id]; if(!r) return;
  if(eraOf(at)!=null) return setYear(eraOf(at));
  var a=r[6],b=r[7];
  if(a!==""||b!==""){ if(a!==""&&S.year<a) setYear(a); else if(b!==""&&S.year>b) setYear(b); return }
  details(id).then(function(d){var v=d.b&&d.b.osis||[]; for(var i=0;i<v.length;i++) if(eraOf(v[i])!=null) return setYear(eraOf(v[i]))});
}
var pendingRoute=null;
function route(url){
  var o=params(url); if(!P){pendingRoute=url; return}      // a link that launched the app waits for the places
  if(o.year){S.allTime=false; S.year=Math.max(-3000,Math.min(640,+o.year||0)); syncTime(); draw()}
  if(o.region){var g=REGIONS.filter(function(x){return x[0]===o.region})[0]; if(g) map.fitBounds(g[2])}
  if(o.ll){var c=o.ll.split(",").map(Number); if(c.length>=2&&!isNaN(c[0])) map.setView([c[0],c[1]],c[2]||8)}
  if(o.place&&!BYID[o.place]&&/^ob:/.test(o.place)&&REFS.ob) o.place=REFS.ob[o.place.slice(3)]||o.place;   // a Bible place joined to Pleiades
  if(o.place&&BYID[o.place]){if(!o.year) placeYear(o.place,o.at); return openPlace(o.place,true)}
  if(o.journey&&o.leg) return openLeg(o.journey,(+o.leg||1)-1);
  if(o.journey) return openRoute(o.journey,true);
  if(o.ref){                                               // a chapter's places, and the journey it is part of
    if(!o.year) setYear(eraOf(o.ref));
    routesForRef(o.ref).then(function(rs){rs.forEach(function(r){tempRoutes[r.id]=1}); syncRoutes()});
    return bibleSet(o.ref);
  }
  if(o.w&&(o.b!=null||o.t!=null||!/^(tlg|phi|stoa)\d/.test(o.w))) return workSet(o.w,o.b||"",o.r||"",o.t);
  if(o.w) return textSet(o.w,o.r);
  if(o.q){var h=search(o.q); if(h.length===1||(h.length&&fold(h[0][1])===fold(o.q))) return openPlace(h[0][0],true); $("q").value=o.q; showHits(h)}
}

// ---- panel: bases, layers, filters ----
function buildPanel(){
  $("bases").innerHTML=Object.keys(BASES).map(function(k){return '<label class="chk"><input type="radio" name="base" value="'+k+'"> '+esc(BASES[k].t)+'</label>'}).join("");
  $("bases").addEventListener("change",function(e){setBase(e.target.value)});
  $("areas").innerHTML=LAYERS.filter(function(l){return l.kind==="area"}).map(function(l){
    return '<label class="chk"><input type="checkbox" value="'+l.id+'"'+(S.areas.indexOf(l.id)>=0?" checked":"")+'> '+esc(l.title)+'</label>'}).join("");
  $("lines").innerHTML=LAYERS.filter(function(l){return l.kind==="line"}).map(function(l){
    return '<label class="chk"><input type="checkbox" value="'+l.id+'"'+(S.lines.indexOf(l.id)>=0?" checked":"")+'> '+esc(l.title)+'</label>'}).join("");
  $("groups").innerHTML=GROUPS.map(function(g,i){return '<label class="chk"><input type="checkbox" value="'+i+'"'+(S.groups.indexOf(i)>=0?" checked":"")+'> '+swatch(i)+' '+esc(g[1])+'</label>'}).join("");
  $("areas").addEventListener("change",function(e){S.matchYear=false; $("matchYear").checked=false; toggle(S.areas,e.target.value,e.target.checked); save(); syncAreas()});
  $("lines").addEventListener("change",function(e){toggle(S.lines,e.target.value,e.target.checked); save(); syncLines()});
  $("groups").addEventListener("change",function(e){toggle(S.groups,+e.target.value,e.target.checked); save(); draw()});
  ["onlyBible","onlyTexts","matchYear"].forEach(function(k){var el=$(k); el.checked=!!S[k]; el.addEventListener("change",function(){S[k]=el.checked; save(); if(k==="matchYear") syncAreas(); else draw()})});
  $("ink").checked=S.ink; $("ink").addEventListener("change",function(){setInk(this.checked)});
  $("labelLang").value=S.labelLang; $("labelLang").addEventListener("change",function(){S.labelLang=this.value; save(); draw()});
  $("density").value=String(S.density); $("density").addEventListener("change",function(){S.density=+this.value; save(); draw()});
  $("credits").innerHTML='Places: <a href="https://pleiades.stoa.org" target="_blank" rel="noopener">Pleiades</a> (CC BY 3.0) and '+
    '<a href="https://www.openbible.info/geo/" target="_blank" rel="noopener">OpenBible.info</a> (CC BY 4.0). Roads, aqueducts, empires and provinces: '+
    '<a href="https://github.com/AWMC/geodata" target="_blank" rel="noopener">Ancient World Mapping Center</a> (ODbL), from the Barrington Atlas. '+
    'Coastlines and rivers: Natural Earth (public domain). Journeys drawn by hand from the Bible and the ancient historians. '+
    'Places of India, China, Arabia, Iran, the Punjab and the Latter-day Saint scriptures made by hand for the Ancient Texts app; '+
    'where tablets were found from the CDLI and ORACC catalogues. Tiles as credited on the map.';
  buildJourneys();
}
function toggle(a,v,on){var i=a.indexOf(v); if(on&&i<0) a.push(v); if(!on&&i>=0) a.splice(i,1)}
var ACOL={persian:"#b5651d",alexander:"#7b4fa0",hasmonean:"#2f7f5f",rome60bc:"#b02a2a",herod:"#2a6fb0",senatorial:"#a0522d",rome117:"#b02a2a",rome200:"#9a3324",diocletian:"#6d3fa0"};
function areaStyle(id){
  if(S.ink) return {color:"#000",weight:2.4,dashArray:"9 4 2 4",fillColor:hatch(Math.max(0,Object.keys(ACOL).indexOf(id))%4),fillOpacity:1};
  return {color:ACOL[id]||"#8a3b12",weight:1.2,dashArray:null,fillColor:ACOL[id]||"#8a3b12",fillOpacity:.12};
}
function lineStyle(id){
  var z=map.getZoom(), rw=z<=5?.7:z<=7?1:1.6;               // e-ink mode: roads grey, and thin when zoomed out, under the black places and journeys
  var sty=(S.ink?{roads:{color:"#777",weight:rw,opacity:1,dashArray:null},aqueducts:{color:"#000",weight:2,dashArray:"5 4"},canals:{color:"#000",weight:2.4,dashArray:"1 4"},walls:{color:"#000",weight:4}}
    :{roads:{color:"#7a4b22",weight:1.4,opacity:.8},aqueducts:{color:"#2c6e9b",weight:1.6,dashArray:"4 3"},canals:{color:"#2c6e9b",weight:1.6,dashArray:null},walls:{color:"#444",weight:2}})[id];
  return function(f){return id==="roads"&&f.properties.m?Object.assign({},sty,S.ink?{weight:rw*1.7,color:"#555"}:{weight:2.2}):sty};
}
map.on("zoomend",function(){if(S.ink&&LINES.roads) LINES.roads.then(function(g){g.setStyle(lineStyle("roads"))})});
function getLayer(id,kind){
  var store=kind==="area"?AREAS:LINES;
  if(!store[id]) store[id]=fetch("data/layers/"+id+".json").then(function(r){return r.json()}).then(function(j){
    if(kind==="area") return L.geoJSON(j,{pane:"amareas",style:areaStyle(id),
      onEachFeature:function(f,l){if(f.properties.n) l.bindTooltip(esc(f.properties.n),{sticky:true,className:"alabel"})}});
    return L.geoJSON(j,{pane:"amlines",style:lineStyle(id),
      onEachFeature:function(f,l){if(f.properties.n) l.bindTooltip(esc(f.properties.n),{sticky:true})}});
  });
  return store[id];
}
function syncAreas(){
  var want=S.matchYear?LAYERS.filter(function(l){return l.kind==="area"&&!S.allTime&&S.year>=l.y0&&S.year<=l.y1}).map(function(l){return l.id}):S.areas;
  LAYERS.filter(function(l){return l.kind==="area"}).forEach(function(l){
    var on=want.indexOf(l.id)>=0;
    if(on||AREAS[l.id]) getLayer(l.id,"area").then(function(g){if(on) g.addTo(map); else map.removeLayer(g)});
  });
  [].forEach.call(document.querySelectorAll("#areas input"),function(i){i.checked=want.indexOf(i.value)>=0});
}
function syncLines(){
  LAYERS.filter(function(l){return l.kind==="line"}).forEach(function(l){
    var on=S.lines.indexOf(l.id)>=0;
    if(on||LINES[l.id]) getLayer(l.id,"line").then(function(g){if(on) g.addTo(map); else map.removeLayer(g)});
  });
}

// ---- journeys: Paul, Jesus and others, drawn from data/journeys.json (pipeline/journeys.py) ----
var JR=null, JBY={}, JGROUPS=[], routeLayers={}, tempRoutes={};
var routePane=map.createPane("amroutes"); routePane.style.zIndex=380;
var routeCanvas=L.canvas({pane:"amroutes",padding:.3,tolerance:9});   // easy to tap
var arrows=L.layerGroup().addTo(map), routesOn=L.layerGroup().addTo(map);
function journeys(){
  if(!journeys.p) journeys.p=fetch("data/journeys.json").then(function(r){return r.json()}).then(function(j){
    JR=j.routes; JGROUPS=j.groups; JR.forEach(function(r,i){JBY[r.id]=r; r.no=i+1}); return j});
  return journeys.p;
}
function refLabel(s){
  if(s.v){var p=s.v.split("."); return shortBook(p[0])+" "+p[1]+(p[2]?":"+p[2]:"")}
  return s.r?(s.l||"")+" "+s.r:"";
}
// A journey's verses and passages open in the reading apps: the Bible in Greek Bible, Greek and Latin texts in Ancient Texts.
function bibleLink(osis,label){return '<a href="#" data-app="Greek Bible" data-u="'+esc("greekbible://open?ref="+encodeURIComponent(osis))+'">'+label+'</a>'}
function refLink(s,label){
  label=label||esc(refLabel(s));
  if(s.v) return bibleLink(s.v,label);
  if(s.w) return citeLink(s.w,s.r,label);
  return "";
}
// The references in a note ("Acts 18:11", "(18:12)", "Gal 1:18", or "(3.56)" in a route from a Greek work) made tappable.
var BOOKRE=null, BOOKOF={};
function linkRefs(text,r){
  if(!BOOKRE){
    Object.keys(BOOKS).forEach(function(k){BOOKOF[BOOKS[k]]=k; BOOKOF[shortBook(k)]=k; BOOKOF[k]=k});
    BOOKRE=new RegExp("\\b("+Object.keys(BOOKOF).sort(function(a,b){return b.length-a.length}).map(function(n){return n.replace(/ /g,"\\s")}).join("|")+")\\s(\\d+)(?::(\\d+)(?:[–-]\\d+(?![:\\d]))?)?|(\\d+):(\\d+)(?:[–-]\\d+(?![:\\d]))?|\\((\\d+\\.\\d+(?:\\.\\d+)?)(?:[–-][\\d.]+)?\\)","g");
  }
  var book=null, w=null;
  (r.stops||[]).some(function(s){if(s.w){w=s; return true}});
  (r.refs||[]).some(function(c){if(typeof c==="string"){book=c.split(".")[0]; return true}});
  return esc(text).replace(BOOKRE,function(m,b,ch,v,ch2,v2,pas){
    if(b){book=BOOKOF[b.replace(/\s/g," ")]; return bibleLink(book+"."+ch+(v?"."+v:".1"),m)}
    if(ch2) return book?bibleLink(book+"."+ch2+"."+v2,m):m;
    if(pas&&w) return "("+refLink({w:w.w,l:w.l,r:pas},esc(pas))+")";
    return m;
  });
}
function routeLayer(r){
  if(routeLayers[r.id]) return routeLayers[r.id];
  var g=L.layerGroup(), col=S.ink?"#000":r.col;
  r.legs.forEach(function(l){
    L.polyline(l.c,{renderer:routeCanvas,color:"#fff",weight:S.ink?8:6,opacity:S.ink?1:.75,interactive:false}).addTo(g);
    var pl=L.polyline(l.c,{renderer:routeCanvas,color:col,weight:S.ink?4.5:3.2,opacity:S.ink?1:.95,dashArray:l.sea?"7 6":null}).addTo(g);
    var a=r.stops[l.i], b=r.stops[l.i+1];
    pl.bindTooltip(esc(r.t)+(a&&b?"<br><small>"+esc(a.n)+" → "+esc(b.n)+"</small>":""),{sticky:true});
    pl.on("click",function(e){L.DomEvent.stopPropagation(e); openLeg(r.id,l.i)});
  });
  r.stops.forEach(function(s,i){
    var m=L.circleMarker(s.ll,{renderer:routeCanvas,radius:s.via?3:4.5,color:col,weight:2,fillColor:s.via&&!S.ink?r.col:"#fff",fillOpacity:s.via&&!S.ink?.5:1});
    m.bindTooltip(esc(s.n)+(s.v||s.r?" · "+esc(refLabel(s)):s.via?" (on the way)":""),{direction:"top",offset:[0,-4]});
    m.on("click",function(e){L.DomEvent.stopPropagation(e); openLeg(r.id,Math.max(0,Math.min(i-1,r.stops.length-2)))});
    m.addTo(g);
  });
  return routeLayers[r.id]=g;
}
function jno(r){return '<span class="jno">'+r.no+'</span>'}      // a journey's number: tells the lines apart in e-ink mode (app.css hides it otherwise)
function shownRoutes(){return JR?JR.filter(function(r){return S.journeys.indexOf(r.id)>=0||tempRoutes[r.id]}):[]}
function syncRoutes(){
  if(!JR){if(S.journeys.length||Object.keys(tempRoutes).length) journeys().then(syncRoutes); return}
  var want=shownRoutes();
  JR.forEach(function(r){var l=routeLayers[r.id], on=want.indexOf(r)>=0; if(on) routesOn.addLayer(routeLayer(r)); else if(l) routesOn.removeLayer(l)});
  drawArrows(); drawKey();
  [].forEach.call(document.querySelectorAll("#journeys input[data-r]"),function(i){i.checked=S.journeys.indexOf(i.dataset.r)>=0});
  [].forEach.call(document.querySelectorAll("#journeys input[data-g]"),function(i){
    var rs=JR.filter(function(r){return r.g===i.dataset.g}), n=rs.filter(function(r){return S.journeys.indexOf(r.id)>=0}).length;
    i.checked=n===rs.length; i.indeterminate=n>0&&n<rs.length;
  });
}
function drawArrows(){                                     // which way each leg goes, where it is long enough to show
  arrows.clearLayers();
  var z=map.getZoom(), b=map.getBounds().pad(.1), nos=[];
  function number(r,p){                                    // e-ink mode: the journey's number beside its line, clear of the others
    var ll=map.unproject(p,z);
    if(!b.contains(ll)||nos.some(function(q){return Math.abs(q.x-p.x)<26&&Math.abs(q.y-p.y)<20})) return false;
    nos.push(p);
    arrows.addLayer(L.marker(ll,{interactive:false,zIndexOffset:10000,icon:L.divIcon({className:"rno",iconSize:[24,18],iconAnchor:[12,9],html:jno(r)})}));
    return true;
  }
  shownRoutes().forEach(function(r){
    var last=null;
    r.legs.forEach(function(l){
      var run=0;
      for(var i=1;i<l.c.length;i++){
        var a=map.project(l.c[i-1],z), c=map.project(l.c[i],z), d=a.distanceTo(c); run+=d;
        if(run<90||d<36) continue;
        run=0;
        var mid=map.unproject(a.add(c).divideBy(2),z); if(!b.contains(mid)) continue;
        var ang=Math.atan2(c.y-a.y,c.x-a.x)*180/Math.PI;
        arrows.addLayer(L.marker(mid,{interactive:false,pane:"amroutes",icon:L.divIcon({className:"rarrow",iconSize:[14,14],iconAnchor:[7,7],
          html:'<span style="transform:rotate('+ang.toFixed(0)+'deg);color:'+(S.ink?"#000":r.col)+'">➤</span>'})}));
        if(S.ink){
          var mp=a.add(c).divideBy(2), at=mp.add([-(c.y-a.y)/d*19,(c.x-a.x)/d*19]);
          if((!last||last.distanceTo(at)>220)&&number(r,at)) last=at;
        }
      }
    });
    if(S.ink&&!last) r.stops.some(function(s){return number(r,map.project(s.ll,z).add([0,-17]))});   // too short for an arrow
  });
}
map.on("zoomend moveend",function(){if(JR&&shownRoutes().length) drawArrows()});
function setRoutes(ids,on){ids.forEach(function(id){toggle(S.journeys,id,on)}); save(); syncRoutes()}
function openRoute(id,fit){
  journeys().then(function(){
    var r=JBY[id]; if(!r) return;
    if(S.journeys.indexOf(id)<0) tempRoutes[id]=1;
    syncRoutes(); hilite.clearLayers(); sel=null;
    if(fit){var bb=L.latLngBounds([]); r.legs.forEach(function(l){l.c.forEach(function(c){bb.extend(c)})}); map.fitBounds(bb.pad(.08),fitPad({maxZoom:10}))}
    $("sTitle").textContent=r.t;
    var on=S.journeys.indexOf(id)>=0, seen={};
    var h='<p class="muted"><span class="sw" style="background:'+r.col+'"></span>'+jno(r)+' '+esc(r.sub)+'</p>';
    if(r.how) h+='<p class="how"><b>How we know.</b> '+linkRefs(r.how,r)+'</p>';
    if(r.note) h+='<p class="small">'+linkRefs(r.note,r)+'</p>';
    h+='<div class="apps"><button type="button" data-rt="keep" class="'+(on?"on":"")+'">'+(on?"On the map":"Keep on the map")+'</button>'+
      '<button type="button" data-rt="fit">Show the whole route</button><button type="button" data-rt="year">Map in '+esc(yr(r.year))+'</button></div>';
    h+='<ol class="stops">'+r.stops.map(function(s){
      return '<li class="'+(s.via?"via":"")+'">'+(s.p?'<button type="button" class="chip" data-go="'+esc(s.p)+'">'+esc(s.n)+'</button>':'<span class="chip">'+esc(s.n)+'</span>')+
        ' '+(s.v||s.r?'<span class="refs">'+refLink(s)+'</span>':s.via?'<span class="small">on the way</span>':'')+
        (s.d?'<div class="small sd">'+linkRefs(s.d,r)+'</div>':'')+'</li>'}).join("")+'</ol>';
    if(r.refs&&r.refs.length) h+='<h3>Read</h3><div class="refs">'+r.refs.map(function(c){
      if(typeof c!=="string") return refLink(c);           // a passage of a Greek or Latin work
      return bibleLink(c.split(".").length===2?c+".1":c,esc(refLabel({v:c})))}).join("")+'</div>';
    h+='<p class="small">Tap a stretch of the line for that leg. Dashed: by sea. Faint dots: places on the way that the text doesn’t name. Routes drawn by hand from the texts.</p>';
    $("sBody").innerHTML=h; $("sheet").hidden=false;
    $("sBody").querySelector('[data-rt="keep"]').onclick=function(){setRoutes([id],!(S.journeys.indexOf(id)>=0)); openRoute(id)};
    $("sBody").querySelector('[data-rt="fit"]').onclick=function(){openRoute(id,true)};
    $("sBody").querySelector('[data-rt="year"]').onclick=function(){setYear(r.year)};
    setHash("journey="+encodeURIComponent(id));
  });
}
function legKm(r,i){                                       // the length of a leg, along the line drawn
  var m=0; r.legs.forEach(function(l){if(l.i===i) for(var k=1;k<l.c.length;k++) m+=map.distance(l.c[k-1],l.c[k])}); return m/1000;
}
function openLeg(id,i){
  journeys().then(function(){
    var r=JBY[id]; if(!r) return; i=Math.max(0,Math.min(i,r.stops.length-2));
    var a=r.stops[i], b=r.stops[i+1], legs=r.legs.filter(function(l){return l.i===i});
    if(S.journeys.indexOf(id)<0) tempRoutes[id]=1;
    syncRoutes(); hilite.clearLayers(); sel=null;
    var lb=L.latLngBounds([]);
    legs.forEach(function(l){
      if(S.ink){L.polyline(l.c,{color:"#000",weight:13,opacity:1,interactive:false}).addTo(hilite); L.polyline(l.c,{color:"#fff",weight:8,opacity:1,interactive:false}).addTo(hilite)}   // the leg between two outlines
      L.polyline(l.c,S.ink?{color:"#000",weight:4,opacity:1,dashArray:l.sea?"7 6":null,interactive:false}:{color:"#000",weight:9,opacity:.18,interactive:false}).addTo(hilite); l.c.forEach(function(c){lb.extend(c)})});
    if(!map.getBounds().contains(lb)) map.fitBounds(lb.pad(.3),fitPad({maxZoom:10}));     // a leg opened from Previous / Next or a link
    var sea=legs.some(function(l){return l.sea}), land=legs.some(function(l){return !l.sea}), km=legKm(r,i);
    $("sTitle").textContent=a.n+" → "+b.n;
    var h='<p class="muted"><span class="sw" style="background:'+r.col+'"></span>'+jno(r)+' <button type="button" class="linkish" data-rt="route">'+esc(r.t)+'</button> · leg '+(i+1)+' of '+(r.stops.length-1)+'</p>';
    h+='<p>'+(sea&&land?"By land and sea":sea?(r.g==="jesus"?"By boat":"By sea"):"By land")+', about '+(km<20?Math.round(km):Math.round(km/10)*10)+' km along the line drawn.</p>';
    function place(s,role){
      return '<div class="legend-stop"><b>'+role+'</b> '+(s.p?'<button type="button" class="chip" data-go="'+esc(s.p)+'">'+esc(s.n)+'</button>':'<span class="chip">'+esc(s.n)+'</span>')+
        ' '+(s.v||s.r?'<span class="refs">'+refLink(s)+'</span>':'<span class="small">not named in the text</span>')+
        (s.d?'<div class="small sd">'+linkRefs(s.d,r)+'</div>':'')+'</div>';
    }
    h+=place(a,"From")+place(b,"To");
    h+='<h3>How we know</h3><p>';
    if(!a.via&&!b.via) h+='Both places are named in the text'+(a.v||a.r?', at '+refLink(a):'')+((b.v||b.r)&&refLabel(b)!==refLabel(a)?' and '+refLink(b):'')+'. ';
    else h+=[a,b].filter(function(s){return s.via}).map(function(s){return esc(s.n)}).join(" and ")+' '+(a.via&&b.via?'are':'is')+' not named in the text: the route passes '+(a.via&&b.via?'them':'it')+' on the usual reading. ';
    h+=(sea?'The course is drawn as the shortest way by sea, round the coasts':'The way between them is drawn as a straight line')+'; the text doesn’t give the exact '+(sea?'course':'road')+'.</p>';
    if(r.how) h+='<p class="how">'+linkRefs(r.how,r)+'</p>';
    if(r.note) h+='<p class="small">'+linkRefs(r.note,r)+'</p>';
    h+='<p class="muted">'+esc(r.sub)+'</p>';
    h+='<div class="apps">'+(i>0?'<button type="button" data-rt="prev">‹ Previous leg</button>':'')+(i<r.stops.length-2?'<button type="button" data-rt="next">Next leg ›</button>':'')+
      '<button type="button" data-rt="route">The whole route</button></div>';
    $("sBody").innerHTML=h; $("sheet").hidden=false;
    [].forEach.call($("sBody").querySelectorAll('[data-rt="route"]'),function(x){x.onclick=function(){openRoute(id)}});
    var pv=$("sBody").querySelector('[data-rt="prev"]'), nx=$("sBody").querySelector('[data-rt="next"]');
    if(pv) pv.onclick=function(){openLeg(id,i-1)}; if(nx) nx.onclick=function(){openLeg(id,i+1)};
    setHash("journey="+encodeURIComponent(id)+"&leg="+(i+1));
  });
}
// ---- the key: the journeys on the map, by colour, and what the lines mean ----
var keyCtl=L.control({position:"topleft"});   // the place sheet covers the right
keyCtl.onAdd=function(){var d=L.DomUtil.create("div","rkey"); d.id="rkey"; d.hidden=true; L.DomEvent.disableClickPropagation(d); L.DomEvent.disableScrollPropagation(d); return d};
keyCtl.addTo(map);
var keyOpen=localStorage.getItem("am-key")!=="0";
function drawKey(){
  var el=$("rkey"), rs=shownRoutes(); el.hidden=!rs.length; if(!rs.length) return;
  el.innerHTML='<button type="button" class="kh" data-key>Key '+(keyOpen?"▾":"▸")+'</button>'+(keyOpen?
    '<div class="kb">'+rs.map(function(r){return '<button type="button" class="kr" data-kr="'+esc(r.id)+'"><span class="kl" style="background:'+r.col+'"></span>'+jno(r)+esc(r.t)+'</button>'}).join("")+
    '<div class="ks"><span class="kl"></span>by land <span class="kl dash"></span>by sea</div>'+
    '<div class="ks"><span class="kd"></span>named in the text <span class="kd via"></span>on the way</div></div>':'');
}
document.addEventListener("click",function(e){
  var k=e.target.closest&&e.target.closest("#rkey [data-key]"); if(k){keyOpen=!keyOpen; localStorage.setItem("am-key",keyOpen?"1":"0"); drawKey(); return}
  var kr=e.target.closest&&e.target.closest("#rkey [data-kr]"); if(kr) openRoute(kr.dataset.kr,true);
});
function clearTempRoutes(){if(Object.keys(tempRoutes).length){tempRoutes={}; syncRoutes()}}
function routesForRef(ref){                                // the routes that go with a chapter (ref=Acts.16)
  var p=String(ref).replace(/[ :]/g,".").split("."), ch=p[0]+"."+p[1];
  return journeys().then(function(){return JR.filter(function(r){return (r.refs||[]).some(function(x){return typeof x==="string"&&x===ch})})});
}
function buildJourneys(){
  journeys().then(function(){
    $("journeys").innerHTML=JGROUPS.map(function(g){
      var rs=JR.filter(function(r){return r.g===g.id});
      return '<div class="jg"><div class="jgh"><label class="chk"><input type="checkbox" data-g="'+esc(g.id)+'"> '+esc(g.t)+'</label>'+
        '<button type="button" class="ib go" data-fold aria-expanded="false" aria-label="List '+esc(g.t)+'">▸</button></div><div class="jgb" hidden>'+
        rs.map(function(r){return '<div class="jr"><label class="chk"><input type="checkbox" data-r="'+esc(r.id)+'"> <span class="sw" style="background:'+r.col+'"></span>'+jno(r)+' '+esc(r.t)+'</label>'+
          '<button type="button" class="ib go" data-open="'+esc(r.id)+'" title="Show this route" aria-label="Show '+esc(r.t)+'">›</button></div>'}).join("")+'</div></div>';
    }).join("");
    syncRoutes();
  });
  $("journeys").addEventListener("change",function(e){
    var t=e.target;
    if(t.dataset.g) setRoutes(JR.filter(function(r){return r.g===t.dataset.g}).map(function(r){return r.id}),t.checked);
    if(t.dataset.r) setRoutes([t.dataset.r],t.checked);
  });
  $("journeys").addEventListener("click",function(e){
    var o=e.target.closest("[data-open]"); if(o){$("panel").hidden=true; openRoute(o.dataset.open,true); return}
    var f=e.target.closest("[data-fold]"); if(f){var b=f.parentNode.nextSibling; b.hidden=!b.hidden; f.textContent=b.hidden?"▸":"▾"; f.setAttribute("aria-expanded",String(!b.hidden))}
  });
}

// ---- time ----
function syncTime(){
  $("allTime").checked=S.allTime; $("year").disabled=S.allTime; $("year").value=S.year;
  var per=PERIODS.filter(function(p){return Math.abs(p[1]-S.year)<=15})[0];
  $("yearLbl").textContent=S.allTime?"":yr(S.year)+(per?" · "+per[0]:"");
}
$("allTime").addEventListener("change",function(){S.allTime=this.checked; save(); syncTime(); syncAreas(); draw()});
$("year").addEventListener("input",function(){S.year=+this.value; syncTime(); clearTimeout(this.t); this.t=setTimeout(function(){save(); syncAreas(); draw()},120)});
$("yearLbl").addEventListener("click",function(){
  if(S.allTime) return;
  var i=PERIODS.findIndex(function(p){return p[1]>S.year}); S.year=(PERIODS[i<0?0:i]||PERIODS[0])[1]; syncTime(); save(); syncAreas(); draw();
});

// ---- regions, panels ----
$("regions").innerHTML=REGIONS.map(function(r){return '<button type="button" data-r="'+r[0]+'">'+esc(r[1])+'</button>'}).join("");
$("regions").addEventListener("click",function(e){
  var b=e.target.closest("button"); if(!b) return;
  var g=REGIONS.filter(function(x){return x[0]===b.dataset.r})[0];
  clearFocus();
  map.fitBounds(g[2]);
});
$("menuBtn").addEventListener("click",function(){$("panel").hidden=!$("panel").hidden});
document.addEventListener("click",function(e){var c=e.target.closest("[data-close]"); if(c){$(c.dataset.close).hidden=true; if(c.dataset.close==="sheet"){unselect(); clearTempRoutes(); setHash("")}}});
map.on("click",function(){$("panel").hidden=true; showHits(null)});

// ---- start ----
var GROUPS=[];
Promise.all([fetch("data/places.json").then(function(r){return r.json()}),fetch("data/refs.json").then(function(r){return r.json()}),fetch("data/layers.json").then(function(r){return r.json()})])
.then(function(a){
  P=a[0].p; GROUPS=a[0].groups; REFS=a[1]; LAYERS=a[2].layers;
  P.forEach(function(r){BYID[r[0]]=r});
  buildPanel(); setBase(S.ink?S.inkBase:S.base); syncTime(); syncAreas(); syncLines(); syncRoutes(); draw();
  if(location.hash.length>1) route(location.hash);
  if(pendingRoute){var u=pendingRoute; pendingRoute=null; route(u)}
  if(window.Capacitor&&Capacitor.Plugins&&Capacitor.Plugins.App){
    var A=Capacitor.Plugins.App;
    A.addListener("appUrlOpen",function(d){route(d.url)});
    if(A.getLaunchUrl) A.getLaunchUrl().then(function(d){if(d&&d.url) route(d.url)}).catch(function(){});
    A.addListener("backButton",function(){
      if(!$("hits").hidden) showHits(null); else if(!$("sheet").hidden){$("sheet").hidden=true; unselect(); clearFocus(); clearTempRoutes()} else if(!$("panel").hidden) $("panel").hidden=true; else A.exitApp();
    });
  }
}).catch(function(e){toast("Couldn't load the places: "+e,6000)});
window.addEventListener("hashchange",function(){route(location.hash)});
if("serviceWorker" in navigator&&location.protocol==="https:"&&!NATIVE) navigator.serviceWorker.register("sw.js").catch(function(){});
window.AncientMaps={route:route,openPlace:openPlace};
})();
