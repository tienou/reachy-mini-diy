const {app, BrowserWindow, session, ipcMain, dialog, shell, systemPreferences} = require("electron");
const {autoUpdater} = require("electron-updater");
const {spawn} = require("node:child_process");
const readline = require("node:readline");
const path = require("node:path");
let backend, window3d, origin, quitting = false, updateState = "update";
const executable = path.join(process.resourcesPath, "runtime", process.platform === "win32" ? "reachy-engine.exe" : "reachy-engine");

function status(key) {
  updateState = key;
  if (window3d && !window3d.isDestroyed()) window3d.webContents.send("update-status", key);
}
async function launch() {
  backend = spawn(executable, ["--desktop", "--sans-navigateur"], {windowsHide:true,
    env:{...process.env, REACHY_MODELS:path.join(process.resourcesPath,"models"),
         REACHY_PREFERENCES:path.join(app.getPath("userData"),"language.txt"), PYTHONIOENCODING:"utf-8"}});
  let errorTail = "";
  backend.stderr.on("data", data => { errorTail = (errorTail + data).slice(-1800); });
  const url = await new Promise((resolve,reject) => {
    backend.once("error", reject);
    backend.once("exit", code => {
      if (!origin) reject(Error(errorTail || "Simulator exit " + code));
      else if (!quitting) { dialog.showErrorBox("Atelier Reachy", errorTail || "Simulator stopped"); app.quit(); }
    });
    readline.createInterface({input:backend.stdout}).on("line", line => {
      if (/^http:\/\/127\.0\.0\.1:[0-9]+\/$/.test(line)) resolve(line);
    });
  });
  origin = new URL(url).origin;
  window3d = new BrowserWindow({width:1180,height:800,autoHideMenuBar:true,webPreferences:{
    preload:path.join(__dirname,"preload.cjs"),contextIsolation:true,nodeIntegration:false,sandbox:true}});
  const allowed = (wc, permission) => wc === window3d.webContents && wc.getURL().startsWith(origin+"/") && permission === "media";
  session.defaultSession.setPermissionCheckHandler((wc,p) => allowed(wc,p));
  session.defaultSession.setPermissionRequestHandler(async (wc,p,cb,details) => {
    const types = details.mediaTypes || [];
    if (!allowed(wc,p) || !types.length || !types.every(type=>type==="video" || type==="audio")) return cb(false);
    if (process.platform !== "darwin") return cb(true);
    const access = await Promise.all(types.map(type=>systemPreferences.askForMediaAccess(type==="audio"?"microphone":"camera").catch(()=>false)));
    cb(access.every(Boolean));
  });
  window3d.webContents.setWindowOpenHandler(()=>({action:"deny"}));
  window3d.webContents.on("will-navigate",(e,u)=>{if(new URL(u).origin!==origin)e.preventDefault();});
  autoUpdater.autoDownload = false;
  ipcMain.handle("allow-microphone", async e => {
    if (e.sender !== window3d.webContents) return false;
    return process.platform !== "darwin" || await systemPreferences.askForMediaAccess("microphone");
  });
  autoUpdater.on("error",()=>status("updateError"));
  autoUpdater.on("update-not-available",()=>status("upToDate"));
  autoUpdater.on("update-downloaded",()=>status("installUpdate"));
  ipcMain.handle("update",async e=>{
    if(e.sender!==window3d.webContents)return;
    try {
      if(process.platform==="darwin"){
        await shell.openExternal("https://github.com/tienou/reachy-mini-diy/releases");
        return;
      }
      if(updateState==="installUpdate"){quitting=true;autoUpdater.quitAndInstall();return;}
      if(updateState==="checking" || updateState==="downloading")return;
      status("checking");
      const result=await autoUpdater.checkForUpdates();
      if(result?.isUpdateAvailable){status("downloading");await autoUpdater.downloadUpdate();}
      else status("upToDate");
    } catch {status("updateError");}
  });
  await window3d.loadURL(url);
}
app.on("before-quit",()=>{quitting=true;backend?.stdin?.end();});
app.on("window-all-closed",()=>app.quit());
app.whenReady().then(launch).catch(e=>{dialog.showErrorBox("Atelier Reachy",String(e));app.quit();});
