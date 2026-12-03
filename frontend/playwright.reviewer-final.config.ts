import {defineConfig} from '@playwright/test';
import shopping from './playwright.shopping-presentation.config';

export default defineConfig({
  ...shopping,
  testMatch:'reviewer-final-browser.spec.ts',
});
