// Checks/repairs frontend packages and builds the page only when its inputs changed.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const FRONTEND_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const HASH_FILE = join(FRONTEND_ROOT, "out", ".build-hash");
const BUILD_INPUTS = [
  "app",
  "components",
  "lib",
  "public",
  "next.config.ts",
  "postcss.config.mjs",
  "tsconfig.json",
  "package.json",
  "pnpm-lock.yaml",
  "scripts/next.mjs",
];

function run(command, args, options = {}) {
  const result = spawnSync(command, args, { cwd: FRONTEND_ROOT, stdio: "inherit", ...options });
  if (result.error) throw result.error;
  return result.status ?? 1;
}

function pnpmCommand() {
  return process.platform === "win32" ? "pnpm.cmd" : "pnpm";
}

function lockMatches() {
  const installed = join(FRONTEND_ROOT, "node_modules", ".pnpm", "lock.yaml");
  if (!existsSync(installed)) return false;
  return readFileSync(installed).equals(readFileSync(join(FRONTEND_ROOT, "pnpm-lock.yaml")));
}

function nextWorks() {
  const nextBin = join(FRONTEND_ROOT, "node_modules", "next", "dist", "bin", "next");
  if (!existsSync(nextBin)) return false;
  const result = spawnSync(process.execPath, [nextBin, "--version"], {
    cwd: FRONTEND_ROOT,
    stdio: "ignore",
    env: {
      ...process.env,
      NEXT_TELEMETRY_DISABLED: "1",
      npm_config_registry: "http://127.0.0.1:9/",
    },
  });
  return result.status === 0;
}

function ensurePackages() {
  const nodeModules = join(FRONTEND_ROOT, "node_modules");
  if (!existsSync(nodeModules) || !lockMatches()) {
    console.log("Installing frontend packages...");
    if (run(pnpmCommand(), ["install", "--frozen-lockfile"]) !== 0) return false;
  }
  if (!nextWorks()) {
    console.log("Next.js does not start; reinstalling frontend packages once...");
    if (run(pnpmCommand(), ["install", "--frozen-lockfile", "--force"]) !== 0) return false;
    if (!nextWorks()) {
      console.error("Next.js still does not start after reinstalling frontend packages.");
      return false;
    }
  }
  return true;
}

function filesUnder(path) {
  if (!existsSync(path)) return [];
  if (statSync(path).isFile()) return [path];
  return readdirSync(path, { withFileTypes: true })
    .sort((left, right) => left.name.localeCompare(right.name))
    .flatMap((entry) => (entry.isDirectory() ? filesUnder(join(path, entry.name)) : [join(path, entry.name)]));
}

function buildHash() {
  const hash = createHash("sha256");
  for (const input of BUILD_INPUTS) {
    for (const file of filesUnder(join(FRONTEND_ROOT, input))) {
      hash.update(relative(FRONTEND_ROOT, file).split("\\").join("/"));
      hash.update("\0");
      hash.update(readFileSync(file));
      hash.update("\0");
    }
  }
  return hash.digest("hex");
}

function buildIfNeeded() {
  const index = join(FRONTEND_ROOT, "out", "index.html");
  const expected = buildHash();
  const saved = existsSync(HASH_FILE) ? readFileSync(HASH_FILE, "utf-8").trim() : "";
  if (existsSync(index) && saved === expected) {
    console.log("Frontend build is up to date.");
    return 0;
  }
  rmSync(HASH_FILE, { force: true });
  console.log(existsSync(index) ? "Frontend changed; rebuilding..." : "No frontend build found; building...");
  const status = run(process.execPath, [join(FRONTEND_ROOT, "scripts", "next.mjs"), "build"]);
  if (status !== 0) return status;
  if (!existsSync(index)) {
    console.error("Frontend build finished without out/index.html.");
    return 1;
  }
  writeFileSync(HASH_FILE, `${expected}\n`);
  console.log("Frontend build ready.");
  return 0;
}

const command = process.argv[2];
if (command === "ensure") {
  process.exit(ensurePackages() ? 0 : 1);
} else if (command === "build-if-needed") {
  process.exit(buildIfNeeded());
} else if (command === "hash") {
  console.log(buildHash());
} else {
  console.error("Usage: node scripts/frontend.mjs <ensure|build-if-needed|hash>");
  process.exit(2);
}
