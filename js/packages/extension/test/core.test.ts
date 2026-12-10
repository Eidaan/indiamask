import { Vault } from "indimask";
import { beforeEach, describe, expect, it } from "vitest";
import {
  Guard,
  RESTORED_CLASS,
  SUPPORTED_HOSTS,
  findComposer,
  insertAtCaret,
  isSendButton,
  readComposer,
  restoreTokens,
  splitTokens,
  summarize,
  writeComposer,
} from "../src/core";
import { DEFAULTS, normalizeSettings, policyFor, siteActive } from "../src/settings";
import { showToast } from "../src/toast";

const PAN = "ABCPE1234F";
const PHONE = "98765 43210";

beforeEach(() => {
  document.body.innerHTML = "";
});

describe("composer helpers", () => {
  it("finds a textarea and a contenteditable ancestor", () => {
    document.body.innerHTML = `<textarea id="t"></textarea><div contenteditable="true" id="c"><p><span id="s">x</span></p></div><div id="n"></div>`;
    expect(findComposer(document.getElementById("t"))).toBe(document.getElementById("t"));
    expect(findComposer(document.getElementById("s"))).toBe(document.getElementById("c"));
    expect(findComposer(document.getElementById("n"))).toBeNull();
    expect(findComposer(null)).toBeNull();
  });

  it("writes a textarea through the native setter and fires input", () => {
    const t = document.createElement("textarea");
    document.body.append(t);
    let fired = 0;
    t.addEventListener("input", () => fired++);
    writeComposer(t, "hello");
    expect(readComposer(t)).toBe("hello");
    expect(fired).toBe(1);
  });

  it("inserts at the caret in a textarea", () => {
    const t = document.createElement("textarea");
    document.body.append(t);
    t.value = "ab";
    t.selectionStart = t.selectionEnd = 1;
    insertAtCaret(t, "XY");
    expect(t.value).toBe("aXYb");
    expect(t.selectionStart).toBe(3);
  });

  it("falls back to textContent on a contenteditable without execCommand", () => {
    const c = document.createElement("div");
    c.setAttribute("contenteditable", "true");
    c.textContent = "old";
    document.body.append(c);
    const doc = document as unknown as { execCommand: unknown };
    const saved = doc.execCommand;
    doc.execCommand = undefined;
    try {
      writeComposer(c, "new text");
      expect(c.textContent).toBe("new text");
      insertAtCaret(c, "!");
      expect(c.textContent).toBe("new text!");
    } finally {
      doc.execCommand = saved;
    }
  });

  it("reads a contenteditable and uses execCommand when the page supports it", () => {
    const c = document.createElement("div");
    c.setAttribute("contenteditable", "true");
    c.textContent = "draft";
    document.body.append(c);
    expect(readComposer(c)).toContain("draft");
    const doc = document as unknown as { execCommand: ((cmd: string, ui: boolean, v: string) => boolean) | undefined };
    const saved = doc.execCommand;
    const calls: string[] = [];
    doc.execCommand = (cmd, _ui, v) => {
      calls.push(`${cmd}:${v}`);
      c.textContent = v;
      return true;
    };
    try {
      writeComposer(c, "masked");
      insertAtCaret(c, "more");
      expect(calls).toEqual(["insertText:masked", "insertText:more"]);
    } finally {
      doc.execCommand = saved;
    }
  });

  it("recognises send buttons by label, test id or title", () => {
    document.body.innerHTML = `
      <button id="a" aria-label="Send prompt"><svg><path id="icon"/></svg></button>
      <button id="b" data-testid="send-button"></button>
      <div role="button" id="c" title="Submit"></div>
      <button id="d" aria-label="Stop generating"></button>
      <span id="e">send</span>`;
    expect(isSendButton(document.getElementById("icon"))).toBe(true);
    expect(isSendButton(document.getElementById("b"))).toBe(true);
    expect(isSendButton(document.getElementById("c"))).toBe(true);
    expect(isSendButton(document.getElementById("d"))).toBe(false);
    expect(isSendButton(document.getElementById("e"))).toBe(false);
    expect(isSendButton(null)).toBe(false);
  });
});

