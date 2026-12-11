import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// In development, /api is proxied to the FastAPI server so no CORS setup is needed.
// Override the target with VITE_PROXY_TARGET (e.g. in frontend/.env.local).
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: { "/api": { target: env.VITE_PROXY_TARGET || "http://localhost:8000", changeOrigin: true } },
    },
  };
});
