/** Real Next UI + disposable authenticated registered API + actual CPU NLP.
 * Never uses live credentials/data or a garment/GPU model. Explicit opt-in only.
 */
import {test,expect} from '@playwright/test';
import fs from 'node:fs';
const file=process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info=file?JSON.parse(fs.readFileSync(file,'utf8')):null;
test.skip(!info,'Requires explicitly supplied disposable API and owned Next server');

test('normal Assistant executes semantic context, preserves requirements, saves ratings, alternatives and read-only history',async({page})=>{
 const calls:{path:string;method:string}[]=[];
 await page.route('**/api/v1/**',async route=>{
  const r=route.request(),u=new URL(r.url());calls.push({path:u.pathname,method:r.method()});
  const response=await route.fetch({url:info.api+u.pathname+u.search});await route.fulfill({response});
 });
 await page.addInitScript(({token,profile}:{token:string;profile:string})=>{
  sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile);
 },info);
 await page.goto(info.site+'/assistant');
 await page.getByRole('combobox',{name:'Select active wardrobe profile',exact:true}).selectOption(info.profile);
 const raw="I'm attending an employment screening as a candidate and I need black trousers.";
 await page.getByLabel('What would you like to wear?',{exact:true}).fill(raw);
 const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
 await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();
 const response=await pending;expect(response.status()).toBe(201);const answer=await response.json();
 const proof=answer.provenance.registered_wardrobe_selection;
 expect(proof.version).toBe('registered-wardrobe-quality-1.3.0');
 expect(proof.semantic_proposal.analysis.context).toBe('professional.job_interview');
 expect(proof.semantic_proposal.analysis.role).toBe('candidate');
 expect(proof.semantic_proposal.analysis.context_resolution.provenance).toBe('semantic_fallback');
 const lower=answer.items.filter((i:{garment_role:string})=>i.garment_role==='lower');
 expect(lower.length).toBeGreaterThan(0);
 expect(lower.every((i:{category:string;name:string})=>i.category==='trousers'&&i.name==='Black Trousers')).toBe(true);
 await expect(page.getByTestId('recommendation-result')).toBeVisible();
 await expect(page.getByRole('button',{name:'Like this outfit',exact:true})).toHaveAttribute('aria-pressed','false');
 await page.getByRole('button',{name:'Like this outfit',exact:true}).click();
 await expect(page.getByText(/Liked outfit saved/)).toBeVisible();
 const alternative=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
 await page.getByRole('button',{name:'Suggest another outfit',exact:true}).click();
 const next=await alternative;expect(next.status()).toBe(201);
 const nextAnswer=await next.json();expect(nextAnswer.id).not.toBe(answer.id);
 await expect(page.getByTestId('recommendation-result')).toBeVisible();
 await expect(page.getByRole('button',{name:'Suggest another outfit',exact:true})).toBeEnabled();
 await page.goto(info.site+'/history');
 await expect(page.getByRole('heading',{name:'Recommendation history'})).toBeVisible();
 const link=page.locator('[aria-label="Saved recommendations"] > a').first();await expect(link).toBeVisible();
 const before=calls.filter(c=>c.method==='POST'&&c.path==='/api/v1/recommendations').length;
 await link.click();await expect(page.getByRole('heading',{name:'Your past recommendation'})).toBeVisible();
 await expect(page.getByTestId('recommendation-result')).toBeVisible();
 expect(calls.filter(c=>c.method==='POST'&&c.path==='/api/v1/recommendations')).toHaveLength(before);
 await expect(page.getByRole('button',{name:'Suggest another outfit',exact:true})).toHaveCount(0);
 expect(calls.some(c=>c.path.includes('/candidate'))).toBe(false);
 await page.goto(info.site+'/outfit-review');
 await expect(page.locator('main')).not.toContainText('AI Outfit Review is disabled');
});
