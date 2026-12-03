import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests", testMatch: ["assistant-cleanup.spec.ts", "selection-details.spec.ts", "profile-cleanup.spec.ts"],
  workers: 1, retries: 0, timeout: 120000, expect: { timeout: 20000 },
  use: { headless: true, channel: "chrome", screenshot: "off", trace: "off", video: "off" },
});
