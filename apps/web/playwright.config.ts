import { defineConfig, devices } from "@playwright/test";

const ci = !!process.env.CI;
// BASE_URL points the tests at a deployed site instead of starting local servers.
const live = process.env.BASE_URL;

export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  retries: ci ? 1 : 0,
  reporter: ci ? "github" : "list",
  use: {
    baseURL: live ?? "http://localhost:3000",
    // Locally, use the Chrome already installed; CI installs Playwright's Chromium.
    channel: ci ? undefined : "chrome",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "phone", use: { ...devices["Pixel 7"], viewport: { width: 390, height: 844 } } },
  ],
  webServer: live ? undefined : [
    {
      command: ".venv/bin/uvicorn app.main:app --port 8000",
      cwd: "../../services/api",
      url: "http://localhost:8000/health",
      reuseExistingServer: !ci,
      timeout: 60_000,
    },
    {
      command: ci ? "pnpm start" : "pnpm dev",
      url: "http://localhost:3000",
      reuseExistingServer: !ci,
      timeout: 120_000,
    },
  ],
});
