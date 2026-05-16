/** @type {import('next').NextConfig} */
const allowedDevOrigins =
  process.env.ALLOWED_DEV_ORIGINS
    ?.split(",")
    .map((v) => v.trim())
    .filter(Boolean) ?? [];

const nextConfig = {
  output: process.env.NEXT_OUTPUT_MODE === "standalone" ? "standalone" : undefined,
  eslint: {
    ignoreDuringBuilds: true,
  },
  typescript: {
    ignoreBuildErrors: false,
  },
  poweredByHeader: false,
  reactStrictMode: true,
  compress: true,
  ...(allowedDevOrigins.length > 0 ? { allowedDevOrigins } : {}),
};

export default nextConfig;
