/** DOM logic for the content script, kept free of chrome.* so it can be unit tested. */
import { Masker, type Policy, Vault, unmask } from "indimask";

export const SUPPORTED_HOSTS = [
  "chatgpt.com",
  "chat.openai.com",
  "claude.ai",
  "gemini.google.com",
  "copilot.microsoft.com",
] as const;

export const RESTORED_CLASS = "indimask-restored";
const TOKEN_HINT = /\[?[A-Za-z][A-Za-z0-9_]*_[0-9]+\]?/;

export type Composer = HTMLTextAreaElement | HTMLElement;

/** The prompt box the user is typing in, if the event target is inside one. */
export function findComposer(target: EventTarget | null): Composer | null {
  if (!(target instanceof Element)) return null;
  if (target instanceof HTMLTextAreaElement) return target;
  const editable = target.closest<HTMLElement>('[contenteditable="true"], [contenteditable=""]');
  return editable ?? null;
}

export function readComposer(el: Composer): string {
  if (el instanceof HTMLTextAreaElement) return el.value;
  return el.innerText ?? el.textContent ?? "";
}

/** Replace the whole composer text in a way rich editors (ProseMirror, Quill) and React notice. */
export function writeComposer(el: Composer, text: string): void {
  el.focus();
  if (el instanceof HTMLTextAreaElement) {
    const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value")?.set;
    if (setter) setter.call(el, text);
    else el.value = text;
    el.dispatchEvent(new Event("input", { bubbles: true }));
    return;
  }
  const sel = el.ownerDocument.getSelection();
  if (sel) {
    const range = el.ownerDocument.createRange();
    range.selectNodeContents(el);
    sel.removeAllRanges();
    sel.addRange(range);
  }
  const doc = el.ownerDocument as Document & { execCommand?: (c: string, ui: boolean, v: string) => boolean };
  const ok = typeof doc.execCommand === "function" && doc.execCommand("insertText", false, text);
  if (!ok) {
    el.textContent = text;
    el.dispatchEvent(new InputEvent("input", { bubbles: true, inputType: "insertText", data: text }));
  }
}

/** Insert text at the caret (used for a masked paste). */
export function insertAtCaret(el: Composer, text: string): void {
  if (el instanceof HTMLTextAreaElement) {
    const start = el.selectionStart ?? el.value.length;
    const end = el.selectionEnd ?? start;
    writeComposer(el, el.value.slice(0, start) + text + el.value.slice(end));
    el.selectionStart = el.selectionEnd = start + text.length;
    return;
  }
  const doc = el.ownerDocument as Document & { execCommand?: (c: string, ui: boolean, v: string) => boolean };
  const ok = typeof doc.execCommand === "function" && doc.execCommand("insertText", false, text);
  if (!ok) {
    el.textContent = (el.textContent ?? "") + text;
    el.dispatchEvent(new InputEvent("input", { bubbles: true, inputType: "insertText", data: text }));
  }
}

/** True for a button that submits the prompt on the supported sites (and most chat UIs). */
export function isSendButton(el: Element | null): boolean {
  const btn = el?.closest("button, [role='button']");
  if (!btn) return false;
  const label = [btn.getAttribute("aria-label"), btn.getAttribute("data-testid"), btn.getAttribute("title")]
    .filter(Boolean)
    .join(" ");
  return /\b(send|submit)\b|send-button|send_button/i.test(label);
}

export interface MaskOutcome {
  text: string;
  counts: Record<string, number>;
  total: number;
}

/** One tab's masking state: a masker for the current settings and the tab's vault. */
export class Guard {
  private masker: Masker;
  vault: Vault;

  constructor(policy?: Policy, vault?: Vault) {
    this.masker = new Masker(policy);
    this.vault = vault ?? new Vault();
  }

  setPolicy(policy: Policy): void {
    this.masker = new Masker(policy);
  }

  mask(text: string): MaskOutcome {
    const r = this.masker.mask(text, this.vault);
    const counts = r.counts();
    return { text: r.text, counts, total: r.entities.length };
  }

  unmask(text: string): string {
    return unmask(text, this.vault);
  }
}

function insideEditable(node: Node): boolean {
  const el = node.parentElement;
  if (!el) return false;
  return Boolean(
    el.closest(
      `textarea, input, [contenteditable="true"], [contenteditable=""], script, style, noscript, .${RESTORED_CLASS}`,
    ),
  );
}

/**
 * Show original values in place of tokens inside the page (display only: nothing is sent).
 * Each restored value is wrapped in a <mark> so the user can see it was restored locally.
 * Returns how many tokens were restored.
 */
export function restoreTokens(root: Node, vault: Vault): number {
  if (vault.size === 0) return 0;
  const doc = root.ownerDocument ?? (root as Document);
  const walker = doc.createTreeWalker(root, 4 /* NodeFilter.SHOW_TEXT */);
  const targets: Text[] = [];
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const t = n as Text;
    if (t.data && TOKEN_HINT.test(t.data) && !insideEditable(t)) targets.push(t);
  }
  let restored = 0;
  for (const t of targets) {
    const parts = splitTokens(t.data, vault);
    if (!parts.some((p) => p.value !== undefined)) continue;
    const frag = doc.createDocumentFragment();
    for (const p of parts) {
      if (p.value === undefined) frag.appendChild(doc.createTextNode(p.text));
      else {
        const mark = doc.createElement("mark");
        mark.className = RESTORED_CLASS;
        mark.title = `${p.text} restored on this device by indimask`;
        mark.textContent = p.value;
        frag.appendChild(mark);
        restored++;
      }
    }
    t.replaceWith(frag);
  }
  return restored;
}

interface Piece {
  text: string;
  value?: string;
}

/** Split text into plain pieces and token pieces that the vault can restore. */
export function splitTokens(text: string, vault: Vault): Piece[] {
  const out: Piece[] = [];
  const marker = "\u0000";
  // Unmask each candidate on its own so we know exactly which spans changed.
  const rx =
    /\[[ \t]*[A-Za-z][A-Za-z0-9_]*?_[0-9]+[ \t]*\]|(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9_]*?_[0-9]+(?![A-Za-z0-9_])/g;
  let pos = 0;
  for (let m = rx.exec(text); m; m = rx.exec(text)) {
    const restored = unmask(m[0], vault);
    if (restored === m[0] || restored.includes(marker)) continue;
    if (m.index > pos) out.push({ text: text.slice(pos, m.index) });
    out.push({ text: m[0], value: restored });
    pos = m.index + m[0].length;
  }
  if (pos < text.length) out.push({ text: text.slice(pos) });
  return out;
}

export function summarize(counts: Record<string, number>): string {
  return Object.entries(counts)
    .map(([t, n]) => (n > 1 ? `${n} ${t}` : t))
    .join(", ");
}
