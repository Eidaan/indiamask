// Generates src/spec.generated.ts from the shared spec/entities.json (single source of truth).
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const src = resolve(here, "../../../../spec/entities.json");
const out = resolve(here, "../src/spec.generated.ts");
const json = JSON.parse(readFileSync(src, "utf8"));
const body = `// AUTO-GENERATED from spec/entities.json by scripts/gen-spec.mjs. Do not edit.\n/* eslint-disable */\nimport type { RawSpec } from "./types.js";\n\nexport const RAW_SPEC: RawSpec = ${JSON.stringify(json, null, 2)};\n`;
let prev = "";
try {
  prev = readFileSync(out, "utf8");
} catch {}
if (prev !== body) writeFileSync(out, body);
