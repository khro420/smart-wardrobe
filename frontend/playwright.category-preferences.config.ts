import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',testMatch:'category-preferences.spec.ts',workers:1,retries:0,timeout:180000,use:{headless:true,channel:'chrome',trace:'retain-on-failure'}});
