import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true, // escucha en la red local, no solo en localhost (para probar desde el teléfono)
  },
})
