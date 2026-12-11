// Sortie « standalone » : exigée par docker/frontend.Dockerfile.
// L'API est appelée en relatif (/api). En production, Traefik route /api vers l'API ;
// en local et en CI (sans Traefik), cette réécriture envoie /api vers l'API.
const API_URL = process.env.API_URL || "http://api:8000";

/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
};

export default nextConfig;
