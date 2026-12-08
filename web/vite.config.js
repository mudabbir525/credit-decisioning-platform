import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the React app calls the Python functions through scripts/dev_server.py on port 8000.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  test: { environment: "node" },
});
