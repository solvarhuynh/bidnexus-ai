import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'
import { defineConfig } from 'vite'

const backend = process.env.BIDNEXUS_BACKEND_URL || 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react(), tailwind()],
  build: {
    // Keep even small font subsets on-origin to satisfy CSP font-src 'self'.
    assetsInlineLimit: (filePath) => /\.(?:woff2?|ttf|otf)$/i.test(filePath) ? false : undefined,
  },
  server: {
    host: '127.0.0.1',
    proxy: {
      '/health': backend,
      '/ready': backend,
      '/api/v1/': { target: backend, changeOrigin: false },
    },
  },
})
