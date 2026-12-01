import {defineConfig} from "@playwright/test";
export default defineConfig({testDir:"./tests",testMatch:"homepage-session.spec.ts",workers:1,retries:0,timeout:60000,expect:{timeout:15000},use:{baseURL:process.env.SMART_WARDROBE_HOME_SITE??"http://127.0.0.1:3000",headless:true,channel:"chrome",viewport:{width:1440,height:1000},trace:"retain-on-failure"},reporter:"list"});
