/// <reference types="vitest/config" />
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

// The API paths the dev server forwards to FastAPI on :8000, so `npm run dev` talks to the real API.
const API_PATHS = ['/sessions', '/progress', '/exercises', '/inputs', '/extractions', '/programs', '/workouts', '/templates', '/config']

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    // Lists the built files for the service worker (src/sw.js) and registers it.
    VitePWA({
      strategies: 'injectManifest',
      srcDir: 'src',
      filename: 'sw.js',
      injectRegister: 'script-defer',
      // The home screen icon and name already come from index.html.
      manifest: false,
      injectManifest: { globPatterns: ['**/*.{js,css,html,svg,png,woff2}'] },
    }),
  ],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    proxy: Object.fromEntries(API_PATHS.map((p) => [p, 'http://localhost:8000'])),
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test-setup.ts'],
  },
})
