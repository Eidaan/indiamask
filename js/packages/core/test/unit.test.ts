import { createHash, createHmac, randomBytes } from "node:crypto";
import { describe, expect, it } from "vitest";
import {
  Analyzer,
  ENTITY_TYPES,
  Masker,
  MaskingError,
  Policy,
  PolicyError,
  StreamUnmasker,
  VERSION,
  Vault,
  VaultError,
  canonical,
  detect,
  entityInfo,
  gstinCheckChar,
  luhnOk,
  mask,
  maskJson,
  normalize,
  unmask,
  verhoeffCheckDigit,
  verhoeffOk,
} from "../src/index.js";
import { hmacSha256, sha256, toHex, utf8 } from "../src/sha256.js";

describe("sha256 / hmac match node:crypto", () => {
  it("for random inputs", () => {
    for (let n = 0; n < 200; n++) {
      const data = randomBytes(n * 3);
      const key = randomBytes(n % 90);
      expect(toHex(sha256(data))).toBe(createHash("sha256").update(data).digest("hex"));
      expect(toHex(hmacSha256(key, data))).toBe(createHmac("sha256", key).update(data).digest("hex"));
    }
  });
  it("utf8 matches Buffer", () => {
    for (const s of ["", "abc", "आधार", "🙂x", "\ud800x", "x\udc00"])
      expect([...utf8(s)]).toEqual([...Buffer.from(s, "utf8")]);
  });
});

describe("validators", () => {
  it("verhoeff roundtrip and single-digit errors", () => {
    for (let i = 0; i < 300; i++) {
      const base = String(2 + (i % 8)) + String(Math.floor(Math.random() * 1e10)).padStart(10, "0");
      const full = base + verhoeffCheckDigit(base);
      expect(verhoeffOk(full)).toBe(true);
      const pos = i % 12;
      const flipped = full.slice(0, pos) + String((Number(full[pos]) + 1 + (i % 9)) % 10) + full.slice(pos + 1);
      expect(verhoeffOk(flipped)).toBe(false);
    }
  });
  it("luhn and gstin", () => {
    expect(luhnOk("4111111111111111")).toBe(true);
    expect(luhnOk("4111111111111112")).toBe(false);
    expect(gstinCheckChar("27AAPFU0939F1Z")).toBe("V");
  });
});

