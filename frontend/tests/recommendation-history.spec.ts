/** Actual Next UI and authenticated real API, against a private disposable copy.
 * The supplied server blocks model loading and candidate generation.
 */
import {test,expect,type Page} from "@playwright/test";
import fs from "node:fs";
const fixture=process.env.SMART_WARDROBE_HISTORY_FIXTURE;
const api=process.env.SMART_WARDROBE_HISTORY_TEST_API;
const site=process.env.SMART_WARDROBE_HISTORY_SITE??"http://127.0.0.1:3000";
type Fixture={profile_id:string;latest_id:string;total:number;examples:{id:string;request_text:string;version?:string}[]};
const data:Fixture|undefined=fixture?JSON.parse(fs.readFileSync(fixture,"utf8")):undefined;
test.skip(!data||!api,"Requires the explicitly supplied disposable history fixture/API; never uses live credentials.");

async function setup(page:Page){
 const response=await page.request.post(api+"/api/v1/account/login",{data:{email:"history-browser@smartwardrobe.local",password:"Disposable-History-Only-2026!"}});
 expect(response.status()).toBe(200);const auth=await response.json();const calls:{path:string;method:string}[]=[];
 await page.addInitScript(({token,profile})=>{
  sessionStorage.setItem("smart_wardrobe_access_token",token);sessionStorage.setItem("smart_wardrobe_profile_id",profile);
  const p=token.split('.');sessionStorage.setItem(`smart_wardrobe_wearer_selection:v2:${p[1]}:${p[2]}:${p[3]}`,JSON.stringify({profileId:profile,deliberate:true}));
 },{token:auth.access_token,profile:data!.profile_id});
 await page.route("**/api/v1/**",async route=>{
  const r=route.request(),u=new URL(r.url());calls.push({path:u.pathname,method:r.method()});
  expect(r.method(),"Opening history must not send mutation/generation requests").toBe("GET");
  const actual=await route.fetch({url:api+u.pathname+u.search});await route.fulfill({response:actual});
 });
 return calls;
}

test("twelve image-first clickable cards, two columns and read-only latest detail",async({page})=>{
 const calls=await setup(page);await page.goto(site+"/history");
 const links=page.locator('[aria-label="Saved recommendations"] > a');
 await expect(links).toHaveCount(12);await expect(page.getByText(`Page 1 of ${Math.ceil(data!.total/12)}`,{exact:true})).toBeVisible();
 const first=await links.nth(0).boundingBox(),second=await links.nth(1).boundingBox();expect(first!.y).toBe(second!.y);expect(first!.x).toBeLessThan(second!.x);
 await expect(links.first().locator('img').first()).toBeVisible();
 await page.screenshot({path:process.env.SMART_WARDROBE_HISTORY_SCREENSHOT??"test-results/history-desktop.png",fullPage:true});
 await links.first().click();await expect(page.getByRole("heading",{name:"Your past recommendation"})).toBeVisible();
 await expect(page.getByTestId("recommendation-result")).toBeVisible();await expect(page.getByRole("button",{name:/Like this outfit|Dislike this outfit|Save as outfit|Suggest another outfit/})).toHaveCount(0);
 await expect(page.getByText("Continue this outfit",{exact:true})).toHaveCount(0);
 await expect(page.getByText("Saved request details",{exact:true}).locator('..')).not.toHaveAttribute('open','');
 expect(calls.filter(c=>c.path.includes('/feedback')||c.path.endsWith('/saved-outfit'))).toHaveLength(0);
});

test("all records are reachable in twelve-record pages, including beyond one hundred",async({page})=>{
 await setup(page);await page.goto(site+"/history");const seen=new Set<string>();
 const count=Math.ceil(data!.total/12);
 for(let n=0;n<count;n++){
  await expect(page.getByText(`Page ${n+1} of ${count}`,{exact:true})).toBeVisible();
  const links=page.locator('[aria-label="Saved recommendations"] > a');await expect(links).toHaveCount(Math.min(12,data!.total-n*12));
  for(const href of await links.evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href')!))){expect(seen.has(href)).toBe(false);seen.add(href);}
  if(n<count-1)await page.getByRole('button',{name:'Next',exact:true}).click();
 }
 expect(seen.size).toBe(data!.total);await expect(page.getByRole('button',{name:'Next',exact:true})).toBeDisabled();
 await page.getByRole('button',{name:'Previous',exact:true}).click();await expect(page.getByText(`Page ${count-1} of ${count}`,{exact:true})).toBeVisible();
});

test("search resets pagination and handles an empty result",async({page})=>{
 await setup(page);await page.goto(site+"/history");await page.getByRole('button',{name:'Next',exact:true}).click();
 await page.getByLabel('Search your requests').fill(data!.examples[0].request_text);await page.getByRole('button',{name:'Search',exact:true}).click();
 await expect(page.locator('[aria-label="Saved recommendations"] > a').first()).toContainText(data!.examples[0].request_text);
 await page.getByLabel('Search your requests').fill('zz-no-history-match-unique');await page.getByRole('button',{name:'Search',exact:true}).click();
 await expect(page.getByRole('heading',{name:'No matching requests'})).toBeVisible();await expect(page.getByRole('navigation',{name:'History pages'})).toHaveCount(0);
});

test("saved records from previous formats open without model calls or history actions",async({page})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));await setup(page);
 for(const example of data!.examples){
  await page.goto(site+"/history/"+example.id);await expect(page.getByTestId('recommendation-result')).toBeVisible();
  await expect(page.getByRole('heading',{name:'Your question'}).locator('..')).toContainText(example.request_text);
  await expect(page.locator('main [role="alert"]')).toHaveCount(0);await expect(page.getByText('Unavailable for current use',{exact:true})).toHaveCount(0);
 }
 expect(errors).toEqual([]);
});
