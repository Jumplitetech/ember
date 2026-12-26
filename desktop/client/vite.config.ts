import { defineConfig } from "vite";

// The window opens the page as a local file, where browsers refuse module scripts.
export default defineConfig({
  base: "./",
  build: {
    modulePreload: false,
    rollupOptions: { output: { format: "iife" } },
  },
  plugins: [
    {
      name: "plain-script",
      enforce: "post",
      transformIndexHtml: html => html.replace(/type="module" crossorigin/g, "defer").replace(/ crossorigin/g, ""),
    },
  ],
});
