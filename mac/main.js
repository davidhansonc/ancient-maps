// The Mac app: the same web app as the Android app (app/), in an Electron window. Built by .github/workflows/mac.yml,
// which copies app/ into mac/www/.
//
// The pages are served from app://maps/ (not file://), so they keep one origin and their settings survive updates.
// Links in: ancientmaps://open?place=...|q=...|ref=Acts.17|w=...&r=... (from Greek Reader and the others) are handed to
// the page's router (window.AncientMaps.route). Links out: greekbible://, ancienttexts:// (and the older greekreader://,
// anereader://) open the app that takes them, if this Mac has one; web links open in the browser.
const { app, BrowserWindow, Menu, protocol, net, shell, ipcMain, screen } = require("electron");
const path = require("path");
const fs = require("fs");
const { pathToFileURL } = require("url");

const WWW = path.join(__dirname, "www");
const START = "app://maps/index.html";
const APPS = /^(greekbible|ancienttexts|greekreader|anereader):\/\//;

protocol.registerSchemesAsPrivileged([
  { scheme: "app", privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true } },
]);
if (!app.requestSingleInstanceLock()) app.quit();
app.setAsDefaultProtocolClient("ancientmaps");

let win = null, pending = null, loaded = false;

function route(url) {
  if (!/^ancientmaps:/.test(url || "")) return;
  if (!win || !loaded) { pending = url; return; }
  win.webContents.executeJavaScript("window.AncientMaps&&AncientMaps.route(" + JSON.stringify(url) + ")").catch(() => {});
  if (win.isMinimized()) win.restore();
  win.focus();
}
app.on("open-url", (e, url) => { e.preventDefault(); route(url); });          // macOS
app.on("second-instance", (_e, argv) => {                                     // Windows / Linux
  const u = argv.find((a) => a.startsWith("ancientmaps:"));
  if (u) route(u); else if (win) win.focus();
});

const stateFile = () => path.join(app.getPath("userData"), "window.json");
function loadBounds() {
  try {
    const b = JSON.parse(fs.readFileSync(stateFile(), "utf8"));
    const area = screen.getDisplayMatching(b).workArea;
    if (b.x < area.x + area.width && b.y < area.y + area.height && b.x + b.width > area.x && b.y + b.height > area.y) return b;
  } catch (e) {}
  return { width: 1280, height: 860 };
}

ipcMain.on("openUrl", (e, url) => {
  url = String(url || "");
  if (!APPS.test(url) || !app.getApplicationNameForProtocol(url)) { e.returnValue = false; return; }
  shell.openExternal(url).catch(() => {});
  e.returnValue = true;
});

function external(url) { if (/^(https?|mailto):/i.test(url) || APPS.test(url)) shell.openExternal(url).catch(() => {}); }

function createWindow() {
  win = new BrowserWindow({
    ...loadBounds(), minWidth: 420, minHeight: 420, title: "Ancient Maps", backgroundColor: "#efe2c4", show: false,
    webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, sandbox: false, spellcheck: false },
  });
  win.once("ready-to-show", () => win.show());
  win.webContents.on("did-finish-load", () => {
    loaded = true;
    // the page loads its places asynchronously; give it a moment before a link that opened the app
    if (pending) { const u = pending; pending = null; setTimeout(() => route(u), 1500); }
  });
  if (process.env.AM_SMOKE) {                                 // launch test in the GitHub build (mac.yml)
    win.webContents.once("did-finish-load", () => {
      setTimeout(() => win.webContents.executeJavaScript("document.title+' | '+(window.AncientMaps?'router ok':'no router')+' | '+document.querySelectorAll('#regions button').length+' regions'")
        .then((t) => { console.log("SMOKE OK: " + t); app.exit(0); }), 3000);
    });
    win.webContents.once("did-fail-load", (_e, code, desc) => { console.log("SMOKE FAIL: " + code + " " + desc); app.exit(2); });
  }
  win.on("close", () => { try { fs.writeFileSync(stateFile(), JSON.stringify(win.getNormalBounds())); } catch (e) {} });
  win.on("closed", () => { win = null; loaded = false; });
  win.webContents.setWindowOpenHandler(({ url }) => { external(url); return { action: "deny" }; });
  win.webContents.on("will-navigate", (e, url) => {
    if (url.startsWith("app://maps/")) return;
    e.preventDefault();
    external(url);
  });
  win.loadURL(START);
}

function buildMenu() {
  const js = (code) => () => { if (win) win.webContents.executeJavaScript(code).catch(() => {}); };
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    { role: "appMenu" },
    { role: "fileMenu" },
    { role: "editMenu" },
    {
      label: "Map",
      submenu: [
        { label: "Find a Place…", accelerator: "Cmd+F", click: js("document.getElementById('q').focus()") },
        { label: "Layers and Settings", accelerator: "Cmd+L", click: js("document.getElementById('menuBtn').click()") },
        { label: "Whole Map", accelerator: "Cmd+0", click: js("AncientMaps.route('#region=all')") },
      ],
    },
    {
      label: "View",
      submenu: [{ role: "reload" }, { role: "toggleDevTools" }, { type: "separator" }, { role: "togglefullscreen" }],
    },
    { role: "windowMenu" },
  ]));
}

app.whenReady().then(() => {
  protocol.handle("app", (req) => {
    const u = new URL(req.url);
    const rel = decodeURIComponent(u.pathname).replace(/^\/+/, "") || "index.html";
    const file = path.normalize(path.join(WWW, rel));
    if (file !== WWW && !file.startsWith(WWW + path.sep)) return new Response("Not found", { status: 404 });
    return net.fetch(pathToFileURL(file).toString());
  });
  buildMenu();
  createWindow();
  const arg = process.argv.find((a) => a.startsWith("ancientmaps:"));
  if (arg) route(arg);
  app.on("activate", () => { if (!win) createWindow(); });
});
app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
