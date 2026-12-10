import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'
import { navigationFallbackDenylist } from './pwa-navigation-policy.mjs'

const apiProxy = {
  '/api': {
    target: 'http://127.0.0.1:8000',
    changeOrigin: false,
  },
}

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: [],
      manifest: {
        name: 'Open Cycling Workshop Platform',
        short_name: 'OCWP',
        description: 'Local-first operations platform for bicycle workshops',
        display: 'standalone',
        background_color: '#f7f8f8',
        theme_color: '#145c55',
        start_url: '/',
        icons: [
          { src: '/pwa-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/pwa-512.png', sizes: '512x512', type: 'image/png' },
        ],
      },
      workbox: {
        navigateFallback: '/index.html',
        navigateFallbackDenylist: navigationFallbackDenylist,
        cleanupOutdatedCaches: true,
      },
    }),
  ],
  server: {
    port: 5173,
    strictPort: true,
    proxy: apiProxy,
  },
  // Browser E2E under CI runs against `vite preview` of the production
  // build; the preview server has its own proxy configuration, without
  // which same-origin /api calls never reach the backend.
  preview: {
    port: 5173,
    strictPort: true,
    proxy: apiProxy,
  },
})
