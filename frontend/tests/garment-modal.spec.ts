/** Real Chrome/Next + disposable authenticated API. No models or live mutations. */
import {test,expect} from '@playwright/test';
import fs from 'node:fs';import path from 'node:path';
const source=process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info=source?JSON.parse(fs.readFileSync(source,'utf8')):null;
test.skip(!info,'Explicit disposable integration server required');
test('modal consolidation preserves layout, authority, atomic failures and keyboard behaviour',async({page})=>{
 const folder=path.dirname(source!),fixture=JSON.parse(fs.readFileSync(path.join(folder,'FIXTURE.json'),'utf8'));
 const headers={Authorization:'Bearer '+info.token,'X-Wardrobe-Profile-Id':info.profile};
 const failures:string[]=[];page.on('pageerror',e=>failures.push(e.message));
 await page.addInitScript(({token,profile}:{token:string;profile:string})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile);},info);
 const garments=async()=>{const r=await page.request.get(info.api+'/api/v1/wardrobe/garments',{headers});expect(r.status()).toBe(200);return r.json();};
 const read=async(id:string)=>(await garments()).find((g:{id:string})=>g.id===id);
 const initial=await read(fixture.top);
 const card=(id:string)=>page.locator(`[data-garment-id="${id}"]`);
 const modal=page.getByRole('dialog',{name:'Edit garment',exact:true});
 const open=async(id:string)=>{await card(id).getByRole('button',{name:'Edit',exact:true}).click();await expect(modal).toBeVisible();};
 const save=async()=>{const response=page.waitForResponse(r=>r.request().method()==='PATCH'&&new URL(r.url()).pathname.includes('/wardrobe/garments/'));await modal.getByRole('button',{name:'Save changes',exact:true}).click();return response;};
 const screenshot=async(name:string)=>{await modal.getByTestId('garment-modal-body').evaluate(e=>e.scrollTop=0);await page.screenshot({path:path.join(folder,name+'.png')});};
 await page.goto(info.site+'/wardrobe');await expect(card(fixture.top)).toBeVisible();
 await expect(page.getByTestId('wearer-category-guidance')).not.toContainText('Checking');
 await expect(page.getByText('Additional occasion evidence',{exact:true})).toHaveCount(0);
 await page.screenshot({path:path.join(folder,'01-WARDROBE.png')});
 await card(fixture.top).getByRole('button',{name:'Edit',exact:true}).scrollIntoViewIfNeeded();
 const scrollY=await page.evaluate(()=>window.scrollY);
 const bounds=await page.locator('[data-garment-id]').evaluateAll(es=>es.slice(0,3).map(e=>{const r=e.getBoundingClientRect(),im=e.querySelector('img')?.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,image:im?{width:im.width,height:im.height}:null};}));
 await open(fixture.top);
 expect(await page.locator('[data-garment-id]').evaluateAll(es=>es.slice(0,3).map(e=>{const r=e.getBoundingClientRect(),im=e.querySelector('img')?.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,image:im?{width:im.width,height:im.height}:null};}))).toEqual(bounds);
 expect(await page.evaluate(()=>document.body.style.overflow)).toBe('hidden');
 await expect(modal.getByText('More garment details (optional)',{exact:true})).toBeVisible();
 await expect(modal.getByLabel('Neckline value',{exact:true})).not.toBeVisible();
 await screenshot('02-EDIT-MODAL');
 await page.keyboard.press('Escape');await expect(modal).not.toBeVisible();
 await expect(card(fixture.top).getByRole('button',{name:'Edit',exact:true})).toBeFocused();expect(await page.evaluate(()=>window.scrollY)).toBe(scrollY);
 expect(await read(fixture.top)).toEqual(initial);
 // Unsaved changes are retained when the discard warning is declined.
 await open(fixture.top);await modal.getByLabel('Garment name value',{exact:true}).fill('Unsaved control');
 page.once('dialog',d=>d.dismiss());await modal.getByRole('button',{name:'Cancel',exact:true}).click();await expect(modal).toBeVisible();
 page.once('dialog',d=>d.accept());await page.keyboard.press('Escape');await expect(modal).not.toBeVisible();expect(await read(fixture.top)).toEqual(initial);
 // One PATCH combines independently explicit evidence actions.
 await open(fixture.top);await modal.getByLabel('Confirmed colour family',{exact:true}).selectOption('grey');
 await modal.getByLabel('Style value 1',{exact:true}).selectOption('casual');await modal.getByLabel('Style value 2',{exact:true}).selectOption('sporty');
 await modal.getByRole('group',{name:'Pattern',exact:true}).getByRole('button',{name:/save as unknown/}).click();
 await modal.getByRole('combobox',{name:'Reviewed garment type',exact:true}).selectOption('t_shirt');await modal.getByLabel('Reason for this review',{exact:true}).fill('Disposable owner type review');await modal.getByRole('checkbox').check();await modal.getByRole('button',{name:'Include garment type in save',exact:true}).click();expect((await read(fixture.top)).verified_subtype.state).toBe(initial.verified_subtype.state);
 await modal.getByText('More garment details (optional)',{exact:true}).click();
 await modal.getByLabel('Neckline value',{exact:true}).selectOption('square');await modal.getByLabel('Colour temperature value',{exact:true}).selectOption('cool');
 await modal.getByLabel('Material value 1',{exact:true}).selectOption('cotton');
 await modal.getByLabel('collared neckline',{exact:true}).selectOption('true');await modal.getByLabel('Dated condition observation',{exact:true}).selectOption('clean_intact');
 await screenshot('03-MORE-DETAILS');
 await modal.getByRole('group',{name:'Construction and condition (optional)',exact:true}).scrollIntoViewIfNeeded();await page.screenshot({path:path.join(folder,'04-CONSTRUCTION-CONDITION.png')});
 await modal.getByText('Occasion restrictions (optional)',{exact:true}).click();
 await modal.getByLabel('Earlier wedding override',{exact:true}).selectOption('unknown');
 const restriction=initial.tag_edit.declarations.find((d:{field:string;value:string})=>d.field==='occasion'&&d.value==='shopping');
 await modal.getByLabel('Occasion: '+restriction.label,{exact:true}).selectOption('unknown');
 await modal.getByLabel('Earlier wedding override',{exact:true}).scrollIntoViewIfNeeded();await page.screenshot({path:path.join(folder,'05-OCCASION-RESTRICTIONS.png')});
 expect((await save()).status()).toBe(200);await expect(modal).not.toBeVisible();await expect(page.getByText('Garment updated.',{exact:true})).toBeVisible();
 let g=await read(fixture.top);expect(g.verified_subtype.value).toBe('t_shirt');expect(g.colour_family_confirmation.family).toBe('grey');expect(g.primary_colour).toBe(initial.primary_colour);expect(g.attributes.color_palette).toEqual(initial.attributes.color_palette);
 expect(g.description.evidence.fields.style.canonical_values.sort()).toEqual(['casual','sporty']);expect(g.description.source_qualified.style).toBe(true);
 expect(g.description.evidence.fields.pattern.state).toBe('Absent');expect(g.appearance_edit.current).toBe(true);expect(Object.fromEntries(g.appearance_edit.features).collared_neckline).toBe(true);
 expect(g.contextual_edit.wedding_choice).toBe('unknown');expect(g.attributes.custom_tags).not.toContain('rec:v1:occasion:shopping:deny');
 await open(fixture.top);await expect(modal.getByLabel('Confirmed colour family',{exact:true})).toHaveValue('grey');
 await modal.getByText('More garment details (optional)',{exact:true}).click();await expect(modal.getByLabel('Neckline value',{exact:true})).toHaveValue('square');
 await modal.getByRole('button',{name:'Withdraw observations when I save',exact:true}).click();expect((await save()).status()).toBe(200);await expect(modal).not.toBeVisible();expect((await read(fixture.top)).appearance_edit.state).toBe('Missing');
 // Real optimistic conflict; another authenticated edit occurs while this form is open.
 await open(fixture.top);await modal.getByLabel('Garment name value',{exact:true}).fill('Pending after conflict');
 expect((await page.request.patch(info.api+'/api/v1/wardrobe/garments/'+fixture.top,{headers,data:{name:'Changed elsewhere'}})).status()).toBe(200);
 expect((await save()).status()).toBe(409);await expect(modal.getByRole('alert')).toContainText('pending changes');await expect(modal.getByLabel('Garment name value',{exact:true})).toHaveValue('Pending after conflict');
 page.once('dialog',d=>d.accept());await modal.getByRole('button',{name:'Cancel',exact:true}).click();await expect(modal).not.toBeVisible();
 // Reload deliberately after conflict; no silent automatic retry or overwrite.
 await page.reload();await expect(card(fixture.top)).toBeVisible();await open(fixture.top);await modal.getByLabel('Garment name value',{exact:true}).fill('Saved after explicit retry');
 await page.route('**/api/v1/wardrobe/garments/'+fixture.top,async route=>{if(route.request().method()==='PATCH')await route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'Controlled save failure'})});else await route.continue();});
 expect((await save()).status()).toBe(503);await expect(modal.getByRole('alert')).toContainText('Controlled save failure');expect((await read(fixture.top)).name).toBe('Changed elsewhere');
 await page.unroute('**/api/v1/wardrobe/garments/'+fixture.top);expect((await save()).status()).toBe(200);await expect(modal).not.toBeVisible();
 // Second garment, applicability, constrained viewport and native focus containment.
 await page.setViewportSize({width:390,height:844});await open(fixture.bottom);
 await modal.getByText('More garment details (optional)',{exact:true}).click();await expect(modal.getByLabel('Neckline value',{exact:true})).toHaveCount(0);await expect(modal.getByLabel('Sleeve length value',{exact:true})).toHaveCount(0);
 const box=await modal.boundingBox();expect(box!.width).toBeLessThanOrEqual(390);expect(box!.x).toBeGreaterThanOrEqual(0);
 for(let i=0;i<20;i++){await page.keyboard.press('Tab');expect(await page.evaluate(()=>!!document.activeElement?.closest('dialog'))).toBe(true);}
 await modal.getByTestId('garment-modal-body').evaluate(e=>e.scrollTop=e.scrollHeight);await expect(modal.getByRole('button',{name:'Save changes',exact:true})).toBeInViewport();await expect(modal.getByRole('heading',{name:'Edit garment',exact:true})).toBeInViewport();
 await page.screenshot({path:path.join(folder,'06-MOBILE.png')});await page.keyboard.press('Escape');await expect(modal).not.toBeVisible();await expect(card(fixture.bottom).getByRole('button',{name:'Edit',exact:true})).toBeFocused();
 expect(await page.evaluate(()=>document.body.style.overflow)).not.toBe('hidden');await expect(page.getByText('Additional occasion evidence',{exact:true})).toHaveCount(0);
 expect(failures).toEqual([]);fs.writeFileSync(path.join(folder,'OUTCOME.json'),JSON.stringify({browser:'Actual Chrome and normal Next proxy',recognition_models_executed:false,mutations:'Disposable authenticated database only',grid_unchanged:true,scroll_and_focus_restored:true,all_evidence_actions_one_atomic_patch:true,page_errors:failures},null,2));
});
