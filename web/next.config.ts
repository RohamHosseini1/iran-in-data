import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Every page, CSV, and JSON body is written into `out/` and hosted as
  // plain files (Cloudflare Pages or Workers static assets). See
  // DEPLOY-CLOUDFLARE.md.
  //
  // A static export cannot emit redirects or headers. Those live in
  // `public/_redirects` and `public/_headers`, which are copied into `out/`.
  output: "export",
};

export default nextConfig;
