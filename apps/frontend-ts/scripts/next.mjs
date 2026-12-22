// Starts Next.js with telemetry off. Works the same on Windows, where `VAR=1 next build` does not.
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";

const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
const { status, error } = spawnSync(process.execPath, [next, ...process.argv.slice(2)], {
  env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1" },
  stdio: "inherit",
});
if (error) throw error;
process.exit(status ?? 1);
