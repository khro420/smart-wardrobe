/** Actual Chrome/Next and disposable authenticated API, no recognition models. */
import {test,expect} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
const file=process.env.SMART_WARDROBE_ACTIVE_MINILM_BROWSER;
const info=file?JSON.parse(fs.readFileSync(file,'utf8')):null;
test.skip(!info,'Requires owned disposable backend/frontend');

test('normal edits qualify multiple styles and colour family without changing image colours',async({page})=>{
 const errors:string[]=[],patches:unknown[]=[];page.on('pageerror',e=>errors.push(e.message));
 page.on('request',q=>{if(q.method()==='PATCH'&&new URL(q.url()).pathname.includes('/wardrobe/garments/'))patches.push(q.postDataJSON());});
 await page.addInitScript(({token,profile}:{token:string;profile:string})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile);},info);
 const read=async()=>{const r=await page.request.get(info.api+'/api/v1/wardrobe/garments',{headers:{Authorization:'Bearer '+info.token,'X-Wardrobe-Profile-Id':info.profile}});expect(r.status()).toBe(200);return r.json();};
 const fixture=JSON.parse(fs.readFileSync(path.join(path.dirname(file!),'FIXTURE.json'),'utf8'));
 const before=await read();const garment=before.find((g:{id:string})=>g.id===fixture.garment_id);expect(garment).toBeTruthy();
 await page.goto(info.site+'/wardrobe');
 const card=page.locator(`[data-garment-id="${garment.id}"]`);await card.getByRole('button',{name:'Edit',exact:true}).click();
 const form=page.getByRole('dialog',{name:'Edit garment',exact:true}).getByRole('form',{name:'Edit '+garment.name,exact:true});await expect(form).toBeVisible();
 await expect(form.getByText('More garment details (optional)',{exact:true})).toBeVisible();
 await expect(form.getByLabel('Neckline value',{exact:true})).not.toBeVisible();
 await expect(form.getByLabel('Colour temperature value',{exact:true})).not.toBeVisible();
 await expect(form.getByRole('checkbox')).toHaveCount(0);
 await expect(card.getByRole('button',{name:'I reviewed the current style',exact:true})).toHaveCount(0);
 await form.getByLabel('Confirmed colour family',{exact:true}).selectOption('grey');
 await form.getByLabel('Style value 2',{exact:true}).selectOption('casual');await form.screenshot({path:path.join(path.dirname(file!),'EDIT_FORM.private.png')});
 const saved=page.waitForResponse(r=>r.request().method()==='PATCH'&&new URL(r.url()).pathname.endsWith('/garments/'+garment.id));
 await form.getByRole('button',{name:'Save changes',exact:true}).click();expect((await saved).status()).toBe(200);
 await expect(page.getByText('Garment updated.',{exact:true})).toBeVisible();
 let after=(await read()).find((g:{id:string})=>g.id===garment.id);
 expect(after.colour_family_confirmation.family).toBe('grey');expect(after.primary_colour).toBe(garment.primary_colour);
 expect(after.attributes.color_palette).toEqual(garment.attributes.color_palette);
 expect(after.description.source_qualified.style).toBe(true);expect(after.description.evidence.fields.style.canonical_values.sort()).toEqual(['casual','sporty']);
 expect(patches).toHaveLength(1);expect((patches[0] as Record<string,unknown>).style_confirmation).toBeUndefined();
 await card.getByRole('button',{name:'Edit',exact:true}).click();await expect(form.getByLabel('Confirmed colour family',{exact:true})).toHaveValue('grey');
 await form.getByText('More garment details (optional)',{exact:true}).click();
 await expect(form.getByLabel('Secondary colour value',{exact:true})).toHaveCount(0); // Exact colours use the retained image picker.
 await expect(form.getByLabel('Colour temperature value',{exact:true})).toBeVisible();
 await expect(form.getByLabel('Neckline value',{exact:true})).toHaveCount(0); // A bottom has no neckline.
 await form.getByRole('button',{name:'Keep colour family Unknown',exact:true}).click();
 const cleared=page.waitForResponse(r=>r.request().method()==='PATCH'&&new URL(r.url()).pathname.endsWith('/garments/'+garment.id));
 await form.getByRole('button',{name:'Save changes',exact:true}).click();expect((await cleared).status()).toBe(200);
 after=(await read()).find((g:{id:string})=>g.id===garment.id);expect(after.colour_family_confirmation.state).toBe('Unknown');expect(after.primary_colour).toBe(garment.primary_colour);
 await page.screenshot({path:path.join(path.dirname(file!),'WARDROBE.private.png'),fullPage:true});expect(errors).toEqual([]);
 expect(patches).toHaveLength(2);
 // Normal Add Garment flow, using the harness's authored segmentation and crop.
 await page.goto(info.site+'/extract');await expect(page.getByTestId('wearer-category-guidance')).toContainText('wearer policy permits');await expect(page.getByRole('region',{name:'Wardrobe capacity'})).toContainText('spaces left');await page.getByLabel('Wardrobe image',{exact:true}).setInputFiles(path.join(path.dirname(file!),'CONTROL.jpg'));
 await expect(page).toHaveURL(/\/extract\/results\?job=/);
 const candidate=page.getByRole('article',{name:'Candidate short_sleeve_top',exact:true});await expect(candidate).toBeVisible();
 await candidate.getByText('Edit details and review image',{exact:true}).click();
 await candidate.getByLabel('Confirmed colour family',{exact:true}).selectOption('black');
 await candidate.getByLabel('Style value 1',{exact:true}).selectOption('sporty');await candidate.getByLabel('Style value 2',{exact:true}).selectOption('casual');
 const accepted=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/review'));
 await candidate.getByRole('button',{name:'Accept candidate',exact:true}).click();expect((await accepted).status()).toBe(200);
 await expect(candidate.getByRole('status')).toContainText('accepted');
 const committed=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/confirm'));
 await page.getByRole('button',{name:'Save selected garments',exact:true}).click();expect((await committed).status()).toBe(201);
 await expect(page).toHaveURL(/\/wardrobe$/);
 const final=await read();expect(final.length).toBe(before.length+1);
 const added=final.find((g:{id:string})=>!before.some((b:{id:string})=>b.id===g.id));
 expect(added.colour_family_confirmation.family).toBe('black');expect(added.primary_colour).toBe('#ff0000');
 expect(added.description.source_qualified.style).toBe(true);expect(added.description.evidence.fields.style.canonical_values.sort()).toEqual(['casual','sporty']);
 expect(added.attributes["owner_colour_family_v1"].processing_item_id).toBeTruthy();
 await expect(page.locator(`[data-garment-id="${added.id}"]`)).toBeVisible();await expect(page.getByTestId('wearer-category-guidance')).not.toContainText('Checking');await page.screenshot({path:path.join(path.dirname(file!),'ADDED.private.png'),fullPage:true});expect(errors).toEqual([]);
});
