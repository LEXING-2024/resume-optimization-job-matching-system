import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'
// https://vite.dev/config/


export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    open: true
  },
    resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  publicDir: 'public' // 确保 public 目录下的文件可以被访问
})

