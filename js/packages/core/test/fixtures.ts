import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const SPEC_DIR = resolve(dirname(fileURLToPath(import.meta.url)), "../../../../spec");

export function jsonl<T = Record<string, unknown>>(name: string): T[] {
  return readFileSync(resolve(SPEC_DIR, "fixtures", name), "utf8")
    .split("\n")
    .filter((l) => l.trim())
    .map((l) => JSON.parse(l) as T);
}

export function json<T>(name: string): T {
  return JSON.parse(readFileSync(resolve(SPEC_DIR, "fixtures", name), "utf8")) as T;
}
