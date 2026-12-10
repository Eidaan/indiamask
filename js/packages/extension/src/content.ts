import { Vault } from "indimask";
import {
  type Composer,
  Guard,
  findComposer,
  insertAtCaret,
  isSendButton,
  readComposer,
  restoreTokens,
  summarize,
  writeComposer,
} from "./core.js";
import { DEFAULTS, type Settings, normalizeSettings, policyFor, siteActive } from "./settings.js";
import { showToast } from "./toast.js";

const host = location.hostname;
const vaultKey = `vault:${host}`;
let settings: Settings = DEFAULTS;
const guard = new Guard();
let lastComposer: Composer | null = null;
let restoreQueued = false;

const active = (): boolean => siteActive(settings, host);

async function persist(counts: Record<string, number>): Promise<void> {
  try {
    await chrome.storage.session.set({ [vaultKey]: guard.vault.toObject() });
    const { stats } = await chrome.storage.local.get("stats");
    const s = (stats && typeof stats === "object" ? stats : { total: 0, byType: {} }) as {
      total: number;
      byType: Record<string, number>;
    };
    for (const [t, n] of Object.entries(counts)) {
      s.total += n;
      s.byType[t] = (s.byType[t] ?? 0) + n;
    }
    await chrome.storage.local.set({ stats: s });
  } catch {
    // Storage can fail while the extension reloads; masking still happened.
  }
}

function onPaste(e: ClipboardEvent): void {
  if (!active() || !settings.maskOnPaste) return;
  const composer = findComposer(e.target);
  const text = e.clipboardData?.getData("text/plain");
  if (!composer || !text) return;
  const out = guard.mask(text);
  if (out.total === 0) return;
  e.preventDefault();
  e.stopImmediatePropagation();
  insertAtCaret(composer, out.text);
  void persist(out.counts);
  showToast(`Masked before pasting: ${summarize(out.counts)}. The AI sees tokens; replies show your values here.`);
}

/** Returns true when the send was stopped so the user can review the masked prompt. */
function maskBeforeSend(composer: Composer | null, e: Event): boolean {
  if (!active() || !settings.checkOnSend || !composer) return false;
  const text = readComposer(composer);
  if (!text.trim()) return false;
  const out = guard.mask(text);
  if (out.total === 0) return false;
  e.preventDefault();
  e.stopImmediatePropagation();
  writeComposer(composer, out.text);
  void persist(out.counts);
  showToast(`Masked ${summarize(out.counts)} in your message. Check it, then send again.`);
  return true;
}

function onKeyDown(e: KeyboardEvent): void {
  if (e.key !== "Enter" || e.shiftKey || e.altKey || e.isComposing) return;
  const composer = findComposer(e.target);
  if (composer) maskBeforeSend(composer, e);
}

function onClick(e: MouseEvent): void {
  if (!(e.target instanceof Element) || !isSendButton(e.target)) return;
  const composer = findComposer(document.activeElement) ?? lastComposer;
  maskBeforeSend(composer?.isConnected ? composer : null, e);
}

function onFocusIn(e: FocusEvent): void {
  const c = findComposer(e.target);
  if (c) lastComposer = c;
}

function queueRestore(): void {
  if (restoreQueued || !active() || !settings.restoreReplies || guard.vault.size === 0) return;
  restoreQueued = true;
  requestAnimationFrame(() => {
    restoreQueued = false;
    restoreTokens(document.body, guard.vault);
  });
}

async function init(): Promise<void> {
  const [{ settings: raw }, session] = await Promise.all([
    chrome.storage.local.get("settings"),
    chrome.storage.session.get(vaultKey).catch(() => ({}) as Record<string, unknown>),
  ]);
  settings = normalizeSettings(raw);
  guard.setPolicy(policyFor(settings));
  const saved = (session as Record<string, unknown>)[vaultKey];
  if (saved) {
    try {
      guard.vault = Vault.fromObject(saved);
    } catch {
      guard.vault = new Vault();
    }
  }
  chrome.storage.onChanged.addListener((changes, area) => {
    if (area === "local" && changes.settings) {
      settings = normalizeSettings(changes.settings.newValue);
      guard.setPolicy(policyFor(settings));
    }
    const v = area === "session" ? changes[vaultKey] : undefined;
    if (v) {
      // Other tabs on this site share the vault, so adopt the newest copy (or a reset from the popup).
      try {
        guard.vault = v.newValue === undefined ? new Vault() : Vault.fromObject(v.newValue);
      } catch {
        // Keep the current vault if the stored copy is unreadable.
      }
      queueRestore();
    }
  });
  document.addEventListener("paste", onPaste, true);
  document.addEventListener("keydown", onKeyDown, true);
  document.addEventListener("click", onClick, true);
  document.addEventListener("focusin", onFocusIn, true);
  new MutationObserver(queueRestore).observe(document.documentElement, {
    childList: true,
    subtree: true,
    characterData: true,
  });
  queueRestore();
}

void init();
