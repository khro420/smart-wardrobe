/** Actual Chrome/Next/authenticated disposable API. No live wardrobe writes. */
import {test,expect} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
const file=process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info=file?JSON.parse(fs.readFileSync(file,'utf8')):null;
test.skip(!info,'Requires authorized disposable backend and owned frontend');

test('visible manual corrections and retained history stay separate from inference',async({page})=>{
 const errors:string[]=[],calls:{path:string;method:string}[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/api/v1/**',async route=>{const r=route.request(),u=new URL(r.url());calls.push({path:u.pathname,method:r.method()});const response=await route.fetch({url:info.api+u.pathname+u.search});await route.fulfill({response});});
 await page.addInitScript(({token,profile}:{token:string;profile:string})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile);},info);
 await page.goto(info.site+'/assistant');await page.getByRole('combobox',{name:'Select active wardrobe profile',exact:true}).selectOption(info.profile);
 for(const raw of ['I have a presentation tomorrow.',"I'm attending a wedding.","I'm going to play volleyball."]){
  await page.getByLabel('What would you like to wear?',{exact:true}).fill(raw);
  const response=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
  await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();expect((await response).status()).toBe(201);
  const result=page.getByTestId('recommendation-result');await expect(result).toBeVisible();
  await expect(result.getByText(/saved style labels matching the/).first()).toBeVisible();
  if(raw.includes('wedding'))await expect(result.getByText(/Ordinary guest attendance is assumed; you did not state a guest role/).first()).toBeVisible();
  if(raw.includes('volleyball'))await page.screenshot({path:path.join(path.dirname(file!),'SPORTS.private.png'),fullPage:true});
  await page.getByRole('button',{name:'New Chat',exact:true}).click();
 }
 await page.getByLabel('What would you like to wear?',{exact:true}).fill("I'm getting married.");
 const refuse=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
 await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();expect((await refuse).status()).toBe(422);
 await expect(page.getByText('Specialised wedding attire is outside the supported guest policy.',{exact:true})).toBeVisible();
 await page.goto(info.site+'/history');
 await expect(page.getByText('Your latest 100 completed recommendation conversations are kept. Older history is automatically removed.',{exact:true})).toBeVisible();
 const links=page.locator('[aria-label="Saved recommendations"] > a');await expect(links).toHaveCount(12);
 for(let n=1;n<=9;n++){
  await expect(page.getByText(`Page ${n} of 9`,{exact:true})).toBeVisible();
  await expect(links).toHaveCount(n===9?4:12);
  if(n<9)await page.getByRole('button',{name:'Next',exact:true}).click();
 }
 await expect(page.getByRole('button',{name:'Next',exact:true})).toBeDisabled();
 await page.getByLabel('Search your requests').fill('I have a presentation tomorrow.');await page.getByRole('button',{name:'Search',exact:true}).click();
 await expect(links).toHaveCount(1);
 await page.getByLabel('Search your requests').fill('');await page.getByRole('button',{name:'Search',exact:true}).click();await expect(links).toHaveCount(12);
 await page.screenshot({path:path.join(path.dirname(file!),'HISTORY.private.png'),fullPage:true});
 const generated=calls.filter(c=>c.method==='POST'&&c.path==='/api/v1/recommendations').length;
 await links.first().click();await expect(page.getByTestId('recommendation-result')).toBeVisible();expect(calls.filter(c=>c.method==='POST'&&c.path==='/api/v1/recommendations')).toHaveLength(generated);
 await page.goto(info.site+'/outfit-review');
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'controlled.png',mimeType:'image/png',buffer:fs.readFileSync(path.join(path.dirname(file!),'CONTROL.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('top');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('black');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('trousers');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('black');
 await page.getByLabel('What would you like to know about your outfit?',{exact:true}).fill('Does this outfit contain a black shirt suitable for shopping?');
 await page.getByLabel('I checked the clothes for the intended person',{exact:false}).check();
 const reviewed=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));
 await page.getByRole('button',{name:'Review my outfit',exact:true}).click();expect((await reviewed).status()).toBe(200);
 const assessment=page.getByRole('region',{name:'Quick preview results',exact:true});await expect(assessment).toBeVisible();
 await expect(assessment.getByText('Items you asked about',{exact:true})).toBeVisible();await expect(assessment.getByText(/generic Top category/).first()).toBeVisible();
 await expect(assessment.getByText(/This does not meet your requirement/)).toHaveCount(0);
 await expect(assessment.getByText(/I cannot check this requirement yet/)).toHaveCount(0);
 await expect(assessment.getByText(/outfit contain a black/)).toHaveCount(0);
 expect(calls.some(c=>c.method==='POST'&&(c.path.endsWith('/extract')||c.path.endsWith('/analyze')))).toBe(false);
 expect(errors).toEqual([]);await page.screenshot({path:path.join(path.dirname(file!),'INVENTORY.private.png'),fullPage:true});await page.unrouteAll({behavior:'wait'});
});

test('an emptied older page recovers without generation or retrying a recommendation',async({page})=>{
 let emptied=false,firstReads=0;const mutations:string[]=[];
 page.on('request',r=>{if(new URL(r.url()).pathname.startsWith('/api/v1/')&&r.method()!=='GET')mutations.push(new URL(r.url()).pathname);});
 await page.route('**/api/v1/chats?**',async route=>{
  const u=new URL(route.request().url());
  if(!u.searchParams.has('cursor'))firstReads++;
  else if(!emptied){
   emptied=true;const response=await route.fetch({url:info.api+u.pathname+u.search});const body=await response.json();
   await route.fulfill({status:200,json:{...body,items:[],next_cursor:null}});return;
  }
  await route.continue();
 });
 await page.addInitScript(({token,profile}:{token:string;profile:string})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile);},info);
 await page.goto(info.site+'/history');await expect(page.getByText('Page 1 of 9',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Next',exact:true}).click();
 await expect.poll(()=>firstReads).toBe(2);await expect(page.getByText('Page 1 of 9',{exact:true})).toBeVisible();
 await expect(page.locator('[aria-label="Saved recommendations"] > a')).toHaveCount(12);
 expect(emptied).toBe(true);expect(mutations).toEqual([]);
 // Only this stale-page response is simulated; all ordinary data and normal
 // history navigation in the first browser test use the disposable real API.
 await page.unrouteAll({behavior:'wait'});
});
