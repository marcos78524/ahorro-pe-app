/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone", // imagen mínima para Cloud Run
  images: { unoptimized: true }, // las imágenes vienen del CDN de cada tienda
};

export default nextConfig;
