/** Real login, revocation, garment selection and persistence in a disposable
 * registered wardrobe. No models, language interpretation or extraction. */
import {test,expect,type Page} from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
const infoPath=process.env.SMART_WARDROBE_HOME_FIXTURE;
const info=infoPath?JSON.parse(fs.readFileSync(infoPath,"utf8")):null;
const api=info?`http://127.0.0.1:${info.port}`:"";
test.skip(!info,"Requires an explicitly supplied disposable backend; never uses live data.");
const inFlight=new WeakMap<Page,number>();
test.afterEach(async({page})=>{await expect.poll(()=>inFlight.get(page)??0).toBe(0);await page.unrouteAll({behavior:'wait'});});

async function transport(page:Page){
 const calls=Object.assign([] as {path:string;method:string}[],{profileFailure:false,logoutFailure:false});
 await page.route('**/api/v1/**',async route=>{
  const request=route.request(),u=new URL(request.url());calls.push({path:u.pathname,method:request.method()});
  inFlight.set(page,(inFlight.get(page)??0)+1);
  try{
   if(u.pathname==='/api/v1/account/profile'&&calls.profileFailure){await route.fulfill({status:503,json:{detail:'Unavailable'}});return;}
   if(u.pathname==='/api/v1/account/logout'&&calls.logoutFailure){await route.fulfill({status:503,json:{detail:'Unavailable'}});return;}
   const response=await route.fetch({url:api+u.pathname+u.search});await route.fulfill({response});
  }catch(error){
   // A session failure unmounts protected images and aborts their fetches.
   // Do not mistake that verified browser cancellation for an API failure.
   if(request.failure()?.errorText==='net::ERR_ABORTED')return;
   throw error;
  }finally{inFlight.set(page,(inFlight.get(page)??1)-1);}
 });
 return calls;
}
async function login(page:Page){
 await page.goto('/');await expect(page).toHaveURL(/\/auth$/);
 const form=page.locator('form');await form.getByLabel('Email',{exact:true}).fill('homepage-browser@smartwardrobe.local');
 await form.getByLabel('Password',{exact:true}).fill('Disposable-Home-Only-2026!');await form.getByRole('button',{name:'Sign in',exact:true}).click();
 await expect(page).toHaveURL(/\/$/);await expect(page.getByRole('heading',{name:'Review. Save. Visualise.'})).toBeVisible();
 await page.getByLabel('Select active wardrobe profile').selectOption(info.profile_id);
 await expect(page.getByTestId('recommendation-result')).toBeVisible();
}

test('unauthenticated root and protected deep links show login without private requests',async({page})=>{
 const calls=await transport(page);
 for(const path of ['/','/assistant','/outfit-review','/history','/wardrobe','/try-on/history','/profile']){
  await page.goto(path);await expect(page).toHaveURL(/\/auth$/);await expect(page.getByRole('heading',{name:'Sign in',exact:true})).toBeVisible();
  await expect(page.getByTestId('recommendation-result')).toHaveCount(0);
 }
 expect([...calls]).toEqual([]);
});

test('refresh, navigation, browser Back and Forward create new nonrepeating eligible draws',async({page})=>{
 const calls=await transport(page),results:{id:string;key:string;items:string[]}[]=[];
 page.on('response',async response=>{
  if(new URL(response.url()).pathname==='/api/v1/recommendations/homepage'&&response.ok()){
   const d=await response.json();if(d.status==='Selected')results.push({id:d.recommendation.id,key:response.request().postDataJSON().submission_key,items:d.recommendation.items.map((x:{garment_id:string})=>x.garment_id)});
  }
 });
 await login(page);await expect.poll(()=>results.length).toBeGreaterThan(0);
 const next=async(action:()=>Promise<unknown>)=>{
  const count=results.length,previous=results.at(-1)!;await action();
  await expect.poll(()=>results.length).toBe(count+1);await expect(page.getByTestId('recommendation-result')).toBeVisible();
  const now=results.at(-1)!;expect(now.key).not.toBe(previous.key);expect(now.id).not.toBe(previous.id);expect(now.items).not.toEqual(previous.items);
 };
 await next(()=>page.reload());await next(()=>page.reload());
 await page.getByRole('navigation',{name:'Primary navigation'}).getByRole('link',{name:'Recommendation history',exact:true}).click();await expect(page).toHaveURL(/\/history$/);
 await next(()=>page.getByRole('navigation',{name:'Primary navigation'}).getByRole('link',{name:'Home',exact:true}).click());
 await page.getByRole('navigation',{name:'Primary navigation'}).getByRole('link',{name:'Recommendation history',exact:true}).click();await expect(page).toHaveURL(/\/history$/);
 await next(()=>page.goBack());await page.goForward();await expect(page).toHaveURL(/\/history$/);await next(()=>page.goBack());
 expect(calls.filter(c=>c.method==='POST'&&c.path==='/api/v1/recommendations')).toEqual([]);
 expect(new Set(results.map(x=>x.key)).size).toBe(results.length);
});

