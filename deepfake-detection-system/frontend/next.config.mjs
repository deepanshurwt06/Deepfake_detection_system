/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    const backendUrl =
      process.env.NEXT_PUBLIC_FASTAPI_URL || process.env.FASTAPI_BACKEND_URL;
    if (!backendUrl || backendUrl.startsWith("/")) {
      return [];
    }
    return [
      {
        source: "/api/fastapi/:path*",
        destination: `${backendUrl.replace(/\/+$/, "")}/:path*`,
      },
    ];
  },
};

export default nextConfig;
