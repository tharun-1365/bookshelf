import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      // The browser only ever talks to http://localhost:5173. Requests that
      // start with /api are forwarded to the FastAPI backend, so the page and
      // the API share one origin: the session cookie works and no CORS setup
      // is needed in development.
      // 127.0.0.1 (not "localhost") because uvicorn listens on IPv4 only,
      // while Node may resolve "localhost" to IPv6 first.
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
