import {test, expect} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';

const file = process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info = file ? JSON.parse(fs.readFileSync(file, 'utf8')) : null;

test.skip(!info, 'Requires disposable authenticated backend');

test('Resources and consent preserve manual entry and assessment', async ({page}) => {
  let extractionCalls=0;
  let readinessCalls=0;
  await page.route('**/api/v1/**', async route => {
    const url = new URL(route.request().url());
    if(url.pathname.endsWith('/readiness')){
      readinessCalls++;
      await route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({version:'student1-readiness-e18-3-0.1.0',status:'insufficient_ram',ready:false,resources_reserved:false,attempt_consumed:false,extraction_rechecks:true})});
      return;
    }
    if(url.pathname.endsWith('/extract')){
      extractionCalls++;
      await route.fulfill({status:409,body:'Guarded test forbids extraction'});
      return;
    }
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
  await expect(page.getByLabel('My games are closed, processing/try-on',{exact:false})).toHaveCount(0);
  page.once('dialog',d=>d.dismiss());
  await page.getByRole('button',{name:'Extract clothes',exact:true}).click();
  expect(readinessCalls).toBe(0);
  page.once('dialog',d=>{expect(d.message()).toContain('monitored desktop activity');d.accept();});
  await page.getByRole('button',{name:'Extract clothes',exact:true}).click();
  await expect(page.getByText(/Insufficient system resources/)).toBeVisible();
  expect(extractionCalls).toBe(0);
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
  expect(assessment.version).toBe('active-review-request-feedback-1.6.2');
  expect(assessment.review_assessment.request.occasions[0].interpretation.context).toBe('everyday.shopping');
  expect(assessment.review_assessment.request.review_objectives[0]).toMatchObject({axis:'palette_goal', value:'intentional_contrast'});
  await expect(page.getByText(/Intentional colour contrast: Not achieved/i)).toBeVisible();
  await expect(page.getByText('What you could try', {exact:true})).toBeVisible();
});
