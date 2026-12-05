const {contextBridge, ipcRenderer} = require("electron");
contextBridge.exposeInMainWorld("reachyDesktop", {
  update: () => ipcRenderer.invoke("update"),
  onStatus: cb => ipcRenderer.on("update-status", (_, key) => cb(key))
});
