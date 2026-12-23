// Runs the reloading API and the live Next.js page together and stops both together.
import { spawn } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const FRONTEND_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const [pythonPath, backendRoot, webPort] = process.argv.slice(2);
if (!pythonPath || !backendRoot || !webPort) {
  console.error("Usage: node scripts/dev.mjs <python> <backend-root> <web-port>");
  process.exit(2);
}
const isWindows = process.platform === "win32";
const livePort = String(Number(webPort) + 1);

function start(name, command, args, cwd) {
  const child = spawn(command, args, {
    cwd,
    env: { ...process.env, WEB_PORT: webPort },
    stdio: "inherit",
    detached: !isWindows,
  });
  child.serverName = name;
  return child;
}

const children = [
  start("api", pythonPath, ["-m", "api", "--dev"], backendRoot),
  start(
    "page",
    process.execPath,
    [join(FRONTEND_ROOT, "scripts", "next.mjs"), "dev", "--hostname", "127.0.0.1", "--port", livePort],
    FRONTEND_ROOT,
  ),
];

let stopping = false;
let exitCode = 0;
let finished = false;

function killGroup(child, signal) {
  if (isWindows) {
    if (child.exitCode === null && child.signalCode === null) child.kill(signal);
    return;
  }
  try {
    process.kill(-child.pid, signal);
  } catch (error) {
    if (error.code !== "ESRCH") throw error;
  }
}

function allDone() {
  return children.every((child) => child.exitCode !== null || child.signalCode !== null || child.spawnFailed);
}

function finish() {
  if (finished) return;
  finished = true;
  for (const child of children) killGroup(child, "SIGKILL");
  process.exit(exitCode);
}

function stop(code, signal) {
  if (!stopping) {
    stopping = true;
    exitCode = code;
    for (const child of children) killGroup(child, signal);
    setTimeout(() => {
      for (const child of children) killGroup(child, "SIGKILL");
      finish();
    }, 5000).unref();
  }
  if (allDone()) finish();
}

for (const child of children) {
  child.on("error", (error) => {
    console.error(`${child.serverName} could not start: ${error.message}`);
    child.spawnFailed = true;
    stop(1, "SIGTERM");
  });
  child.on("exit", (code, signal) => {
    if (!stopping) {
      console.error(`${child.serverName} server stopped (${signal ?? code}); stopping the other one.`);
      stop(code === 0 ? 0 : 1, "SIGTERM");
    } else {
      stop(exitCode, "SIGTERM");
    }
  });
}

for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) {
  process.on(signal, () => stop(0, signal));
}
