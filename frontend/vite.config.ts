import tailwindcss from "@tailwindcss/vite";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  // While you work on the pages, the API still comes from Docker.
  server: { proxy: { "/api": "http://localhost:8000" } },
});
