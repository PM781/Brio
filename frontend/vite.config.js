import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";

// PWA plugin lets the app be "installed" on shared site tablets and cache
// static assets, so the shell loads even on a flaky connection — the actual
// data still comes from the local site server over LAN.
export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      manifest: {
        name: "Brio - Production Management",
        short_name: "Brio",
        start_url: "/",
        display: "standalone",
        theme_color: "#1f2937",
      },
    }),
  ],
  server: {
    host: true, // expose on LAN so site devices can reach it during dev
  },
});
