import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev only: `npm run dev` on 127.0.0.1:5173 proxies /api to the agent on 127.0.0.1:8788.
// Demo/showtime: `npm run build` -> web/dist, served by the agent itself on 127.0.0.1:8788.
export default defineConfig({
  plugins: [react()],
  server: { host: "127.0.0.1", port: 5173, proxy: { "/api": "http://127.0.0.1:8788" } },
  build: { outDir: "dist", emptyOutDir: true },
  test: { environment: "jsdom" },
});
