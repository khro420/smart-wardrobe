import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',testMatch:'shopping-presentation-browser.spec.ts',workers:1,timeout:120000,use:{headless:true,screenshot:'off',trace:'off',video:'off',launchOptions:{executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'}}});
