import type { NextConfig } from "next";
const config: NextConfig = process.env.NEXT_PUBLIC_BUNDLED === "1" ? {
  output: "standalone",
  async rewrites() {
    return ["/api/:path*", "/health/:path*"].map(source => ({
      source, destination: "http://127.0.0.1:8000" + source,
    }));
  },
} : {};
export default config;
