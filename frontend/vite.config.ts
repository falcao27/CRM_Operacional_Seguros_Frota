import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Front em :8082 (ex.: http://192.168.0.87:8082) e API FastAPI em :8000
const API = process.env.VITE_API_PROXY ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: { host: "0.0.0.0", port: 8082, proxy: { "/api": API } },
  preview: { host: "0.0.0.0", port: 8082, proxy: { "/api": API } },
});
