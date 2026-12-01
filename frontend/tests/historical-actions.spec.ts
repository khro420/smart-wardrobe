import { test, expect, type Page } from "@playwright/test";

// All data/state reviews in these tests are synthetic API fixtures.
type Options = { eligible?: boolean; outerwear?: boolean; saved?: boolean; stateFailures?: number; saveFailures?: number; conflict?: boolean; prepareFailure?: boolean; phase?: string };
async function fixtures(page: Page, options: Options = {}) {
  const calls: { path: string; method: string; body: Record<string,string> | null }[] = [];
  let saved = options.saved ?? false, stateFailures = options.stateFailures ?? 0, saveFailures = options.saveFailures ?? 0;
  let phase = options.phase ?? "queued";
  await page.addInitScript(() => {if(!sessionStorage.getItem("test-history-session-seeded")){sessionStorage.setItem("smart_wardrobe_access_token","owner.9999999999.synthetic");sessionStorage.setItem("test-history-session-seeded","yes");}});
  await page.route("**/api/v1/**", async route => {
    const request = route.request(), url = new URL(request.url());
    const body = request.method() === "POST" ? request.postDataJSON() : null;
    calls.push({path:url.pathname,method:request.method(),body});
    const json = (value: unknown,status=200) => route.fulfill({status,json:value});
    if (url.pathname.endsWith("/account/profile")) return json({id:"disposable-history-owner",display_name:"History owner"});
    if (url.pathname.endsWith("/saved-outfit")) {
      if (stateFailures-- > 0) return json({detail:"Temporary status failure"},503);
      return json({saved,outfit_id:saved ? "independent-outfit" : null});
    }
    if (url.pathname.endsWith("/save-as-outfit")) {
      if (options.conflict) return json({detail:"This legacy recommendation was already saved. Open the existing Outfits collection."},409);
      if (saveFailures-- > 0) return json({detail:"Garment is no longer confirmed and available."},409);
      saved = true;
      return json({id:"independent-outfit",name:"Recommended outfit",garment_ids:["original-garment"]},201);
    }
    if (url.pathname.includes("/chats/")) {
      const chatId = url.pathname.split("/").at(-1)!;
      return json({chat_id:chatId,request_text:`Original request ${chatId}`,read_only:true,structured_request:{style:"vintage"},recommendation:{
        id:`recommendation-${chatId}`,chat_id:chatId,status:options.conflict ? "saved" : "available",total_score:.7,
        score_metadata:{weights:[.7,0,.3]},provenance:{scoring_profile:"compatibility_deferred"},
        items:[{garment_id:"original-garment",garment_role:options.outerwear ? "outerwear" : "one_piece",item_order:1,
          name:"Original garment",category:options.outerwear ? "long_sleeve_outwear" : "vest_dress",preferred_media_id:null,
          currently_eligible:options.eligible !== false,snapshot_available:true}],
      }});
    }
    if (url.pathname.endsWith("/visualisations/person-images")) return json([{id:"person",media_id:"personal-media",display_name:"Private base image"}]);
    if (url.pathname.endsWith("/visualisations/prepare")) {
      if (options.prepareFailure) return json({detail:"Source is no longer confirmed and available."},409);
      return json({source_type:"recommendation",source_id:body!.recommendation_id,category:"overall",categories:["overall"],capture_guidance:"Synthetic preparation",items:[{garment_id:"original-garment",source_media_id:"garment-media",name:"Original garment",category:"vest_dress",role:"one_piece",item_order:1}]});
    }
    if (url.pathname.endsWith("/visualisations") && body) return json({id:"visual",status:"queued"},202);
    if (url.pathname.endsWith("/visualisations/visual/cancel")) { phase = "cancelled"; return route.fulfill({status:204}); }
    if (url.pathname.endsWith("/visualisations/visual")) return json({id:"visual",status:phase,source_type:"recommendation",recommendation_id:"recommendation-first",person_image_id:"person",
      output_media_id:phase === "completed" ? "output" : null,progress_percent:phase === "completed" ? 100 : 10,progress_current:0,progress_total:1,
      error_message:phase === "failed" ? "Synthetic inference failure" : null,is_development_fallback:true,notice:"Synthetic fixture only",items:[{garment_id:"original-garment"}],configuration:{},metrics:{}});
    if (url.pathname.includes("/media/")) return route.fulfill({contentType:"image/png",body:Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aZ1kAAAAASUVORK5CYII=","base64")});
    if (url.pathname.endsWith("/wardrobe/outfits")) return json([]);
    if (url.pathname.endsWith("/capabilities")) return json({homepage_enabled:true,assistant_enabled:true});
    return json({detail:"Unavailable synthetic resource"},404);
  });
  return calls;
}

// History is now a read-only view; actions remain on the normal Assistant.
for (const options of [{},{saved:true},{eligible:false},{outerwear:true},{conflict:true}]) {
 test(`historical snapshots remain readable without action requests ${JSON.stringify(options)}`,async({page})=>{
  const calls=await fixtures(page,options);await page.goto('/history/first');
  await expect(page.getByTestId('recommendation-result')).toBeVisible();
  await expect(page.getByText('Original request first',{exact:true})).toBeVisible();
  await expect(page.getByRole('button',{name:/Save as outfit|Like this outfit|Dislike this outfit|Suggest another outfit/})).toHaveCount(0);
  await expect(page.getByRole('link',{name:'Visualise outfit',exact:true})).toHaveCount(0);
  expect(calls.filter(c=>c.method!=='GET')).toEqual([]);
  expect(calls.filter(c=>c.path.endsWith('/saved-outfit')||c.path.endsWith('/feedback'))).toEqual([]);
 });
}

test('history authentication expiry returns to login and does not trigger generation',async({page})=>{
 const calls=await fixtures(page);await page.route('**/api/v1/chats/first',route=>route.fulfill({status:401,json:{detail:'Expired'}}));
 await page.goto('/history/first');await expect(page).toHaveURL(/\/auth$/);await expect(page.getByRole('heading',{name:'Sign in',exact:true})).toBeVisible();
 expect(calls.filter(c=>c.method!=='GET')).toEqual([]);
});

test('a late response cannot replace the newly opened history record',async({page})=>{
 await fixtures(page);let release!:()=>void;const held=new Promise<void>(resolve=>{release=resolve;});
 await page.route('**/api/v1/chats/first',async route=>{await held;await route.fallback();});
  await page.goto('/history/first');await expect(page.getByText(/Loading saved outfit/)).toBeVisible();
 await page.goto('/history/second');release();await expect(page.getByText('Original request second',{exact:true})).toBeVisible();
 await expect(page.getByText('Original request first',{exact:true})).toHaveCount(0);
});
