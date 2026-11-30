import {defineConfig} from "@playwright/test";
export default defineConfig({testDir:"./tests",testMatch:"final-outfit-ui.spec.ts",workers:1,retries:0,timeout:45000,use:{headless:true,channel:"chrome",viewport:{width:1440,height:1000},trace:"retain-on-failure"},reporter:"list"});
