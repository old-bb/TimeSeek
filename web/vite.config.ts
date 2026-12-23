import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

/**
 * TimeSeek 前端构建配置。
 * - base 固定为 '/'：生产构建由 FastAPI 在站点根路径托管，history 路由由后端回退到 index.html。
 * - 开发/预览时把 /api 代理到本机 FastAPI（默认 127.0.0.1:8000）。
 */
export default defineConfig({
  base: '/',
  plugins: [vue()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  preview: {
    host: '127.0.0.1',
    port: 4173,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    emptyOutDir: true,
    target: 'es2022',
    sourcemap: false,
    chunkSizeWarningLimit: 800,
  },
})
