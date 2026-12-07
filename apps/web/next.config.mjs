/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone", // imagen Docker mínima
  images: { unoptimized: true }, // las imágenes vienen del CDN de cada tienda
};

export default nextConfig;
