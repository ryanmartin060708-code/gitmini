import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  timeout: 30000,
  workers: 1,
  use: { baseURL: 'http://127.0.0.1:5173', viewport: { width: 1440, height: 960 }, trace: 'retain-on-failure', browserName: 'chromium', channel: 'chrome', screenshot: 'only-on-failure' },
  webServer: [
    { command: '..\\.venv\\Scripts\\python.exe ..\\scripts\\e2e_server.py', url: 'http://127.0.0.1:8000/api/repositories', reuseExistingServer: false, timeout: 30000 },
    { command: 'npm run dev', url: 'http://127.0.0.1:5173', reuseExistingServer: false, timeout: 30000 },
  ],
});
