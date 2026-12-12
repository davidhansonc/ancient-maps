// What the page (app/app.js) looks for when it runs in the Mac app: window.AMNative.openUrl opens a link in another app
// (Greek Bible, Greek Reader, ANE Reader) and says whether one took it.
const { contextBridge, ipcRenderer } = require("electron");
contextBridge.exposeInMainWorld("AMNative", {
  platform: "mac",
  openUrl(url) { return ipcRenderer.sendSync("openUrl", String(url)); },
});
