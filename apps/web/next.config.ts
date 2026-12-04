import type { NextConfig } from "next";

const publicDemo = process.env.NEXT_PUBLIC_VEYORA_STATIC_DEMO === "1";
const config: NextConfig = {
  poweredByHeader: false,
  agentRules: false,
  experimental: { agentUpgrade: false },
  ...(publicDemo ? {
    output: "export",
    trailingSlash: true,
    basePath: process.env.NEXT_PUBLIC_VEYORA_BASE_PATH || "",
  } : {
    async headers() {
      return [{ source: "/:path*", headers: [
        { key: "Referrer-Policy", value: "no-referrer" },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        { key: "Content-Security-Policy", value: "frame-ancestors 'none'; object-src 'none'; base-uri 'self'" },
      ] }];
    },
    async rewrites() {
      const api = process.env.VEYORA_API_URL || "http://127.0.0.1:8000";
      return [{ source: "/api/v1/:path*", destination: `${api}/api/v1/:path*` }];
    },
  }),
};
export default config;
