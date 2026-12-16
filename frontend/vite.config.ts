import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// The API runs on 8787 (see README). Requests to /api are proxied so the browser sees one origin.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: 5173, proxy: { "/api": "http://localhost:8787" } },
  test: { environment: "jsdom", setupFiles: "./src/test/setup.ts", css: false, restoreMocks: true },
});
