/** Actual consumer UI and disposable authenticated API; retained NLP only. */
import {test,expect} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
const file=process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info=file?JSON.parse(fs.readFileSync(file,'utf8')):null;
test.skip(!info,'Requires owned disposable verification services');

test('shared category preference, precise reference clarification and correction',async({page})=>{
 const errors:string[]=[],calls:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/api/v1/**',async route=>{const r=route.request(),u=new URL(r.url());if(r.method()==='POST')calls.push(u.pathname);const response=await route.fetch({url:info.api+u.pathname+u.search});await route.fulfill({response});});
 await page.addInitScript(({token,profile}:{token:string;profile:string})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile);},info);
 await page.goto(info.site+'/assistant');await page.getByRole('combobox',{name:'Select active wardrobe profile',exact:true}).selectOption(info.profile);
 await page.getByLabel('What would you like to wear?',{exact:true}).fill("I'm going to play volleyball.");
 const recommended=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
 await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();expect((await recommended).status()).toBe(201);
 await expect(page.getByRole('region',{name:'Why this outfit',exact:true}).getByText('Shorts were preferred for recreational volleyball.',{exact:true})).toBeVisible();
 await page.screenshot({path:path.join(path.dirname(file!),'ASSISTANT.private.png'),fullPage:true});
 await page.goto(info.site+'/outfit-review');
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'control.png',mimeType:'image/png',buffer:fs.readFileSync(path.join(path.dirname(file!),'CONTROL.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('shirt');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('black');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('trousers');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('black');
 const question=page.getByLabel('What would you like to know about your outfit?',{exact:true});
 const confirmed=page.getByLabel('I checked the clothes for the intended person',{exact:false});
 const result=page.getByRole('region',{name:'Quick preview results',exact:true});
 async function review(){await confirmed.check();const response=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await page.getByRole('button',{name:'Review my outfit',exact:true}).click();expect((await response).status()).toBe(200);await expect(result).toBeVisible();}
 await question.fill('Is my black T-shirt suitable for shopping?');await review();
 await expect(result.getByText('A partial review; the requested garment needs clarification.',{exact:true})).toBeVisible();
 await expect(result.getByText(/black shirt, but no confirmed black T-shirt/).first()).toBeVisible();
 await expect(result.getByText(/Did you mean the shirt/).first()).toBeVisible();
 await page.screenshot({path:path.join(path.dirname(file!),'REFERENCE.private.png'),fullPage:true});
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('top');await expect(confirmed).not.toBeChecked();await expect(result).not.toBeVisible();await review();
 await expect(result.getByText(/generic Top does not establish Shirt or T-shirt/).first()).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('t_shirt');await review();
 await expect(result.getByText(/requested garment needs clarification/)).toHaveCount(0);
 // Known style/sleeve facts are explicitly entered through the same correction UI.
 for(const n of [1,2]){
  await page.getByLabel(`Style for item ${n}`,{exact:true}).selectOption('sporty');
 }
 await page.getByLabel('Sleeve length for item 1',{exact:true}).selectOption('short');
 await question.fill('Is this outfit suitable for volleyball?');await review();
 await expect(result.getByText(/Shorts are a preferred option for recreational volleyball; trousers remain an allowed alternative/).first()).toBeVisible();
 await expect(result.getByText(/Trousers remain allowed/).first()).toBeVisible();
 await page.screenshot({path:path.join(path.dirname(file!),'REVIEWER.private.png'),fullPage:true});
 await question.fill('Is this outfit suitable for volleyball? I need trousers.');await expect(confirmed).not.toBeChecked();await review();
 await expect(result.getByText(/could consider sporty shorts/)).toHaveCount(0);
 expect(calls.some(p=>p.endsWith('/extract')||p.endsWith('/analyze'))).toBe(false);expect(errors).toEqual([]);await page.unrouteAll({behavior:'wait'});
});
