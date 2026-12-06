import { defineConfig, devices } from '@playwright/test';

const frontend = 'http://127.0.0.1:4420';
const backendPort = 8800;

// Run from a shell with the repository's Python virtual environment activated.
export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  workers: 3,
  reporter: 'list',
  use: { baseURL: frontend, trace: 'retain-on-failure' },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
  ],
  webServer: [
    {
      command: `python e2e_server.py ${backendPort}`,
      cwd: '../../backend',
      port: backendPort,
      reuseExistingServer: false,
    },
    {
      command: 'npm run start -- --host 127.0.0.1 --port 4420',
      url: frontend,
      env: { HABITFLOW_API_TARGET: `http://127.0.0.1:${backendPort}` },
      reuseExistingServer: false,
    },
  ],
});