describe("api", () => {
  it("exports", () => {
    expect(VERSION).toMatch(/^\d+\.\d+\.\d+/);
    expect(ENTITY_TYPES).toHaveLength(20);
    expect(entityInfo()[0]?.type).toBe("AADHAAR");
  });

  it("round trips", () => {
    const t = "PAN ABCPE1234F, Aadhaar 2345 6789 0124, UPI eidaan@ybl";
    const r = mask(t);
    expect(r.found).toBe(true);
    expect(r.text).not.toContain("ABCPE1234F");
    expect(unmask(r.text, r.vault)).toBe(t);
    const audit = JSON.stringify(r.audit());
    expect(audit).not.toContain("ABCPE");
    expect(r.audit()).toEqual({
      policy: "default",
      total: 3,
      entities: { AADHAAR: 1, PAN: 1, UPI_ID: 1 },
      actions: { token: 3 },
    });
  });

  it("shares a vault across calls", () => {
    const v = new Vault();
    expect(mask("PAN ABCPE1234F", { vault: v }).text).toBe("PAN [PAN_1]");
    expect(mask("again ABCPE1234F", { vault: v }).text).toBe("again [PAN_1]");
    expect(v.size).toBe(1);
  });

  it("hash needs a key and is keyed", () => {
    expect(() => new Masker(Policy.preset("logs"))).toThrow(MaskingError);
    const a = mask("PAN ABCPE1234F", { policy: Policy.preset("logs"), hashKey: "k1" }).text;
    const b = mask("PAN ABCPE1234F", { policy: Policy.preset("logs"), hashKey: utf8("k1") }).text;
    const c = mask("PAN ABCPE1234F", { policy: Policy.preset("logs"), hashKey: "k2" }).text;
    expect(a).toBe(b);
    expect(a).not.toBe(c);
  });

  it("maskJson", () => {
    const data = { id: "ABCPE1234F", user: { pan: "ABCPE1234F", phones: ["9876543210", 42, null] }, ok: true };
    const r = maskJson(data);
    expect(r.value.user.pan).toBe("[PAN_1]");
    expect(r.value.user.phones.slice(1)).toEqual([42, null]);
    expect(r.counts()).toEqual({ PAN: 2, PHONE: 1 });
    expect(r.audit().total).toBe(3);
    const r2 = new Masker().maskJson(data, undefined, { skipKeys: ["id"] });
    expect(r2.value.id).toBe("ABCPE1234F");
    let deep: unknown[] = [];
    const root = deep;
    for (let i = 0; i < 70; i++) {
      const n: unknown[] = [];
      deep.push(n);
      deep = n;
    }
    expect(() => maskJson(root)).toThrow(MaskingError);
  });

  it("canonical", () => {
    expect(canonical("AADHAAR", "२३४५-६७८९-०१२४")).toBe("234567890124");
    expect(canonical("PHONE", "+91 98765 43210")).toBe("9876543210");
    expect(canonical("NOPE", "  a  b ")).toBe("a b");
  });

  it("analyzer options and limits", () => {
    expect(detect("PAN ABCPE1234F eidaan@ybl", { entities: ["PAN"] }).map((e) => e.type)).toEqual(["PAN"]);
    expect(detect("call 9876543210", { minScore: 0.95 })).toEqual([]);
    expect(() => new Analyzer({ entities: ["NOPE"] })).toThrow(/unknown entity/);
    expect(() => new Analyzer({ maxChars: 3 }).analyze("abcd")).toThrow(RangeError);
    expect(() => new Analyzer().analyze(5 as unknown as string)).toThrow(TypeError);
    expect(new Analyzer().analyze("")).toEqual([]);
    const a = new Analyzer({
      custom: [{ type: "EMP_ID", pattern: "EMP-[0-9]{6}", context: ["employee"], requiresContext: true }],
    });
    expect(a.analyze("employee EMP-123456").map((e) => e.type)).toEqual(["EMP_ID"]);
    expect(a.analyze("code EMP-123456")).toEqual([]);
    expect(a.entityTypes).toContain("EMP_ID");
    const g = new Analyzer({ custom: [{ type: "REF_NO", pattern: "ref:([0-9]+)", group: 1, flags: "i" }] });
    expect(g.analyze("REF:12345").map((e) => e.text)).toEqual(["12345"]);
    expect(() => new Analyzer({ custom: [{ type: "bad", pattern: "x" }] })).toThrow();
    expect(() => new Analyzer({ custom: [{ type: "OK_T", pattern: "x", score: 2 }] })).toThrow();
  });

  it("normalize keeps a map when dropping invisibles", () => {
    expect(normalize("ab")).toEqual(["ab", null]);
    expect(normalize("२")).toEqual(["2", null]);
    expect(normalize("a​b")).toEqual(["ab", [0, 2, 3]]);
  });

  it("stream unmasker", () => {
    const r = mask("PAN ABCPE1234F and eidaan@ybl");
    const s = new StreamUnmasker(r.vault);
    const reply = "Okay [PAN_1] / UPI_ID_1 and trailing words";
    let out = "";
    for (let i = 0; i < reply.length; i += 3) out += s.feed(reply.slice(i, i + 3));
    out += s.flush();
    expect(out).toBe(unmask(reply, r.vault));
    expect(new StreamUnmasker(new Vault()).feed("plain")).toBe("");
    expect(unmask("[PAN_1]", new Vault())).toBe("[PAN_1]");
  });

  it("partial styles", () => {
    const p = Policy.preset("display");
    expect(mask("Name: Eidaan Ansari", { policy: p }).text).toBe("Name: E*** A***");
    expect(mask("IFSC SBIN0001234", { policy: p }).text).toBe("IFSC [IFSC]");
  });
});