test('valid session goes Home from login; logout revokes token and Back cannot reopen protected content',async({page})=>{
 await transport(page);await login(page);const token=await page.evaluate(()=>sessionStorage.getItem('smart_wardrobe_access_token'));
 await page.goto('/auth');await expect(page).toHaveURL(/\/$/);await expect(page.getByTestId('recommendation-result')).toBeVisible();
 await page.getByRole('button',{name:'Sign out',exact:true}).click();await expect(page).toHaveURL(/\/auth$/);
 expect(await page.evaluate(()=>sessionStorage.getItem('smart_wardrobe_access_token'))).toBeNull();
 expect((await page.request.get(api+'/api/v1/account/profile',{headers:{Authorization:`Bearer ${token}`}})).status()).toBe(401);
 await page.goBack();await expect(page).toHaveURL(/\/auth$/);await expect(page.getByTestId('recommendation-result')).toHaveCount(0);
});

test('expired or invalid credentials redirect consistently and never start a Home draw',async({page})=>{
 const calls=await transport(page);
 await page.addInitScript(()=>{if(!sessionStorage.getItem('test-seeded-token')){sessionStorage.setItem('smart_wardrobe_access_token','invalid-expired-test-token');sessionStorage.setItem('test-seeded-token','yes');}});
 await page.goto('/');await expect(page).toHaveURL(/\/auth$/);await expect(page.getByRole('heading',{name:'Sign in',exact:true})).toBeVisible();
 expect(calls.some(c=>c.path.endsWith('/homepage'))).toBe(false);
});

test('a correctly signed expired bearer is refused before protected content mounts',async({page})=>{
 const calls=await transport(page);
 const expired=JSON.parse(fs.readFileSync(path.join(path.dirname(infoPath!), 'expired.private.json'),'utf8')).access_token;
 await page.addInitScript(token=>{if(!sessionStorage.getItem('test-seeded-token')){sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('test-seeded-token','yes');}},expired);
 await page.goto('/assistant');await expect(page).toHaveURL(/\/auth$/);
 await expect(page.getByRole('heading',{name:'Sign in',exact:true})).toBeVisible();
 expect(calls.filter(c=>c.method==='POST')).toEqual([]);
});

test('a protected API 401 ends a revoked session without waiting for navigation',async({page})=>{
 await transport(page);await login(page);
 await page.getByRole('navigation',{name:'Primary navigation'}).getByRole('link',{name:'Recommendation history',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Recommendation history'})).toBeVisible();
 await expect(page.locator('[aria-label="Saved recommendations"] > a')).toHaveCount(12);
 await expect.poll(()=>inFlight.get(page)??0).toBe(0);
 await page.getByLabel('Search your requests').fill('wedding');
 const token=await page.evaluate(()=>sessionStorage.getItem('smart_wardrobe_access_token'));
 expect((await page.request.post(api+'/api/v1/account/logout',{headers:{Authorization:`Bearer ${token}`}})).status()).toBe(204);
 await page.getByRole('button',{name:'Search',exact:true}).click();
 await expect(page).toHaveURL(/\/auth$/);expect(await page.evaluate(()=>sessionStorage.getItem('smart_wardrobe_access_token'))).toBeNull();
});

test('server-revoked session closes an already open protected page',async({page})=>{
 await transport(page);await login(page);await page.getByRole('navigation',{name:'Primary navigation'}).getByRole('link',{name:'Recommendation history',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Recommendation history'})).toBeVisible();
 const token=await page.evaluate(()=>sessionStorage.getItem('smart_wardrobe_access_token'));
 expect((await page.request.post(api+'/api/v1/account/logout',{headers:{Authorization:`Bearer ${token}`}})).status()).toBe(204);
 await page.evaluate(()=>window.dispatchEvent(new Event('focus')));await expect(page).toHaveURL(/\/auth$/);
 await expect(page.getByRole('heading',{name:'Recommendation history'})).toHaveCount(0);
});

test('monitor/network failure preserves the session and retry verifies it without unsafe content',async({page})=>{
 const calls=await transport(page);await login(page);const token=await page.evaluate(()=>sessionStorage.getItem('smart_wardrobe_access_token'));
 calls.profileFailure=true;
 await page.goto('/history');await expect(page.locator('main [role="alert"]')).toContainText('Could not verify your session');
 expect(await page.evaluate(()=>sessionStorage.getItem('smart_wardrobe_access_token'))).toBe(token);
 await expect(page.getByRole('heading',{name:'Recommendation history'})).toHaveCount(0);
 calls.profileFailure=false;await page.getByRole('button',{name:'Try again',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Recommendation history'})).toBeVisible();
});

test('failed logout keeps the valid session; explicit retry completes revocation',async({page})=>{
 const calls=await transport(page);await login(page);const token=await page.evaluate(()=>sessionStorage.getItem('smart_wardrobe_access_token'));
 calls.logoutFailure=true;
 await page.getByRole('button',{name:'Sign out',exact:true}).click();
 await expect(page.getByText('Could not sign out. Your session was kept. Use Retry sign out to try again.',{exact:true})).toBeVisible();
 expect(await page.evaluate(()=>sessionStorage.getItem('smart_wardrobe_access_token'))).toBe(token);
 await expect(page.getByTestId('recommendation-result')).toBeVisible();
 calls.logoutFailure=false;await page.getByRole('button',{name:'Retry sign out',exact:true}).click();
 await expect(page).toHaveURL(/\/auth$/);
});
