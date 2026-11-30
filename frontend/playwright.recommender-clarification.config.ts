import { defineConfig } from "@playwright/test";
export default defineConfig({ testDir: "./tests", testMatch: "recommender-clarification.spec.ts", workers: 1, retries: 0, timeout: 60000, use: { headless: true, channel: "chrome", trace: "retain-on-failure" } });
