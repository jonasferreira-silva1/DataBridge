import type { NextConfig } from "next";

// Habilita saída standalone para gerar imagem Docker leve na Sprint 5.
const nextConfig: NextConfig = {
  output: "standalone",
};

export default nextConfig;
