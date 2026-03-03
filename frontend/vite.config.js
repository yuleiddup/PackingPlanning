import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  root: process.cwd(),
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  server: {
    host: '0.0.0.0',
    port: 3000,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path,
        configure: (proxy, options) => {
          proxy.on('proxyReq', (proxyReq, req, res) => {
            // Log DELETE requests for debugging
            if (req.method === 'DELETE' && req.url.includes('/material-assignments/batch')) {
              console.log('[Vite Proxy] DELETE request to:', req.url)
              console.log('[Vite Proxy] Headers:', req.headers)
              console.log('[Vite Proxy] Method:', req.method)
            }
          })
          proxy.on('error', (err, req, res) => {
            console.log('[Vite Proxy] Error:', err.message)
          })
        }
      }
    }
  },
  appType: 'spa',
  build: {
    outDir: 'dist',
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks: {
          'element-plus': ['element-plus'],
          'vue-vendor': ['vue', 'vue-router', 'pinia']
        }
      }
    }
  }
})