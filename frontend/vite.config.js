import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { VitePWA } from "vite-plugin-pwa";

// Geliştirmede /api istekleri FastAPI'ye (8000) yönlendirilir; böylece frontend ve API
// aynı adresten çalışır. Farklı bir API adresi için VITE_API_URL tanımlanabilir.
const API_HEDEFI = process.env.KIRA_API_HEDEFI || "http://127.0.0.1:8000";
const proxy = {
  "/api": { target: API_HEDEFI, changeOrigin: true, rewrite: (yol) => yol.replace(/^\/api/, "") },
};

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["favicon.png", "apple-touch-icon.png"],
      manifest: {
        name: "Adil Kira — Kira Takip Sistemi",
        short_name: "Adil Kira",
        description: "Kiralık ilanlar için yapay zeka destekli adil kira tahmini ve fiyat uyarısı.",
        lang: "tr",
        start_url: "/",
        display: "standalone",
        background_color: "#f7f8fa",
        theme_color: "#1b64be",
        icons: [
          { src: "simge-192.png", sizes: "192x192", type: "image/png" },
          { src: "simge-512.png", sizes: "512x512", type: "image/png" },
          { src: "simge-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      workbox: {
        navigateFallbackDenylist: [/^\/api/],
        runtimeCaching: [
          {
            // Çevrimdışıyken son görülen ilanlar gösterilebilsin
            urlPattern: ({ url }) => url.pathname.startsWith("/api/"),
            handler: "NetworkFirst",
            method: "GET",
            options: { cacheName: "api", networkTimeoutSeconds: 5, expiration: { maxEntries: 200, maxAgeSeconds: 86400 } },
          },
        ],
      },
    }),
  ],
  server: { port: 5173, proxy },
  preview: { port: 4173, proxy },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test-kurulum.js"],
    css: false,
  },
});
