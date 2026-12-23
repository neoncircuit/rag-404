import type { NextConfig } from "next";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants";

/** Development proxies `/api` to the local API; builds export static files. */
export default function nextConfig(phase: string): NextConfig {
  const apiPort = process.env.WEB_PORT || "8404";
  if (phase === PHASE_DEVELOPMENT_SERVER) {
    return {
      compress: false,
      images: { unoptimized: true },
      agentRules: false,
      experimental: { agentUpgrade: false, proxyTimeout: 600_000, proxyClientMaxBodySize: "60mb" },
      rewrites: () => [{ source: "/api/:path*", destination: `http://127.0.0.1:${apiPort}/api/:path*` }],
    };
  }
  return {
    output: "export",
    images: { unoptimized: true },
    agentRules: false,
    experimental: { agentUpgrade: false },
  };
}
