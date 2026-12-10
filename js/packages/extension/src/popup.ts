import { entityInfo } from "indimask";
import { type Settings, normalizeSettings } from "./settings.js";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;

async function activeHost(): Promise<string | null> {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  try {
    return tab?.url ? new URL(tab.url).hostname : null;
  } catch {
    return null;
  }
}

async function save(s: Settings): Promise<void> {
  await chrome.storage.local.set({ settings: s });
}

async function main(): Promise<void> {
  const [{ settings: raw, stats }, host] = await Promise.all([
    chrome.storage.local.get(["settings", "stats"]),
    activeHost(),
  ]);
  let s = normalizeSettings(raw);
  $("host").textContent = host ?? "this site";
  $<HTMLElement>("total").textContent = String((stats as { total?: number } | undefined)?.total ?? 0);

  const bind = (id: "enabled" | "maskOnPaste" | "checkOnSend" | "restoreReplies"): void => {
    const box = $<HTMLInputElement>(id);
    box.checked = s[id];
    box.addEventListener("change", () => {
      s = { ...s, [id]: box.checked };
      void save(s);
    });
  };
  bind("enabled");
  bind("maskOnPaste");
  bind("checkOnSend");
  bind("restoreReplies");

  const site = $<HTMLInputElement>("site");
  site.disabled = !host;
  site.checked = !host || !s.disabledSites.includes(host);
  site.addEventListener("change", () => {
    if (!host) return;
    const others = s.disabledSites.filter((h) => h !== host);
    s = { ...s, disabledSites: site.checked ? others : [...others, host] };
    void save(s);
  });

  const grid = $("entities");
  for (const e of entityInfo()) {
    const label = document.createElement("label");
    label.title = e.description;
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = !s.disabledEntities.includes(e.type);
    box.addEventListener("change", () => {
      const rest = s.disabledEntities.filter((t) => t !== e.type);
      s = { ...s, disabledEntities: box.checked ? rest : [...rest, e.type] };
      void save(s);
    });
    label.append(box, document.createTextNode(e.label));
    grid.append(label);
  }

  const forget = $<HTMLButtonElement>("forget");
  forget.disabled = !host;
  forget.addEventListener("click", async () => {
    if (!host) return;
    await chrome.storage.session.remove(`vault:${host}`);
    forget.textContent = "Forgotten";
    forget.disabled = true;
  });
}

void main();
