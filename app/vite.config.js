import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // deck.gl is a large single dependency; the dashboard is served locally, so a big chunk is fine.
  build: { chunkSizeWarningLimit: 2500 },
})
