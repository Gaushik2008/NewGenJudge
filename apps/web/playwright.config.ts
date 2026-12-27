import { defineConfig } from '@playwright/test'

// Starts a throwaway backend (fresh SQLite, mock provider) and the dev server.
// NGJ_E2E_PORT: another port when 8765 is taken on the developer's machine
const PORT = process.env.NGJ_E2E_PORT ?? '8765'
const API = `http://localhost:${PORT}`
const env = { NGJ_DATABASE_URL: 'sqlite:///./var/e2e.db', NGJ_MALWARE_SCAN: 'false', NGJ_LLM_PROVIDER: 'mock',
  NGJ_STORAGE_DIR: './var/e2e-storage', PYTHONPATH: 'packages:apps/api:apps/worker' }

export default defineConfig({
  testDir: 'e2e', timeout: 60_000, workers: 1, reporter: 'line',
  use: { baseURL: 'http://localhost:5183' },
  webServer: [
    { command: 'rm -rf var/e2e.db var/e2e-storage && uv run alembic upgrade head && uv run python scripts/load_legal_data.py && uv run uvicorn e2e_api:app --app-dir apps/web/e2e --port ' + PORT,
      cwd: '../..', env, url: `${API}/ready`, timeout: 420_000, reuseExistingServer: false },
    { command: 'pnpm exec vite --port 5183 --strictPort', env: { NGJ_API_URL: API }, url: 'http://localhost:5183', reuseExistingServer: false },
  ],
})
