import { defineConfig, loadEnv } from 'vite';
import vue from '@vitejs/plugin-vue';
import { fileURLToPath, URL } from 'node:url';
export default defineConfig(({ mode }) => ({
  plugins: [vue()],
  resolve: {
    dedupe: ['vue'],
    alias: {
      '@mobile-ui': fileURLToPath(new URL('./src/legacy/mobile-ui', import.meta.url)),
      '@api-adapter': fileURLToPath(new URL('./src/legacy/api-adapter/index.ts', import.meta.url)),
    },
  },
  server: { host: '0.0.0.0', allowedHosts: ['terminal.local'], proxy: { '/api': { target: loadEnv(mode, '.', '').VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000', changeOrigin: true } } },
}));
