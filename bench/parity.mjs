// Check that the TypeScript package finds exactly what the Python package found.
//   python bench/evaluate.py --dump /tmp/dump.jsonl --no-baseline
//   node bench/parity.mjs /tmp/dump.jsonl
// Python offsets count code points and JavaScript offsets count UTF-16 units, so both sides
// are compared as code-point offsets.
import { readFileSync } from "node:fs";
import { Analyzer } from "../js/packages/core/dist/index.js";

const file = process.argv[2];
if (!file) {
  console.error("usage: node bench/parity.mjs <dump.jsonl>");
  process.exit(2);
}
const analyzer = new Analyzer();
const toCodePoint = (s, i) => [...s.slice(0, i)].length;
let docs = 0;
let mismatches = 0;
for (const line of readFileSync(file, "utf8").split("\n")) {
  if (!line.trim()) continue;
  const d = JSON.parse(line);
  docs++;
  const got = analyzer
    .analyze(d.text)
    .map((e) => `${e.type}:${toCodePoint(d.text, e.start)}:${toCodePoint(d.text, e.end)}`);
  const want = d.found.map((e) => `${e.type}:${e.start}:${e.end}`);
  if (JSON.stringify(got) !== JSON.stringify(want)) {
    mismatches++;
    if (mismatches <= 5) console.error(`${d.id}\n  python: ${want.join(" ")}\n  ts:     ${got.join(" ")}`);
  }
}
console.log(`${docs} docs, ${mismatches} mismatches`);
process.exit(mismatches ? 1 : 0);
