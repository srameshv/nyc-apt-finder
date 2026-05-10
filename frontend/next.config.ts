import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "**.streeteasy.com" },
      { protocol: "https", hostname: "**.zillowstatic.com" },
      { protocol: "https", hostname: "**.zumper.com" },
      { protocol: "https", hostname: "**.craigslist.org" },
      { protocol: "https", hostname: "**.apartments.com" },
      { protocol: "https", hostname: "**.renthop.com" },
    ],
  },
};

export default nextConfig;
