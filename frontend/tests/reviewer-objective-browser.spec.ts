import {test, expect} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';

const file = process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info = file ? JSON.parse(fs.readFileSync(file, 'utf8')) : null;

test.skip(!info, 'Requires disposable authenticated backend');

test('Reviewer displays an unmet contrast objective', async ({page}) => {
  await page.route('**/api/v1/**', async route => {
    const url = new URL(route.request().url());
    const response = await route.fetch({url: info.api + url.pathname + url.search});
    await route.fulfill({response});
  });
  await page.addInitScript(({token, profile}: {token: string; profile: string}) => {
    sessionStorage.setItem('smart_wardrobe_access_token', token);
    sessionStorage.setItem('smart_wardrobe_profile_id', profile);
  }, info);
  await page.goto(info.site+'/outfit-review');
  await expect(page.getByText('Advanced settings', {exact:true}).locator('..')).not.toHaveAttribute('open', '');
  await page.getByLabel('JPEG or PNG').setInputFiles({
    name:'controlled.png', mimeType:'image/png',
    buffer: fs.readFileSync(path.join(path.dirname(file!), 'CONTROL.png')),
  });
  await page.getByLabel('I have permission to use this real photo for outfit review.').check();
  await page.getByRole('button', {name:'Upload reference photo', exact:true}).click();
  await page.getByLabel('Clothing type 1', {exact:true}).selectOption('shirt');
  await page.getByLabel('Add colour to item 1', {exact:true}).selectOption('black');
  await page.getByRole('button', {name:'Add garment', exact:true}).click();
  await page.getByLabel('Clothing type 2', {exact:true}).selectOption('trousers');
  await page.getByLabel('Add colour to item 2', {exact:true}).selectOption('black');
  await page.getByLabel('What would you like to know about your outfit?').fill(
    "I'm going shopping and I want my colours to contrast.");
  await page.getByLabel('I checked the clothes for the intended person').check();
  const pending = page.waitForResponse(r => r.request().method()==='POST' && new URL(r.url()).pathname.endsWith('/evaluate'));
  await page.getByRole('button', {name:'Review my outfit'}).click();
  const response = await pending;
  expect(response.status()).toBe(200);
  const assessment = (await response.json()).occasion_feedback;
  expect(assessment.version).toBe('active-review-request-feedback-1.6.1');
  expect(assessment.review_assessment.request.occasions[0].interpretation.context).toBe('everyday.shopping');
  expect(assessment.review_assessment.request.review_objectives[0]).toMatchObject({axis:'palette_goal', value:'intentional_contrast'});
  await expect(page.getByText(/Intentional colour contrast: Not achieved/i)).toBeVisible();
  await expect(page.getByText('What you could try', {exact:true})).toBeVisible();
});
