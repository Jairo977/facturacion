import { defineConfig } from 'vite';

export default defineConfig({
  build: {
    outDir: 'static/dist',
    emptyOutDir: false,
    rollupOptions: {
      input: 'assets/main.js',
      output: {
        entryFileNames: 'main.js',
        assetFileNames: '[name].[ext]'
      }
    }
  },
  server: {
    port: 5173,
    strictPort: true
  }
});