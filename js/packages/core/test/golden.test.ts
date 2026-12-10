import { describe, expect, it } from "vitest";
import { Masker, Policy, StreamUnmasker, detect, unmask } from "../src/index.js";
import { json, jsonl } from "./fixtures.js";

interface DetCase {
  id: string;
  text: string;
  expected: Array<{ type: string; text: string }>;
}
interface MaskCase {
  id: string;
  text: string;
  policy: unknown;
  hash_key?: string;
  expected_text: string;
  expected_counts: Record<string, number>;
}
interface UnmaskFile {
  source_text: string;
  unmask: Array<{ id: string; text: string; lenient: boolean; expected: string }>;
  stream: Array<{ id: string; chunks: string[]; expected: string }>;
}

const DET = jsonl<DetCase>("detection.jsonl");
const MASK = jsonl<MaskCase>("masking.jsonl");
const UN = json<UnmaskFile>("unmask.json");

describe("golden detection (shared with Python)", () => {
  it.each(DET.map((c) => [c.id, c] as const))("%s", (_id, c) => {
    const found = detect(c.text);
    expect(found.map((e) => ({ type: e.type, text: e.text }))).toEqual(c.expected);
    for (const e of found) {
      expect(c.text.slice(e.start, e.end)).toBe(e.text);
      expect(e.score).toBeGreaterThan(0);
      expect(e.score).toBeLessThanOrEqual(1);
    }
  });
});

describe("golden masking (shared with Python)", () => {
  it.each(MASK.map((c) => [c.id, c] as const))("%s", (_id, c) => {
    const opts = c.hash_key ? { hashKey: c.hash_key } : {};
    const r = new Masker(Policy.fromObject(c.policy), opts).mask(c.text);
    expect(r.text).toBe(c.expected_text);
    expect(r.counts()).toEqual(c.expected_counts);
  });
});

const vault = () => new Masker().mask(UN.source_text).vault;

describe("golden unmask", () => {
  it.each(UN.unmask.map((c) => [c.id, c] as const))("%s", (_id, c) => {
    expect(unmask(c.text, vault(), { lenient: c.lenient })).toBe(c.expected);
  });
  it.each(UN.stream.map((c) => [c.id, c] as const))("stream %s", (_id, c) => {
    const s = new StreamUnmasker(vault());
    expect(c.chunks.map((ch) => s.feed(ch)).join("") + s.flush()).toBe(c.expected);
  });
});
