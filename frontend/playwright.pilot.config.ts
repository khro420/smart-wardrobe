// Browser/React verification with intercepted HTTP only. Never starts app services.
import { defineConfig } from "@playwright/test";
import { tmpdir } from "node:os";
import { join } from "node:path";
export default defineConfig({
  testDir:"./tests",testMatch:["outfit-review-pilot.spec.ts","outfit-review-occasion.spec.ts","outfit-review-pilot-analysis.spec.ts","outfit-review-stabilization.spec.ts"],workers:1,timeout:30000,
  outputDir:join(tmpdir(),"smart-wardrobe-local-pilot-browser-results"),
  reporter:"list",use:{headless:true,launchOptions:{args:["--disable-gpu"]}},
});
