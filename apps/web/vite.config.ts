import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// NGJ_API_URL overrides the backend address when port 8000 is taken.
const proxy = {
  '/api': { target: process.env.NGJ_API_URL ?? 'http://localhost:8000', changeOrigin: true, rewrite: (p: string) => p.replace(/^\/api/, '') },
}

export default defineConfig({ plugins: [react(), tailwindcss()], server: { proxy }, preview: { proxy } })
