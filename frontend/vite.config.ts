import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// The API lives on :8765. In development Vite proxies /api to it, so the client
// always talks to its own origin, exactly as it does when FastAPI serves the built game.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: { '/api': { target: 'http://127.0.0.1:8765', changeOrigin: false } },
  },
  build: { chunkSizeWarningLimit: 6000 },
})
