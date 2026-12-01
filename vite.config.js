import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api/9router': {
        target: 'http://localhost:20128',
        rewrite: (path) => path.replace(/^\/api\/9router/, ''),
        changeOrigin: true
      },
      '/api/voicebox': {
        target: 'http://localhost:17493',
        rewrite: (path) => path.replace(/^\/api\/voicebox/, ''),
        changeOrigin: true
      },
      '/api/voice': {
        target: process.env.VITE_VOICE_BACKEND || 'https://topdoo.com',
        changeOrigin: true
      }
    }
  }
})
