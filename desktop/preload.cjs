const {contextBridge, ipcRenderer} = require("electron");
contextBridge.exposeInMainWorld("reachyDesktop", {
  devices: () => ipcRenderer.invoke("device-preferences"),
  saveDevice: (kind, device) => ipcRenderer.invoke("save-device", kind, device),
  allowMicrophone: () => ipcRenderer.invoke("allow-microphone"),
  update: () => ipcRenderer.invoke("update"),
  onStatus: cb => ipcRenderer.on("update-status", (_, key) => cb(key))
});
