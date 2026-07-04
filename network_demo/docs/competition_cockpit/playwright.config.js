import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  timeout: 30_000,
  expect: {
    timeout: 8_000,
  },
  use: {
    baseURL: "http://127.0.0.1:5177/competition_cockpit/",
    browserName: "chromium",
    viewport: { width: 1440, height: 1000 },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "python -m http.server 5177 --bind 127.0.0.1 --directory ..",
    url: "http://127.0.0.1:5177/competition_cockpit/",
    reuseExistingServer: true,
    timeout: 15_000,
  },
});
