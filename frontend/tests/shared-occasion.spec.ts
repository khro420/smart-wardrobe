/** Real consumer interfaces and API; controlled pixels/facts, retained NLP. */
import {test,expect} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
const file=process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info=file?JSON.parse(fs.readFileSync(file,'utf8')):null;
test.skip(!info,'Requires authenticated disposable backend and owned frontend');

test('shared occasion Assistant and Reviewer preserve their separate workflows',async({page})=>{
 const errors:string[]=[];const calls:{path:string;method:string}[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/api/v1/**',async route=>{const r=route.request(),u=new URL(r.url());calls.push({path:u.pathname,method:r.method()});const response=await route.fetch({url:info.api+u.pathname+u.search});await route.fulfill({response});});
 await page.addInitScript(({token,profile}:{token:string;profile:string})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile);},info);
 await page.goto(info.site+'/assistant');await page.getByRole('combobox',{name:'Select active wardrobe profile',exact:true}).selectOption(info.profile);
 const raw="I'm attending an employment screening and I need black trousers.";
 await page.getByLabel('What would you like to wear?',{exact:true}).fill(raw);
 let response=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
 await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();const answer=await response;expect(answer.status()).toBe(201);const a=await answer.json();
 expect(a.provenance.registered_wardrobe_selection.semantic_proposal.analysis.role).toBe('unspecified');
 expect(a.provenance.registered_wardrobe_selection.semantic_proposal.slots.context).toBe('professional.job_interview');
 await expect(page.getByTestId('recommendation-result')).toBeVisible();
 const vote=page.waitForResponse(r=>r.request().method()==='PUT'&&new URL(r.url()).pathname.endsWith('/feedback'));
 await page.getByRole('button',{name:'Like this outfit',exact:true}).click();expect((await vote).status()).toBe(200);await expect(page.getByText(/Liked outfit saved/)).toBeVisible();
 response=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
 await page.getByRole('button',{name:'Suggest another outfit',exact:true}).click();expect((await response).status()).toBe(201);
 await page.goto(info.site+'/history');const link=page.locator('[aria-label="Saved recommendations"] > a').first();await expect(link).toBeVisible();
 const generated=calls.filter(c=>c.method==='POST'&&c.path==='/api/v1/recommendations').length;await link.click();await expect(page.getByTestId('recommendation-result')).toBeVisible();expect(calls.filter(c=>c.method==='POST'&&c.path==='/api/v1/recommendations')).toHaveLength(generated);
 await page.goto(info.site+'/assistant');await page.getByRole('button',{name:'New Chat',exact:true}).click();
 await page.getByLabel('What would you like to wear?',{exact:true}).fill("I'm watching a football match.");
 const rejected=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
 await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();expect((await rejected).status()).toBe(422);
 await page.getByText('More about this request',{exact:true}).click();
 await expect(page.getByText(/Watching, coaching or officiating needs a different appearance request/)).toBeVisible();
 await page.goto(info.site+'/outfit-review');
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'controlled.png',mimeType:'image/png',buffer:fs.readFileSync(path.join(path.dirname(file!),'CONTROL.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('shirt');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('white');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('trousers');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('black');
 const question=page.getByLabel('What would you like to know about your outfit?',{exact:true}),confirm=page.getByLabel('I checked the clothes for the intended person',{exact:false});
 for(const [raw,context] of [['Is this outfit suitable for a wedding?','ceremony.wedding'],['Is this outfit suitable for some retail therapy?','everyday.shopping']]){
  await question.fill(raw);await expect(confirm).not.toBeChecked();await confirm.check();
  const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));
  await page.getByRole('button',{name:'Review my outfit',exact:true}).click();const r=await pending;expect(r.status()).toBe(200);const body=await r.json();
  expect(body.occasion_feedback.version).toBe('active-review-request-feedback-1.4.9');expect(body.occasion_feedback.review_assessment.request.unresolved).toEqual([]);
  expect(body.occasion_feedback.review_assessment.request.occasions[0].interpretation.context).toBe(context);
  expect(body.occasion_feedback.review_assessment.appearance_evaluation.scores).toBeNull();
  await expect(page.getByRole('region',{name:'Quick preview results',exact:true})).toBeVisible();
  await expect(page.getByText('A partial occasion review; some clothing details are still unknown.',{exact:true})).toBeVisible();
  await expect(page.getByLabel('Clothing type 1',{exact:true})).toHaveValue('shirt');
 }
 expect(calls.some(c=>c.method==='POST'&&(c.path.endsWith('/extract')||c.path.endsWith('/analyze')))).toBe(false);
 expect(errors).toEqual([]);await page.screenshot({path:path.join(path.dirname(file!),'BOTH_INTERFACES.private.png'),fullPage:true});await page.unrouteAll({behavior:'wait'});
});
