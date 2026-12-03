import {defineConfig} from '@playwright/test';
import shopping from './playwright.shopping-presentation.config';

export default defineConfig({
  ...shopping,
  testMatch:'reviewer-objective-browser.spec.ts',
});
