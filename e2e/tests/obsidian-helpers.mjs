// The built Obsidian plugin (`frontend/dist/obsidian`), loaded as Obsidian loads it, in an
// Obsidian held in memory (`frontend/obsidian/stub.mjs`): its requests go to the real app.
import { readFileSync } from "node:fs";
import vm from "node:vm";
import * as obsidian from "../../frontend/obsidian/stub.mjs";
import { call } from "./helpers.mjs";

const BUILT = new URL("../../frontend/dist/obsidian/main.js", import.meta.url);

function builtPlugin() {
  globalThis.window ??= globalThis;
  const module = { exports: {} };
  const code = `(function (module, exports, require) {${readFileSync(BUILT, "utf8")}\n})`;
  vm.runInThisContext(code)(module, module.exports, (name) => {
    if (name !== "obsidian") throw new Error(`the plugin asks for ${name}`);
    return obsidian;
  });
  return module.exports.default ?? module.exports;
}

/** A vault with the plugin, not connected yet. */
export class Vault {
  constructor() {
    this.app = new obsidian.App();
    const Plugin = builtPlugin();
    this.plugin = new Plugin(this.app, {});
    this.plugin.onload();
  }

  /** What the settings' button „Verbinden“ does. */
  async connect(address, key, folder) {
    this.plugin.tab.typed = { address, key, folder };
    this.plugin.tab.display = () => {};
    await this.plugin.tab.connect();
    await this.sync();
  }

  /** One run a person asks for; throws what the plugin would show as an error. */
  async sync() {
    await this.plugin.now();
    const [standing] = this.plugin.standing.values();
    if (!standing || standing.error) throw new Error(`sync: ${standing?.error}`);
    return standing.report;
  }

  paths() {
    const files = [...this.app.vault.all.values()].filter((f) => f instanceof obsidian.TFile);
    return files.map((f) => f.path).sort();
  }

  text(path) {
    return this.app.vault.read(this.app.vault.getFileByPath(path));
  }

  async write(path, text) {
    const file = this.app.vault.getFileByPath(path);
    if (file) return this.app.vault.modify(file, text);
    return this.app.vault.create(path, text);
  }

  close() {
    this.plugin.unload();
  }
}

export async function obsidianSwitch(admin, enabled) {
  const settings = await call(admin, "GET", "/api/admin/integration-settings");
  if (settings.obsidian_enabled === enabled) return;
  await call(admin, "PUT", "/api/admin/integration-settings", {
    obsidian_enabled: enabled,
    version: settings.version,
  });
}
