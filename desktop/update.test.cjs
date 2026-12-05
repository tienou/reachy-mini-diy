const {test} = require("node:test");
const assert = require("node:assert/strict");
const {EventEmitter} = require("node:events");
const {onUpdateClick} = require("./update.cjs");

test("One click installs silently, duplicate clicks during download are ignored", async () => {
  const calls = [];
  const updater = new EventEmitter();
  let resolve;
  updater.checkForUpdates = async () => ({isUpdateAvailable: true});
  updater.downloadUpdate = () => new Promise(done => { resolve = done; });
  updater.quitAndInstall = (...options) => calls.push(options);
  const click = onUpdateClick(updater, state => calls.push(state));
  const pending = click();
  await Promise.resolve();
  await click();
  resolve();
  await pending;
  await click();
  assert.deepEqual(calls, ["checking", "downloading", "installing", [true, true]]);
});

test("An offline check can be retried and an up-to-date app stays open", async () => {
  const states = [];
  const updater = new EventEmitter();
  updater.checkForUpdates = async () => { throw Error("offline"); };
  const click = onUpdateClick(updater, state => states.push(state));
  await click();
  updater.checkForUpdates = async () => ({isUpdateAvailable: false});
  await click();
  assert.deepEqual(states, ["checking", "updateError", "checking", "upToDate"]);
});
