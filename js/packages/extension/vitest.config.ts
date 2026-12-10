import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

export default defineConfig({
  // Test against the core sources so the extension does not need a built core package.
  resolve: { alias: { indimask: fileURLToPath(new URL("../core/src/index.ts", import.meta.url)) } },
  test: {
    environment: "happy-dom",
    include: ["test/**/*.test.ts"],
    coverage: {
      provider: "v8",
      include: ["src/core.ts", "src/settings.ts", "src/toast.ts"],
      thresholds: { lines: 90, functions: 90, branches: 80, statements: 90 },
    },
  },
});