describe("Guard", () => {
  it("masks, counts and unmasks with one vault per tab", () => {
    const g = new Guard();
    const r = g.mask(`Mansi PAN ${PAN}, call ${PHONE}`);
    expect(r.text).not.toContain(PAN);
    expect(r.text).not.toContain(PHONE);
    expect(r.counts.PAN).toBe(1);
    expect(r.total).toBeGreaterThanOrEqual(2);
    expect(g.unmask(r.text)).toContain(PAN);
    // same value, same token across messages
    const again = g.mask(`PAN again ${PAN}`);
    expect(again.text).toContain(r.text.match(/\[PAN_\d+\]|PAN_\d+/)?.[0] ?? "missing");
  });

  it("honours a policy that switches an entity off", () => {
    const g = new Guard();
    g.setPolicy(policyFor({ ...DEFAULTS, disabledEntities: ["PAN"] }));
    expect(g.mask(`PAN ${PAN}`).text).toContain(PAN);
  });
});

describe("restoring replies", () => {
  function vaultWithPan(): { vault: Vault; token: string } {
    const g = new Guard();
    const token = g.mask(`PAN ${PAN}`).text.replace("PAN ", "").trim();
    return { vault: g.vault, token };
  }

  it("splits text into plain and restorable pieces", () => {
    const { vault, token } = vaultWithPan();
    const parts = splitTokens(`see ${token} and UNKNOWN_9`, vault);
    expect(parts.filter((p) => p.value !== undefined)).toHaveLength(1);
    expect(parts.map((p) => p.text).join("")).toBe(`see ${token} and UNKNOWN_9`);
  });

  it("wraps restored values in a mark and skips editable areas", () => {
    const { vault, token } = vaultWithPan();
    document.body.innerHTML = `<div id="reply"><p>Your PAN is ${token}.</p></div><textarea id="box">${token}</textarea><div contenteditable="true" id="ce">${token}</div>`;
    expect(restoreTokens(document.body, vault)).toBe(1);
    const mark = document.querySelector(`#reply mark.${RESTORED_CLASS}`);
    expect(mark?.textContent).toBe(PAN);
    expect(document.getElementById("reply")?.textContent).toBe(`Your PAN is ${PAN}.`);
    expect((document.getElementById("box") as HTMLTextAreaElement).value).toBe(token);
    expect(document.getElementById("ce")?.textContent).toBe(token);
    // idempotent: restored marks are not touched again
    expect(restoreTokens(document.body, vault)).toBe(0);
  });

  it("does nothing with an empty vault", () => {
    document.body.innerHTML = "<p>PAN_1</p>";
    expect(restoreTokens(document.body, new Vault())).toBe(0);
  });
});

describe("settings", () => {
  it("fills defaults and drops junk", () => {
    expect(normalizeSettings(null)).toEqual(DEFAULTS);
    const s = normalizeSettings({
      enabled: false,
      maskOnPaste: "yes",
      disabledSites: ["claude.ai", 4],
      disabledEntities: ["PAN", "NOT_A_TYPE"],
    });
    expect(s.enabled).toBe(false);
    expect(s.maskOnPaste).toBe(true);
    expect(s.disabledSites).toEqual(["claude.ai"]);
    expect(s.disabledEntities).toEqual(["PAN"]);
  });

  it("decides whether a site is active", () => {
    expect(siteActive(DEFAULTS, "claude.ai")).toBe(true);
    expect(siteActive({ ...DEFAULTS, disabledSites: ["claude.ai"] }, "claude.ai")).toBe(false);
    expect(siteActive({ ...DEFAULTS, enabled: false }, "chatgpt.com")).toBe(false);
    expect(SUPPORTED_HOSTS).toContain("gemini.google.com");
  });

  it("summarises counts for the toast", () => {
    expect(summarize({ PAN: 1, PHONE: 2 })).toBe("PAN, 2 PHONE");
  });
});

describe("toast", () => {
  it("mounts one host element and reuses it", () => {
    showToast("Masked PAN", 10);
    showToast("Masked PHONE", 10);
    expect(document.querySelectorAll("indimask-toast")).toHaveLength(1);
  });

  it("hides itself after the timeout", async () => {
    showToast("Masked PAN", 1);
    await new Promise((r) => setTimeout(r, 10));
    expect(document.querySelectorAll("indimask-toast")).toHaveLength(1);
  });
});
