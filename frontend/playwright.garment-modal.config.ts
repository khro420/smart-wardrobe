import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',testMatch:'garment-modal.spec.ts',workers:1,retries:0,timeout:180000,expect:{timeout:15000},use:{actionTimeout:15000,headless:true,channel:'chrome',trace:'retain-on-failure',viewport:{width:1440,height:1000}}});
