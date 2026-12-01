/** Actual Next.js pages; retained rendering data and HTTP doubles only.
 * No model execution, live credentials or live database writes. */
import {test,expect,type Page} from "@playwright/test";
import {readFileSync,writeFileSync} from "node:fs";
import path from "node:path";
import {assessmentCopy,conciseNotice} from "../lib/recommendation-presentation";

const site="http://localhost:3000";
const evidence=process.env.SMART_WARDROBE_FINAL_UI_EVIDENCE!;
test.skip(!evidence,"Requires an explicitly prepared private UI evidence namespace.");
const retained=evidence?JSON.parse(readFileSync(path.join(evidence,"RETAINED_RENDERING.private.json"),"utf8")):{results:[]};
const record=retained.results[0];
const profile=record?.intended_wearer.profile_id??"";
async function setup(page:Page,{refuse=false,busyRating=false}:{refuse?:boolean;busyRating?:boolean}={}) {
 let rating:string|null=null,saved=false,candidateReads=0;const posts:Record<string,unknown>[]=[];
 let release:()=>void=()=>{};const gate=new Promise<void>(resolve=>{release=resolve;});
 await page.addInitScript(id=>{sessionStorage.setItem("smart_wardrobe_access_token","ui-only-intercepted-token");sessionStorage.setItem("smart_wardrobe_profile_id",id);},profile);
 await page.route("**/api/v1/**",async route=>{
  const req=route.request(),url=new URL(req.url()),p=url.pathname;let data:unknown={};let status=200;
  if(p.endsWith("/account/profile"))data={id:"disposable-ui-owner",display_name:"UI owner"};
  else if(p.includes("/candidate/capabilities")){candidateReads++;data={enabled:true,interpreter:"isolated-research"};}
  else if(p.includes("/wardrobe-profiles")&&p.endsWith("/category-eligibility"))data={version:"wearer-category-capabilities-1.0.0",enabled:false,configured:true,profile_id:profile,allowed_categories:record.items.map((i:{category:string})=>i.category)};
  else if(p.endsWith("/wardrobe-profiles"))data=[{id:profile,name:"My wardrobe",is_default:true,status:"active"}];
  else if(p.endsWith("/activity"))data={jobs:[]};
  else if(p.endsWith("/recommendations/capabilities"))data={assistant_enabled:true,wearer_identity:{version:"assistant-wearer-intent-1.0.0"},registered_wardrobe:{enabled:true,profile:"registered_wardrobe_quality_v1"}};
  else if(p.endsWith("/recommendations")&&req.method()==="POST"){
   posts.push(req.postDataJSON());
   if(refuse)data={outcome:"InsufficientEvidence",complete:true,context_reason:"required_garment_description_unknown"};
   else data={outcome:"Selected",complete:true,recommendation:record};
  }
  else if(p.endsWith("/feedback")){
   if(req.method()==="PUT"){if(busyRating)await gate;const v=req.postDataJSON().verdict;rating=v==="clear"?null:v;}
   data={verdict:rating,scope:"exact_complete_outfit",recommendation_id:record.id,wearer_profile_id:profile};
  }
  else if(p.endsWith("/saved-outfit"))data={saved,outfit_id:saved?"disposable-outfit":null};
  else if(p.endsWith("/save-as-outfit")){saved=true;data={outfit_id:"disposable-outfit",saved:true};}
  else if(p.includes("/chats/"))data={recommendation:record};
  else if(p.includes("/media/")){await route.fulfill({contentType:"image/png",body:Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y9Zl1sAAAAASUVORK5CYII=","base64")});return;}
  else {status=404;data={detail:"Unexpected UI test request"};}
  await route.fulfill({status,contentType:"application/json",body:JSON.stringify(data)});
 });
 return {posts,release,candidateReads:()=>candidateReads};
}
async function submit(page:Page){await page.getByLabel("What would you like to wear?",{exact:true}).fill(record.request_text);await page.getByRole("button",{name:"Suggest an outfit",exact:true}).click();await expect(page.getByTestId("recommendation-result")).toBeVisible();}

test("outfit-first actions, selected ratings, saving state and request editing",async({page})=>{
 const state=await setup(page,{busyRating:true});await page.goto(site+"/assistant");await submit(page);
 const card=page.getByTestId("recommendation-result"),detail=card.getByLabel("Selection details and limitations");
 await expect(detail).not.toHaveAttribute("open","");await expect(card.getByRole("region",{name:"Fashion compatibility v2"})).not.toBeVisible();
 const image=await card.locator("img").first().boundingBox(),why=await card.getByRole("region",{name:"Why this outfit"}).boundingBox();expect(image!.y).toBeLessThan(why!.y);
 const actions=card.getByLabel("Outfit actions");await expect(actions.getByRole("button",{name:"Suggest another outfit"})).toBeVisible();
 await expect(actions.getByRole("link",{name:"Visualise outfit"})).toHaveAttribute("href",`/try-on?recommendation=${record.id}`);
 await actions.getByRole("button",{name:"Save as outfit"}).click();await expect(actions.getByRole("button",{name:"Saved as outfit"})).toBeDisabled();
 const like=card.getByRole("button",{name:"Like this outfit",exact:true}),dislike=card.getByRole("button",{name:"Dislike this outfit",exact:true});
 await like.click();await expect(card.getByText("Saving your outfit rating…",{exact:true})).toBeVisible();await expect(dislike).toBeDisabled();state.release();
 await expect(card.getByText("Liked outfit saved.",{exact:true})).toBeVisible();await expect(like).toHaveAttribute("aria-pressed","true");await expect(like).toHaveClass(/bg-emerald-100/);
 await dislike.click();await expect(card.getByText("Disliked outfit saved.",{exact:true})).toBeVisible();await expect(dislike).toHaveClass(/bg-rose-100/);await expect(like).toHaveAttribute("aria-pressed","false");
 await card.getByRole("button",{name:"Clear feedback"}).click();await expect(card.getByText("Outfit rating cleared.",{exact:true})).toBeVisible();await expect(like).toHaveAttribute("aria-pressed","false");
 await actions.getByRole("button",{name:"Suggest another outfit"}).click();await expect.poll(()=>state.posts.length).toBe(2);expect(state.posts[1].refinement).toEqual(record.registered_continuation.next_action.refinement);
 await card.getByText("Selection details & limitations",{exact:true}).click();await expect(card.getByRole("region",{name:"Fashion compatibility v2"})).toBeVisible();
 await actions.getByRole("button",{name:"Edit this request"}).click();await expect(page.getByLabel("What would you like to wear?",{exact:true})).toHaveValue(record.request_text);await expect(card).toHaveCount(0);
 expect(state.candidateReads()).toBe(0);
});

test("missing evidence is actionable and never triggers automatic retries",async({page})=>{
 const state=await setup(page,{refuse:true});await page.goto(site+"/assistant");await submitFailure();
 async function submitFailure(){await page.getByLabel("What would you like to wear?",{exact:true}).fill(record.request_text);await page.getByRole("button",{name:"Suggest an outfit",exact:true}).click();}
 await expect(page.getByRole("region",{name:"Recommendation outcome"}).getByRole("alert")).toContainText("Some clothing details are missing or need checking.");await expect(page.getByRole("link",{name:"Open wardrobe",exact:true})).toBeVisible();
 await expect(page.getByTestId("recommendation-result")).toHaveCount(0);expect(state.posts.length).toBe(1);await page.getByRole("button",{name:"Edit this request"}).click();await expect(page.getByLabel("What would you like to wear?",{exact:true})).toHaveValue(record.request_text);
});

test("candidate access requires explicit development selection and keeps consumer access clean",async({page})=>{
 const state=await setup(page);await page.goto(site+"/assistant");await expect(page.getByLabel("What would you like to wear?",{exact:true})).toBeVisible();expect(state.candidateReads()).toBe(0);
 await page.goto(site+"/assistant?development=recommender");await expect(page.getByText("Try the candidate recommender (development)",{exact:true})).toBeVisible();expect(state.candidateReads()).toBeGreaterThan(0);
 await page.goto(site+"/assistant");await expect(page.getByText("Try the candidate recommender (development)",{exact:true})).toHaveCount(0);
});

test("extension root attributes no longer cause hydration noise; descendant diagnostics remain enabled",async({page})=>{
 await setup(page);const errors:string[]=[];page.on("console",m=>{if(m.type()==="error")errors.push(m.text());});page.on("pageerror",e=>errors.push(e.message));
 await page.addInitScript(()=>{const inject=()=>{if(!document.body)return;document.body.setAttribute('data-new-gr-c-s-check-loaded','test-extension');document.body.setAttribute('data-gr-ext-installed','');observer.disconnect();};const observer=new MutationObserver(inject);observer.observe(document,{childList:true,subtree:true});inject();});
 await page.goto(site+"/assistant");await expect(page.getByLabel("What would you like to wear?",{exact:true})).toBeVisible();expect(errors.filter(e=>/hydrat|didn.t match/i.test(e))).toEqual([]);
 await expect(page.locator("nextjs-portal").locator("button[aria-label='Open Next.js Dev Tools']")).toHaveCount(0);
 errors.length=0;
 await page.addInitScript(()=>{const inject=()=>{const main=document.querySelector('main');if(!main)return;main.setAttribute('data-ui-negative-control','injected');observer.disconnect();};const observer=new MutationObserver(inject);observer.observe(document,{childList:true,subtree:true});inject();});
 await page.goto(site+"/assistant");await expect.poll(()=>errors.some(e=>/hydrat|didn.t match/i.test(e))).toBe(true);
 writeFileSync(path.join(evidence,"HYDRATION_CONTROL.json"),JSON.stringify({root_extension_warning:false,descendant_negative_control_detected:true},null,2));
});

test("presentation preserves compromise, missing evidence and unfamiliar decisions",()=>{
 const base=record.registered_wardrobe_display.decision.evidence_assessment;
 expect(assessmentCopy({...base,kind:"available_style_compromise",target:"smart casual"})?.text).toContain("compromise");
 expect(assessmentCopy({...base,kind:"required_evidence_missing"})?.text).toContain("Review the missing details");
 expect(assessmentCopy({...base,kind:"future-version-kind"})?.text).toBe(base.explanation);
 expect(conciseNotice("A condition is unsupported. Nothing was dropped.")).toBe("A condition is unsupported.");
});

test("textbox leads concise clickable ideas without submitting or exposing technical settings",async({page})=>{
 const state=await setup(page);await page.goto(site+"/assistant");
 const textbox=page.getByLabel("What would you like to wear?",{exact:true});
 await expect(textbox).toBeVisible();
 const inputBox=await textbox.boundingBox(),ideaBox=await page.getByLabel("Request ideas").boundingBox();expect(inputBox!.y).toBeLessThan(ideaBox!.y);
 await page.getByRole("button",{name:"Anything from my wardrobe",exact:true}).click();await expect(textbox).toHaveValue("Suggest anything");await expect(textbox).toBeFocused();expect(state.posts).toHaveLength(0);
 await page.getByRole("button",{name:"Black trousers",exact:true}).click();await expect(textbox).toHaveValue("I need black trousers.");expect(state.posts).toHaveLength(0);
 await expect(page.getByLabel("Optional clothing settings")).not.toHaveAttribute("open","");
 expect(await page.locator('body').innerText()).not.toMatch(/\bP1\b|\bC1\b|Grammar 1\.9/);
});

test("unrated outfits remain neutral across a delayed saved-like response and binding mismatches",async({page})=>{
 await setup(page);
 const first=structuredClone(record),second=structuredClone(record);second.id="02d096f4-4cee-4c3d-92a4-a4a999999999";second.chat_id=second.id;
 second.items[0].garment_id="distinct-synthetic-identity-control";
 let selected=first,release:()=>void=()=>{},writes=0;const delayed=new Promise<void>(r=>{release=r;});
 await page.route("**/api/v1/recommendations?*",async route=>{await route.fulfill({status:201,json:{outcome:"Selected",complete:true,recommendation:selected}});});
 await page.route("**/api/v1/recommendations/*/feedback*",async route=>{
  const id=new URL(route.request().url()).pathname.split('/').at(-2)!;
  if(route.request().method()==='PUT')writes++;
  if(id===first.id)await delayed;
  await route.fulfill({json:{verdict:id===first.id?'like':null,scope:'exact_complete_outfit',recommendation_id:id,wearer_profile_id:profile}});
 });
 await page.goto(site+"/assistant");await submit(page);await expect(page.getByRole('button',{name:'Like this outfit',exact:true})).toBeDisabled();
 await page.getByRole('button',{name:'New Chat',exact:true}).click();selected=second;await submit(page);
 const like=page.getByRole('button',{name:'Like this outfit',exact:true});await expect(like).toBeEnabled();await expect(like).toHaveAttribute('aria-pressed','false');await expect(page.getByText('No outfit rating saved.',{exact:true})).toBeVisible();
 release();await expect(like).toHaveAttribute('aria-pressed','false');expect(writes).toBe(0);
 // A saved rating belonging to another record/wearer must never be shown.
 await page.route("**/api/v1/recommendations/*/feedback*",async route=>{await route.fulfill({json:{verdict:'like',scope:'exact_complete_outfit',recommendation_id:first.id,wearer_profile_id:'foreign'}});});
 await page.getByRole('button',{name:'New Chat',exact:true}).click();await submit(page);
 await expect(page.getByText('Could not check your current rating. No preference was changed.',{exact:true})).toBeVisible();await expect(like).toHaveAttribute('aria-pressed','false');await expect(like).toBeDisabled();expect(writes).toBe(0);
 await page.unrouteAll({behavior:'wait'});
});

test("general requests through actual disposable authenticated routes keep unrated combinations neutral",async({page})=>{
 test.skip(!process.env.SMART_WARDROBE_POLISH_ORIGIN,"Requires explicitly isolated backend with model execution fenced.");
 test.setTimeout(120000);
 const auth=JSON.parse(readFileSync(process.env.SMART_WARDROBE_POLISH_AUTH!,"utf8"));
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(({token,profile_id})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile_id);},auth);
 await page.route('**/api/v1/**',async route=>{const u=new URL(route.request().url());const response=await route.fetch({url:process.env.SMART_WARDROBE_POLISH_ORIGIN+u.pathname+u.search});await route.fulfill({response});});
 await page.goto(site+'/assistant');
 for(const raw of ['Suggest anything','Recommend something','Please choose something']){
  await page.getByLabel('What would you like to wear?',{exact:true}).fill(raw);
  const wait=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
  await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();
  const response=await wait;expect([200,201]).toContain(response.status());const data=await response.json();expect(data.outcome).toBe('Selected');
  expect(data.recommendation.provenance.registered_wardrobe_selection.version).toBe('registered-wardrobe-quality-1.2.1');
  const card=page.getByTestId('recommendation-result');await expect(card).toBeVisible();await expect(card.getByRole('button',{name:'Like this outfit',exact:true})).toBeEnabled({timeout:30000});
  await expect(card.getByText('No outfit rating saved.',{exact:true})).toBeVisible();await expect(card.getByRole('button',{name:'Like this outfit',exact:true})).toHaveAttribute('aria-pressed','false');
  if(raw==='Suggest anything'){await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:path.join(evidence,'general-request-desktop.private.png'),fullPage:true});}
  await page.getByRole('button',{name:'New Chat',exact:true}).click();
 }
 expect(errors).toEqual([]);await page.unrouteAll({behavior:'wait'});
});