describe("policy", () => {
  it("round trips", () => {
    const p = Policy.fromObject({
      name: "team",
      min_score: 0.6,
      default_action: "redact",
      entities: { PAN: "allow", PHONE: { action: "partial", min_score: 0.8 }, PERSON: { enabled: false } },
      allow_values: ["27AAPFU0939F1ZV"],
      custom: [{ type: "EMP_ID", pattern: "EMP-[0-9]{6}" }],
    });
    expect(p.actionFor("PAN")).toBe("allow");
    expect(p.actionFor("AADHAAR")).toBe("redact");
    expect(p.enabledTypes()).not.toContain("PERSON");
    expect(p.enabledTypes()).toContain("EMP_ID");
    expect(Policy.fromJSON(JSON.stringify(p.toObject())).toObject()).toEqual(p.toObject());
    expect(new Policy().toObject()).toEqual({ version: 1, name: "default", min_score: 0.5, default_action: "token" });
  });

  it.each([
    [[]],
    [{ nope: 1 }],
    [{ version: 2 }],
    [{ min_score: 2 }],
    [{ min_score: true }],
    [{ default_action: "shred" }],
    [{ entities: { NOT_A_TYPE: "token" } }],
    [{ entities: { PAN: 5 } }],
    [{ entities: { PAN: { colour: "red" } } }],
    [{ entities: [] }],
    [{ allow_values: "x" }],
    [{ custom: "x" }],
    [{ custom: [{ type: "bad type", pattern: "x" }] }],
    [{ custom: [{ type: "OK_TYPE" }] }],
    [{ custom: [{ pattern: "x" }] }],
    [{ custom: [{ type: "OK_TYPE", pattern: "(" }] }],
    [{ custom: [{ type: "OK_TYPE", pattern: "x", extra: 1 }] }],
    [{ custom: ["x"] }],
    [{ preset: "nope" }],
  ])("rejects %j", (bad) => {
    expect(() => Policy.fromObject(bad)).toThrow(PolicyError);
  });

  it("rejects bad json", () => {
    expect(() => Policy.fromJSON("{")).toThrow(PolicyError);
  });
});

describe("vault", () => {
  it("round trips and is compatible with the Python format", () => {
    const v = new Vault();
    const t = v.tokenFor("PAN", "ABCPE1234F", "ABCPE1234F");
    const v2 = Vault.fromJSON(JSON.stringify(v));
    expect(v2.get(t)).toBe("ABCPE1234F");
    expect(v2.tokenFor("PAN", "ABCPE1234F", "x")).toBe(t);
    expect(v2.tokenFor("PAN", "ZZZPZ9999Z", "x")).toBe("[PAN_2]");
    expect(v2.has(t) && v2.typeOf(t) === "PAN").toBe(true);
    expect([...v2.types()]).toEqual(["PAN"]);
    expect(v2.tokens()).toEqual(["[PAN_1]", "[PAN_2]"]);
    const py =
      '{"version":1,"entries":[{"token":"[AADHAAR_1]","type":"AADHAAR","key":"234567890124","value":"2345 6789 0124"}],"counters":{"AADHAAR":1}}';
    expect(unmask("x [AADHAAR_1]", Vault.fromJSON(py))).toBe("x 2345 6789 0124");
    v2.clear();
    expect(v2.size).toBe(0);
  });
  it.each([
    "{",
    "[]",
    '{"version": 9}',
    '{"version": 1}',
    '{"version":1,"entries":[{"token":"x","type":"T","key":"k","value":"v"}]}',
    '{"version":1,"entries":[5]}',
  ])("rejects %s", (bad) => {
    expect(() => Vault.fromJSON(bad)).toThrow(VaultError);
  });
});

describe("json helpers", () => {
  it("unmask with jsonEscape keeps tool arguments valid JSON", () => {
    const v = new Vault();
    const tok = v.tokenFor("PERSON", 'mansi "m" sharma', 'Mansi "M" Sharma\\');
    const args = `{"name": "${tok}"}`;
    expect(JSON.parse(unmask(args, v, { jsonEscape: true }))).toEqual({ name: 'Mansi "M" Sharma\\' });
    const s = new StreamUnmasker(v, { jsonEscape: true });
    const out = s.feed(args.slice(0, 12)) + s.feed(args.slice(12)) + s.flush();
    expect(JSON.parse(out).name).toBe('Mansi "M" Sharma\\');
  });

  it("maskJson honours skipKeys", () => {
    expect(maskJson({ pan: "ABCPE1234F", id: "ABCPE1234F" }, { skipKeys: ["id"] }).value).toEqual({
      pan: "[PAN_1]",
      id: "ABCPE1234F",
    });
  });
});
