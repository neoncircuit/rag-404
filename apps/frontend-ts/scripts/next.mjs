// Starts Next.js with telemetry off and the registry unreachable. Works the same on Windows, where `VAR=1 next build` does not.
import { spawn } from "node:child_process";
import { createRequire } from "node:module";

const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
const child = spawn(process.execPath, [next, ...process.argv.slice(2)], {
  env: {
    ...process.env,
    NEXT_TELEMETRY_DISABLED: "1",
    // Stop Next from reaching the real registry, even though pnpm set its own value.
    npm_config_registry: "http://127.0.0.1:9/",
  },
  stdio: "inherit",
});

const signals = ["SIGINT", "SIGTERM", "SIGHUP"];
let stopping = false;
for (const signal of signals) {
  process.on(signal, () => {
    if (stopping) return;
    stopping = true;
    child.kill(signal);
  });
}

child.on("error", (error) => {
  console.error(error);
  process.exit(1);
});
child.on("close", (code, signal) => {
  process.exit(signal ? 1 : (code ?? 1));
});
