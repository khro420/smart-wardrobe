import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',testMatch:'recommender-comprehensive.spec.ts',workers:1,retries:0,timeout:120000,use:{headless:true,channel:'chrome',trace:'retain-on-failure'}});
