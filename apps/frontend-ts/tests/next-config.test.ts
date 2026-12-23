import { PHASE_DEVELOPMENT_SERVER, PHASE_PRODUCTION_BUILD } from "next/constants";
import { afterEach, describe, expect, it } from "vitest";
import nextConfig from "../next.config";

const originalPort = process.env.WEB_PORT;

afterEach(() => {
  if (originalPort === undefined) delete process.env.WEB_PORT;
  else process.env.WEB_PORT = originalPort;
});

describe("next config", () => {
  it("development forwards the API without compression and with the long timeout", async () => {
    process.env.WEB_PORT = "8404";
    const config = nextConfig(PHASE_DEVELOPMENT_SERVER);
    expect(config.output).toBeUndefined();
    expect(config.compress).toBe(false);
    expect(config.experimental?.proxyTimeout).toBe(600_000);
    expect(config.experimental?.proxyClientMaxBodySize).toBe("60mb");
    expect(config.agentRules).toBe(false);
    expect(config.experimental?.agentUpgrade).toBe(false);
    const rewrites = typeof config.rewrites === "function" ? await config.rewrites() : await config.rewrites;
    expect(rewrites).toEqual([{ source: "/api/:path*", destination: "http://127.0.0.1:8404/api/:path*" }]);
  });

  it("uses WEB_PORT for the forwarded API address", async () => {
    process.env.WEB_PORT = "9100";
    const config = nextConfig(PHASE_DEVELOPMENT_SERVER);
    const rewrites = typeof config.rewrites === "function" ? await config.rewrites() : await config.rewrites;
    expect(rewrites).toEqual([{ source: "/api/:path*", destination: "http://127.0.0.1:9100/api/:path*" }]);
  });

  it("build exports statically without forwarding", () => {
    const config = nextConfig(PHASE_PRODUCTION_BUILD);
    expect(config.output).toBe("export");
    expect(config.rewrites).toBeUndefined();
    expect(config.compress).toBeUndefined();
    expect(config.agentRules).toBe(false);
    expect(config.experimental?.agentUpgrade).toBe(false);
  });
});
