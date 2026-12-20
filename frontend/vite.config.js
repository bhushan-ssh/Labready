import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  test: { environment: 'jsdom', globals: true },
  server: {
    port: 5173,
    strictPort: true,
    // The browser sees one address, so Django's login cookies just work.
    // changeOrigin stays off because Django's CSRF check compares Host and Origin.
    proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false } },
  },
})
