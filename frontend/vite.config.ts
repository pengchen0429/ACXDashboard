import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

// https://vite.dev/config/
export default defineConfig(({ mode }) => ({
  plugins: [
    vue(),
    vueDevTools(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  ...(mode === 'dyecontrol' && {
    base: './',
    define: { 'process.env.NODE_ENV': JSON.stringify('production') },
    build: {
      outDir: '../static/vue/dyecontrol',
      emptyOutDir: true,
      copyPublicDir: false,
      lib: {
        entry: fileURLToPath(new URL('./src/views/dyecontrol/main.ts', import.meta.url)),
        formats: ['es'],
        fileName: () => 'dyecontrol.js',
        cssFileName: 'dyecontrol',
      },
    },
  }),
}))
