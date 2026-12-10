// Emits the CommonJS build (dist/index.cjs) and its type entry (dist/index.d.cts).
import { copyFileSync } from "node:fs";
import { build } from "esbuild";

await build({
  entryPoints: ["src/index.ts"],
  bundle: true,
  format: "cjs",
  platform: "neutral",
  target: "es2020",
  outfile: "dist/index.cjs",
  logLevel: "warning",
});
copyFileSync("dist/index.d.ts", "dist/index.d.cts");
