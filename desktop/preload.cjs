const {contextBridge, ipcRenderer} = require("electron");
contextBridge.exposeInMainWorld("reachyDesktop", {
  allowMicrophone: () => ipcRenderer.invoke("allow-microphone"),
  update: () => ipcRenderer.invoke("update"),
  onStatus: cb => ipcRenderer.on("update-status", (_, key) => cb(key))
});
