import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// En desarrollo, /api, /health y /media se envían al backend FastAPI (puerto 8000).
const backend = process.env.POS_BACKEND || 'http://localhost:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: { chunkSizeWarningLimit: 1500 },
  server: {
    host: true,
    port: 5173,
    proxy: { '/api': backend, '/health': backend, '/media': backend },
  },
})
