
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],

  define: {
    "process.env.NODE_ENV": JSON.stringify("production"),
  },

  build: {
    outDir: "dist",
    emptyOutDir: true,

    lib: {
      entry: "src/widget.jsx",
      name: "VedozyChat",
      formats: ["iife"],
      fileName: () => "vedozy-widget.js",
    },
  },
});
