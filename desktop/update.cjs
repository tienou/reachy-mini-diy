/** Install the available release on the first click and let the platform relaunch the app. */
function onUpdateClick(updater, status) {
  let busy = false;
  let installing = false;
  updater.autoDownload = false;
  updater.autoInstallOnAppQuit = false;
  updater.autoRunAppAfterInstall = true;
  updater.on("error", () => { installing = false; status("updateError"); });
  return async () => {
    if (busy || installing) return;
    busy = true;
    try {
      status("checking");
      const result = await updater.checkForUpdates();
      if (!result) return status("updateError");
      if (!result.isUpdateAvailable) return status("upToDate");
      status("downloading");
      await updater.downloadUpdate();
      status("installing");
      installing = true;
      updater.quitAndInstall(true, true);
    } catch {
      installing = false;
      status("updateError");
    } finally {
      busy = false;
    }
  };
}
module.exports = {onUpdateClick};
