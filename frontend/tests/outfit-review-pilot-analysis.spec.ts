/** Real React, mocked HTTP only. Never requests live inference or data. */
import {test,expect,type Page} from "@playwright/test";
import {mkdtempSync,writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {createRequire} from "node:module";
import wire from "./fixtures/pilot-occasion-demo.json";
import rendering from "./fixtures/outfit-review-request-rendering.json";

let bundle:string,normalBundle:string,productionBundle:string;
test.beforeAll(async()=>{
  const root=path.resolve(__dirname,".."),temp=mkdtempSync(path.join(tmpdir(),"wardrobe-scan-ui-")),loader=path.join(temp,"loader.cjs"),entry=path.join(temp,"entry.tsx"),normalEntry=path.join(temp,"normal.tsx");
  writeFileSync(loader,`const ts=require(${JSON.stringify(require.resolve("typescript"))});module.exports=function(source){return ts.transpileModule(source,{compilerOptions:{jsx:ts.JsxEmit.ReactJSX,module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2020}}).outputText;};`);
  writeFileSync(entry,`import React from "react";import {createRoot} from "react-dom/client";import Pilot from ${JSON.stringify(path.join(root,"components/OutfitReviewPilot"))};createRoot(document.getElementById("app")!).render(<Pilot/>);`);
  writeFileSync(normalEntry,`import React from "react";import {createRoot} from "react-dom/client";import Review from ${JSON.stringify(path.join(root,"components/OutfitReview"))};import {draftKey,loadDraft} from ${JSON.stringify(path.join(root,"lib/outfit-review-draft"))};window.__draftTest={draftKey,loadDraft};createRoot(document.getElementById("app")!).render(<Review/>);`);
  const webpack=createRequire(path.join(root,"package.json"))("next/dist/compiled/webpack/webpack").webpack;
  await new Promise<void>((resolve,reject)=>webpack({mode:"development",devtool:false,entry:{pilot:entry,normal:normalEntry},output:{path:temp,filename:"[name].js"},resolve:{extensions:[".ts",".tsx",".js"],alias:{"@":root},modules:[path.join(root,"node_modules"),"node_modules"]},module:{rules:[{test:/\.tsx?$/,exclude:/node_modules/,use:loader}]},plugins:[new webpack.DefinePlugin({"process.env.NEXT_PUBLIC_API_URL":"undefined"})]},(e:Error|null,s:{hasErrors:()=>boolean;toString:()=>string})=>e||s.hasErrors()?reject(e??new Error(s.toString())):resolve()));
  bundle=path.join(temp,"pilot.js");normalBundle=path.join(temp,"normal.js");
  await new Promise<void>((resolve,reject)=>webpack({mode:"production",optimization:{minimize:false},devtool:false,entry:normalEntry,output:{path:temp,filename:"normal-production.js"},resolve:{extensions:[".ts",".tsx",".js"],alias:{"@":root},modules:[path.join(root,"node_modules"),"node_modules"]},module:{rules:[{test:/\.tsx?$/,exclude:/node_modules/,use:loader}]},plugins:[new webpack.DefinePlugin({"process.env.NEXT_PUBLIC_API_URL":"undefined"})]},(e:Error|null,s:{hasErrors:()=>boolean;toString:()=>string})=>e||s.hasErrors()?reject(e??new Error(s.toString())):resolve()));
  productionBundle=path.join(temp,"normal-production.js");
});

test("clothes extraction requires person review and imports corrected facts into existing feedback",async({page})=>{
  const calls=await mount(page,{extraction:true});await upload(page);
  await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeDisabled();
  await confirmRealPhoto(page);

  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByRole("heading",{name:"Detected clothes",exact:true})).toBeVisible();
  await expect(page.getByText("#000000 (60%)",{exact:true}).first()).toBeVisible();
  await expect(page.getByRole("button",{name:"Use checked clothes",exact:true})).toBeDisabled();
  await page.getByLabel("Check detected item 1",{exact:true}).selectOption("keep");
  await page.getByLabel("Check detected item 2",{exact:true}).selectOption("duplicate");
  await page.getByLabel("Check detected item 3",{exact:true}).selectOption("wrong_person");
  await page.getByRole("button",{name:"Use checked clothes",exact:true}).click();
  await expect(page.getByLabel("Garment student1-1 category",{exact:true})).toHaveValue("top");
  await expect(page.getByLabel("Garment student1-2 category",{exact:true})).toHaveCount(0);
  await expect(inventoryConfirmation(page)).not.toBeChecked();
  const top=page.locator("article").filter({has:page.getByLabel("Garment student1-1 category",{exact:true})});
  await expect(top.getByLabel("Colours certainty",{exact:true})).toHaveValue("unknown");
  await page.getByLabel("Garment student1-1 category",{exact:true}).selectOption("jersey");
  for(const [field,value] of [["Colours","black, red"],["Pattern","graphic"],["Style","sporty"]]){
    await top.getByLabel(field+" certainty",{exact:true}).selectOption("observed");
    await top.getByLabel(field+" values",{exact:false}).fill(value);
  }
  await page.getByRole("button",{name:"Add garment",exact:true}).click();
  await page.getByLabel("Garment g2 category",{exact:true}).selectOption("shorts");
  await page.getByRole("button",{name:"Add garment",exact:true}).click();
  await page.getByLabel("Garment g3 category",{exact:true}).selectOption("socks");
  await goal(page);await page.getByLabel("Include occasion-aware styling feedback",{exact:true}).check();
  await page.getByLabel("Appearance I want for this occasion",{exact:true}).selectOption("sporty");
  await confirmChoices(page);await confirms(page);
  await page.getByRole("button",{name:"Review occasion suitability",exact:true}).click();
  await expect(page.getByRole("heading",{name:"Verdict",exact:true})).toBeVisible();
  const sent=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(sent.garments.map((g:any)=>g.category)).toEqual(["jersey","shorts","socks"]);
  expect(sent.student1_source).toMatchObject({reviewed:true,capture_sha256:"f".repeat(64),garment_reviews:[{id:"student1-1",decision:"keep"},{id:"student1-2",decision:"duplicate"},{id:"student1-3",decision:"wrong_person"}]});
  expect(sent).not.toHaveProperty("analysis_source");
  expect(Object.keys(sent.garments[0]).sort()).toEqual(["id","category","role","colours","pattern","style"].sort());
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(0);
});

test("clothes resource refusal preserves edits and never starts a second call",async({page})=>{
  const calls=await mount(page,{extraction:true,extractionFailure:true});await upload(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await confirmRealPhoto(page);

  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByRole("alert")).toContainText("8 GiB minimum");
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeDisabled();
  await goal(page);await confirms(page);await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  await expect(page.getByRole("region",{name:"Quick preview results"})).toBeVisible();
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
});

test("clothes extraction suppresses duplicate clicks and rejects foreign photo responses",async({page})=>{
  const calls=await mount(page,{extraction:true,delay:true,wrongPhoto:true});await upload(page);
  await confirmRealPhoto(page);

  await page.getByRole("button",{name:"Extract clothes",exact:true}).evaluate((el:HTMLButtonElement)=>{el.click();el.click();});
  await expect(page.getByLabel("My full outfit goal",{exact:true})).toBeDisabled();
  await expect(page.getByRole("alert")).toContainText("another photograph");
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("unknown");
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
});

test("clothes identical masks must be rejected as duplicates before import",async({page})=>{
  await mount(page,{extraction:true,duplicateMasks:true});await upload(page);
  await confirmRealPhoto(page);

  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await page.getByLabel("Check detected item 1",{exact:true}).selectOption("keep");
  await page.getByLabel("Check detected item 2",{exact:true}).selectOption("keep");
  await page.getByLabel("Check detected item 3",{exact:true}).selectOption("false_detection");
  await expect(page.getByRole("alert")).toContainText("same mask was selected twice");
  await expect(page.getByRole("button",{name:"Use checked clothes",exact:true})).toBeDisabled();
  await page.getByLabel("Check detected item 2",{exact:true}).selectOption("duplicate");
  await page.getByRole("button",{name:"Use checked clothes",exact:true}).click();
  await expect(page.getByLabel("Garment student1-1 category",{exact:true})).toBeVisible();
  await expect(page.getByLabel("Garment student1-2 category",{exact:true})).toHaveCount(0);
});

test("clothes saved-result recovery keeps newer manual edits until explicit replacement",async({page})=>{
  const calls=await mount(page,{extraction:true,networkLoss:true});await upload(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await confirmRealPhoto(page);

  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByRole("alert")).toContainText("No retry starts automatically");
  await expect(page.getByRole("button",{name:"Check extraction status",exact:true})).toHaveCount(0);
  await expect(page.getByRole("heading",{name:"Detected clothes",exact:true})).toBeVisible();
  await expect(page.getByRole("alert")).toHaveCount(0);
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  for(const [item,decision] of [[1,"keep"],[2,"duplicate"],[3,"wrong_person"]] as const){await page.getByLabel(`Check detected item ${item}`,{exact:true}).selectOption(decision);}
  await expect(page.getByRole("button",{name:"Use checked clothes",exact:true})).toBeDisabled();
  await page.getByLabel("Replace my current garment draft",{exact:false}).check();
  await page.getByRole("button",{name:"Use checked clothes",exact:true}).click();
  await expect(page.getByLabel("Garment student1-1 category",{exact:true})).toBeVisible();
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
});

test("normal review uses only Student 1 and sends corrected clothes to existing occasion feedback",async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true});
  await expect(page.getByRole("heading",{name:"Outfit Review",exact:true})).toBeVisible();
  await expect(page.getByRole("button",{name:"Analyze outfit",exact:true})).toHaveCount(0);
  await expect(page.getByLabel("Review source",{exact:true})).not.toBeVisible();
  await upload(page);await confirmRealPhoto(page);

  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  for(const [item,decision] of [[1,"keep"],[2,"duplicate"],[3,"wrong_person"]] as const){await page.getByLabel(`Check detected item ${item}`,{exact:true}).selectOption(decision);}
  await page.getByRole("button",{name:"Use checked clothes",exact:true}).click();
  await expect(page.getByLabel("Garment student1-1 category",{exact:true})).toHaveValue("top");
  const top=page.locator("article").filter({has:page.getByLabel("Garment student1-1 category",{exact:true})});
  await expect(top.getByLabel("Sleeve length certainty",{exact:true})).toHaveValue("observed");
  await expect(top.getByLabel("Sleeve length values",{exact:false})).toHaveValue("short");
  await page.getByLabel("Garment student1-1 category",{exact:true}).selectOption("jersey");
  await top.getByLabel("Style certainty",{exact:true}).selectOption("observed");
  await top.getByLabel("Style values",{exact:false}).fill("sporty");
  await page.getByRole("button",{name:"Add garment",exact:true}).click();
  await page.getByLabel("Garment g2 category",{exact:true}).selectOption("shorts");
  await goal(page);await page.getByLabel("Appearance I want for this occasion",{exact:true}).selectOption("sporty");
  await confirmChoices(page);await confirms(page);
  await page.getByRole("button",{name:"Review occasion suitability",exact:true}).click();
  for(const name of ["Verdict","Why?","What could be better?"])await expect(page.getByRole("heading",{name,exact:true})).toBeVisible();
  await expect(page.getByText("Things to know",{exact:true})).toBeVisible();
  const sent=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(sent.garments[0]).toMatchObject({category:"jersey",sleeve_length:{state:"observed",values:["short"]}});
  expect(sent.student1_source.reviewed).toBe(true);expect(sent).not.toHaveProperty("analysis_source");
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
  expect(calls.every(c=>c.path.startsWith("/api/v1/outfit-reviews/clothes"))).toBe(true);
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(0);
  expect(new URL(page.url()).pathname).toBe("/outfit-review");
});

test("advanced settings are collapsed and preserve every choice",async({page})=>{
  const calls=await mount(page,{wrapper:true,structuredRequest:true});await upload(page);
  const advanced=page.locator("details").filter({has:page.locator(":scope > summary",{hasText:"Advanced settings"})});
  await expect(advanced).not.toHaveAttribute("open","");
  await expect(page.getByLabel("Intended occasion (Unknown if not known)",{exact:true})).not.toBeVisible();
  await page.getByText("Advanced settings",{exact:true}).click();
  const occasion=page.getByText("Optional occasion and requirements",{exact:true});
  if(!await occasion.locator('..').evaluate((e:HTMLDetailsElement)=>e.open))await occasion.click();
  await page.getByLabel("Intended occasion (Unknown if not known)",{exact:true}).fill("A presentation");
  await page.getByLabel("Known requirements (one per line; leave blank if unknown)",{exact:true}).fill("smart casual");
  const goals=page.getByText("Optional colour and style goal choices",{exact:true});
  if(!await goals.locator('..').evaluate((e:HTMLDetailsElement)=>e.open))await goals.click();
  await page.getByLabel("My colour goal",{exact:true}).selectOption("coordination");
  await page.getByLabel("My saved-style goal",{exact:true}).selectOption("intentional_contrast");
  await page.getByText("Optional appearance settings",{exact:true}).click();
  await page.getByLabel("Appearance I want for this occasion",{exact:true}).selectOption("vintage");
  await page.getByLabel("What do I know about the requirements?",{exact:true}).selectOption("code_only");
  await page.getByLabel("Explicit dress code",{exact:true}).selectOption("smart_casual");
  await page.getByLabel("My full outfit goal",{exact:true}).fill("Is this outfit suitable for the event?");
  await confirms(page);await page.getByRole("button",{name:"Review occasion suitability",exact:true}).click();
  await expect.poll(()=>calls.some(c=>c.path.endsWith("/evaluate"))).toBe(true);
  expect(calls.find(c=>c.path.endsWith("/evaluate"))?.body).toMatchObject({occasion:"A presentation",requirements:"smart casual",palette_goal:"coordination",style_goal:"intentional_contrast",occasion_review:{intended_style:"vintage",requirements_state:"code_only",dress_code:"smart_casual",confirmed:true}});
});

test("normal review accepts Unknowns through one scoped confirmation and invalidates it after edits",async({page})=>{
  const calls=await mount(page,{wrapper:true});await upload(page);await goal(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("jersey");
  await expect(page.getByLabel("This is my real example",{exact:false})).toHaveCount(0);
  await expect(page.getByLabel("I checked these choices",{exact:false})).toHaveCount(0);
  const submit=page.getByRole("button",{name:"Review occasion suitability",exact:true});
  await expect(submit).toBeDisabled();await confirms(page);await expect(submit).toBeEnabled();
  await page.getByLabel("My full outfit goal",{exact:true}).fill("Does this suit my activity?");
  await expect(inventoryConfirmation(page)).not.toBeChecked();await expect(submit).toBeDisabled();
  await confirms(page);await submit.click();
  await expect.poll(()=>calls.some(c=>c.path.endsWith("/evaluate"))).toBe(true);
  const request=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(request).toMatchObject({manual_confirmed:true,goal_confirmed:true,real_photo_confirmed:true,
    occasion_review:{confirmed:true,intended_style:null,requirements_state:"none_known",dress_code:null}});
  expect(request.garments[0].style).toEqual({state:"unknown",values:[]});
  expect(request.garments[0].colours).toEqual({state:"unknown",values:[]});
  expect(calls.filter(c=>c.path.endsWith("/extract")||c.path.endsWith("/analyze"))).toHaveLength(0);
});

test("structured review accepts a full request without a duplicate occasion or optional model details",async({page})=>{
  const calls=await mount(page,{wrapper:true,structuredRequest:true});await upload(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("jersey");
  await page.getByLabel("My full outfit goal",{exact:true}).fill("Does this outfit look appropriate for playing volleyball?");
  await expect(page.getByLabel("Intended occasion (Unknown if not known)",{exact:true})).toHaveValue("");
  await expect(page.getByLabel("Style certainty",{exact:true})).not.toBeVisible();
  await expect(page.getByLabel("My colour goal",{exact:true})).not.toBeVisible();
  const button=page.getByRole("button",{name:"Review occasion suitability",exact:true});
  await expect(button).toBeDisabled();await confirms(page);await expect(button).toBeEnabled();await button.click();
  await expect.poll(()=>calls.some(c=>c.path.endsWith("/evaluate"))).toBe(true);
  const request=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(request.review_request_version).toBe("outfit-review-request-1.0.0");
  expect(request.occasion).toBe("");expect(request.garments[0].style.state).toBe("unknown");
  await expect(page.getByRole("heading",{name:"Verdict",exact:true})).toBeVisible();
  await expect(page.getByText("A partial appearance review",{exact:true})).toBeVisible();
  expect(calls.filter(c=>c.path.endsWith("/extract")||c.path.endsWith("/analyze"))).toHaveLength(0);
});

test("structured requirements stay explicit and edits revoke the final confirmation",async({page})=>{
  const calls=await mount(page,{wrapper:true,structuredRequest:true});await upload(page);await goal(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await confirms(page);
  await page.getByLabel("Known requirements (one per line; leave blank if unknown)",{exact:true}).fill("I need a formal outfit.");
  await expect(inventoryConfirmation(page)).not.toBeChecked();
  await expect(page.getByLabel("What do I know about the requirements?",{exact:true})).toHaveValue("unresolved");
  await confirms(page);await page.getByRole("button",{name:"Review occasion suitability",exact:true}).click();
  await expect.poll(()=>calls.some(c=>c.path.endsWith("/evaluate"))).toBe(true);
  const request=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(request.requirements).toBe("I need a formal outfit.");
  expect(request.occasion_review.requirements_text).toBe(request.requirements);
  expect(request.occasion_review.dress_code).toBeNull();
});

for(const condition of ["shorts","cotton"] as const){
  test(`corrected assessment displays ${condition} disposition without inventing a replacement`,async({page})=>{
    const calls=await mount(page,{wrapper:true,structuredRequest:true,assessmentCondition:condition});await upload(page);await goal(page);
    await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shorts");
    await page.getByLabel("Known requirements (one per line; leave blank if unknown)",{exact:true}).fill(condition==="shorts"?"Do not include shorts.":"I need cotton clothing.");
    await confirms(page);await page.getByRole("button",{name:"Review occasion suitability",exact:true}).click();
    await expect(page.getByRole("heading",{name:"Verdict",exact:true})).toBeVisible();
    await expect(page.getByText(condition==="shorts"?"A stated requirement conflicts with the confirmed details":"A partial review; some request details need clarification",{exact:true})).toBeVisible();
    await expect(page.getByText(condition==="shorts"?"Confirmed shorts conflict with your mandatory prohibition.":"Cotton cannot be established from confirmed visual evidence.",{exact:true})).toBeVisible();
    await expect(page.getByText("No verified replacement garment is available.",{exact:true})).toBeVisible();
    expect(calls.filter(c=>c.path.endsWith("/extract")||c.path.endsWith("/analyze"))).toHaveLength(0);
  });
}

test("structured clothing suggestions exclude lower-garment necklines and sleeves while preserving source details",async({page})=>{
  await mount(page,{wrapper:true,structuredRequest:true,extraction:true});await upload(page);

  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  const lower=page.locator("div.border.p-3").filter({has:page.getByLabel("Check detected item 2",{exact:true})}).last();
  await lower.getByText("Optional clothing suggestions — not confirmed",{exact:true}).click();
  await expect(lower.getByText("Neckline and sleeve predictions do not apply",{exact:false})).toBeVisible();
  await expect(lower.getByText("pattern: plain (model suggestion)",{exact:true})).toBeVisible();
  await expect(lower.getByText("neckline: crew (neck) (model suggestion)",{exact:true})).toHaveCount(0);
  await lower.getByText("Technical source details (development)",{exact:true}).click();
  await expect(lower.locator("pre")).toContainText('"neckline"');
});

test("normal review retains manual entry without history or a Qwen recognition fallback",async({page})=>{
  const calls=await mount(page,{wrapper:true});await upload(page);
  await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeDisabled();
  await expect(page.getByRole("button",{name:"Analyze outfit",exact:true})).toHaveCount(0);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  await expect(page.getByRole("button",{name:"Refresh saved reviews",exact:true})).toHaveCount(0);
  expect(calls.filter(c=>c.path.endsWith("/legacy")||c.path.endsWith("/history"))).toHaveLength(0);
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(0);
});

const extractionFailures=[
  ["RAM","Preload available RAM below8GiB; model not started","system RAM"],
  ["VRAM","Free VRAM below512MiB","GPU memory"],
  ["GPU activity","Preflight stop: Monitored external/backend GPU activity: Sustained backend GPU-engine activity detected","Measured GPU activity exceeds"],
  ["model conflict","Another local model worker is running","Another model worker or coordinated AI task was detected"],
  ["admission","Five valid quiet GPU intervals not established within20seconds","safety checks could not establish"],
  ["monitor stopped","Preflight stop: GPU activity monitor ended","System safety monitoring became unavailable"],
  ["context identity","Safety stop: Student 1 research monitoring failed: Unexpected GPU context inventory","The GPU process inventory changed during extraction"],
  ["monitor missing","Safety stop: GPU memory measurement unavailable/stale","System safety monitoring became unavailable"],
  ["process ended","process PID not found (pid=13204)","A monitored process ended"],
  ["preparation inventory","GPU context inventory changed during preparation","GPU process inventory changed"],
  ["ownership","Preflight stop: Cannot establish backend/job state: Owned process exited during identity verification","process identity could not be verified"],
  ["timeout","Clothes extraction timed out; manual details are preserved","time limit"],
  ["worker","The clothing extractor failed. Your manual details are preserved.","worker stopped"],
  ["unknown","Unexpected exception at C:\\private\\secret.key token=PRIVATE_SECRET","did not report a recognized cause"],
] as const;

test("normal desktop review requires visible permission and keeps readiness metadata separate",async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true,desktopAdmission:true});
  await expect(page.getByRole("button",{name:"Check system readiness",exact:true})).toHaveCount(0);
  expect(calls.filter(c=>c.path.endsWith("/readiness"))).toHaveLength(0);
  await upload(page);await confirmRealPhoto(page);
  await expect(page.getByLabel("My games are closed, processing/try-on",{exact:false})).toHaveCount(0);
  await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeEnabled();
  await expect(page.getByText(/By clicking Extract clothes/)).toContainText("monitored desktop activity");
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByLabel("Check detected item 1",{exact:true})).toBeVisible();
  expect(calls.findIndex(c=>c.path.endsWith("/readiness"))).toBeLessThan(calls.findIndex(c=>c.path.endsWith("/extract")));
  expect(calls.find(c=>c.path.endsWith("/extract"))?.body).toMatchObject({desktop_activity_permitted:true,execution_permitted:true,games_closed:true,jobs_idle:true});
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(0);
  for(const [item,decision] of [[1,"keep"],[2,"keep"],[3,"wrong_person"]] as const)await page.getByLabel(`Check detected item ${item}`,{exact:true}).selectOption(decision);
  await page.getByRole("button",{name:"Use checked clothes",exact:true}).click();
  await page.getByLabel("Garment student1-1 category",{exact:true}).selectOption("jersey");
  const top=page.locator("article").filter({has:page.getByLabel("Garment student1-1 category",{exact:true})});
  await top.getByLabel("Style certainty",{exact:true}).selectOption("observed");await top.getByLabel("Style values",{exact:false}).fill("sporty");
  await goal(page);await page.getByLabel("Appearance I want for this occasion",{exact:true}).selectOption("sporty");
  await confirmChoices(page);await confirms(page);
  await page.getByRole("button",{name:"Review occasion suitability",exact:true}).click();
  await expect(page.getByRole("heading",{name:"Verdict",exact:true})).toBeVisible();
  const evaluation=calls.find(c=>c.path.endsWith("/evaluate"))?.body;
  expect(evaluation?.student1_source.reviewed).toBe(true);
  expect(evaluation?.garments.map((g:any)=>g.category)).toEqual(["jersey","shorts"]);
});

test("normal extraction can be cancelled while the garment fieldset is busy",async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true,desktopAdmission:true,progress:true});await upload(page);
  await confirmRealPhoto(page);
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByLabel("My full outfit goal",{exact:true})).toBeDisabled();
  await expect(page.getByRole("button",{name:"Cancel extraction",exact:true})).toBeEnabled();
  await page.getByRole("button",{name:"Cancel extraction",exact:true}).click();
  await expect(page.getByRole("alert",{name:"Extraction cancelled",exact:true})).toBeVisible();
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
  expect(calls.filter(c=>c.path.endsWith("/cancel"))).toHaveLength(1);
  await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeDisabled();
});

for(const [name,reason,visible] of extractionFailures)test(`E18 visible ${name} failure persists through saved-status recovery`,async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true,extractionReason:reason});await upload(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await confirmRealPhoto(page);
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  const alert=page.getByRole("alert",{name:"Extraction failed",exact:true});
  await expect(alert.getByRole("heading",{name:"Extraction failed",exact:true})).toBeVisible();
  await expect(alert).toContainText(visible);await expect(alert).toContainText("attempt has already been used");
  await expect(alert.getByText("Technical details",{exact:true})).toBeVisible();
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  await expect(page.getByRole("button",{name:"Check extraction status",exact:true})).toHaveCount(0);
  await expect(alert).toContainText(visible);await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeDisabled();
  expect(await page.locator("body").textContent()).not.toContain("PRIVATE_SECRET");
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
});

for(const [reason,visible] of [["Preload available RAM below8GiB; model not started","system RAM"],["Preflight stop: GPU activity monitor ended","System safety monitoring became unavailable"]])
test(`E18 reload recovers the saved failure and manual draft without a new model call: ${visible}`,async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true,extractionReason:reason});await upload(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");await goal(page);
  await confirmRealPhoto(page);
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();await expect(page.getByRole("alert",{name:"Extraction failed",exact:true})).toBeVisible();
  await page.reload();await page.addScriptTag({path:normalBundle});
  await expect(page.getByRole("alert",{name:"Extraction failed",exact:true})).toContainText(visible);
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  await expect(page.getByLabel("My full outfit goal",{exact:true})).toHaveValue("Does my sporty outfit suit playing volleyball?");
  await expect(inventoryConfirmation(page)).not.toBeChecked();
  await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeDisabled();
  expect(calls.filter(c=>c.path.endsWith("/photos"))).toHaveLength(1);expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
  const privateCache=await page.evaluate(()=>Object.entries(sessionStorage).filter(([k])=>k.startsWith("smart_wardrobe_review_draft_v1:")));
  expect(JSON.stringify(privateCache)).not.toContain("DISPOSABLE_BROWSER_DOUBLE");
});

test("E18 draft keys isolate sign-ins and malformed caches are not trusted",async({page})=>{
  await mount(page,{wrapper:true});
  const result=await page.evaluate(async()=>{
    const helper=(window as any).__draftTest,first=await helper.draftKey();
    sessionStorage.setItem(first,JSON.stringify({version:1,photo:"not-a-trusted-inventory"}));
    const malformed=helper.loadDraft(first);sessionStorage.setItem("smart_wardrobe_access_token","OTHER_ACCOUNT_TOKEN");
    const second=await helper.draftKey();return {different:first!==second,malformed,other:helper.loadDraft(second)};
  });
  expect(result).toEqual({different:true,malformed:null,other:null});
});

for(const failure of [{status:410,detail:"Review photo expired",text:"session has expired"},{status:409,detail:"The saved AI source changed. Keep this record and use manual entry with a new photo.",text:"source could not be verified"},{status:503,detail:"The wardrobe service is unavailable.",text:"backend could not return"}])
test(`E18 HTTP ${failure.status} is actionable without fabricating a model result`,async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true,httpFailure:failure});await upload(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await confirmRealPhoto(page);
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByRole("alert",{name:"Extraction status unavailable",exact:true})).toContainText(failure.text);
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
});

test("E18 progress follows backend states and production hides technical details",async({page})=>{
  const calls=await mount(page,{wrapper:true,production:true,extraction:true,progress:true,extractionReason:"Sustained external GPU-engine activity detected"});await upload(page);
  await confirmRealPhoto(page);
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByText("Checking system resources",{exact:true})).toBeVisible();
  await expect(page.getByText("Extracting clothes",{exact:true})).toBeVisible();
  await expect(page.getByRole("alert",{name:"Extraction failed",exact:true})).toBeVisible();
  await expect(page.getByText("Technical details",{exact:true})).toHaveCount(0);
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
});

test("E18 failed status remains visible if a later recovery request loses the network",async({page})=>{
  const options={wrapper:true,extraction:true,extractionFailure:true,recoveryFailure:undefined as {status:number;detail:string}|undefined};
  const calls=await mount(page,options);await upload(page);
  await confirmRealPhoto(page);
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByRole("alert",{name:"Extraction failed",exact:true})).toContainText("system RAM");
  options.recoveryFailure={status:503,detail:"Private C:\\data\\key.txt SECRET"};
  await expect(page.getByRole("button",{name:"Check extraction status",exact:true})).toHaveCount(0);
  await expect(page.getByRole("alert",{name:"Extraction failed",exact:true})).toContainText("system RAM");
  await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeDisabled();
  expect(await page.locator("body").textContent()).not.toContain("SECRET");expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
});

for(const [status,description] of [["gpu_activity","GPU activity"],["insufficient_ram","Insufficient system resources"],["insufficient_vram","GPU memory"],["conflicting_processing","processing or try-on"],["unable_to_verify","could not verify"]] as const)
test(`automatic readiness ${status} preserves the attempt and draft`,async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true,readinessStatus:status});await upload(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await confirmRealPhoto(page);
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByRole("alert")).toContainText(description);
  await expect(page.getByRole("alert")).toContainText("No extraction attempt was used");
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeEnabled();
  expect(calls.filter(c=>c.path.endsWith("/readiness"))).toHaveLength(1);
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(0);
});

test("automatic readiness failure does not expose backend details or start extraction",async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true,readinessFailure:true});await upload(page);
  await confirmRealPhoto(page);
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByRole("alert")).toContainText("Could not check system readiness");
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(0);
  expect(await page.locator("body").textContent()).not.toContain("PRIVATE_KEY");
});
const unknown={state:"unknown",values:[]};
const proposals=[{id:"ai1",source_item_id:"raw-jersey",person_id:"p1",category:"jersey",role:"upper",colours:{state:"observed",values:["red","black"]},pattern:{state:"observed",values:["graphic"]},style:unknown,region:{xyxy:[100,100,800,500]},category_alternatives:[],visibility:"visible",unit:"single"},
  {id:"ai2",source_item_id:"false-shoes",person_id:"p1",category:"footwear",role:"footwear",colours:{state:"observed",values:["blue"]},pattern:unknown,style:unknown,region:{xyxy:[100,700,800,950]},category_alternatives:[],visibility:"visible",unit:"footwear_pair"}];
async function mount(page:Page,options:{ambiguousQuestion?:boolean;request14?:boolean;request15?:boolean;candidateVersion?:boolean;badCandidateVersion?:boolean;candidateCase?:keyof typeof rendering.cases;modern?:boolean;assessmentCondition?:"shorts"|"cotton";structuredRequest?:boolean;desktopAdmission?:boolean;unavailable?:boolean;failure?:boolean;delay?:boolean;wrongPhoto?:boolean;layers?:boolean;ambiguous?:boolean;networkLoss?:boolean;partial?:boolean;partialAfterRefresh?:boolean;extraction?:boolean;extractionFailure?:boolean;extractionReason?:string;httpFailure?:{status:number;detail:string};recoveryFailure?:{status:number;detail:string};progress?:boolean;duplicateMasks?:boolean;wrapper?:boolean;production?:boolean;readinessStatus?:string;readinessFailure?:boolean}={}){
  const calls:{path:string;body:Record<string,any>|null}[]=[];
  let uploads=0,posts=0,statusReads=0,cancelled=false,saved:Record<string,any>|null=null,extracted:Record<string,any>|null=null;
  await page.addInitScript(()=>sessionStorage.setItem("smart_wardrobe_access_token","DISPOSABLE_BROWSER_DOUBLE"));
  await page.route("**/*",async route=>{
    const req=route.request(),url=new URL(req.url());
    if(url.pathname==="/outfit-review-pilot"||url.pathname==="/outfit-review")return route.fulfill({contentType:"text/html",body:'<!doctype html><div id="app"></div>'});
    if(url.pathname.endsWith("/outfit-reviews/capabilities"))return route.fulfill({json:{enabled:true,assets_present:true,ai_feedback:true}});
    if(!url.pathname.startsWith("/api/v1/outfit-review-pilot")&&!url.pathname.startsWith("/api/v1/outfit-reviews/clothes"))return route.abort();
    expect(req.headers().authorization).toBe("Bearer DISPOSABLE_BROWSER_DOUBLE");
    const body=req.headers()["content-type"]?.includes("application/json")?req.postDataJSON():null;calls.push({path:url.pathname,body});
    if(url.pathname.endsWith("/history")||url.pathname.endsWith("/legacy"))return route.fulfill({json:{items:[]}});
    if(url.pathname.endsWith("/readiness")){
      if(options.delay)await new Promise(resolve=>setTimeout(resolve,400));
      if(options.readinessFailure)return route.fulfill({status:503,json:{detail:"PRIVATE_KEY backend failure"}});
      const status=options.readinessStatus??"ready";
      return route.fulfill({json:{version:options.desktopAdmission?"student1-review-readiness-1.0.0":"student1-readiness-e18-3-0.1.0",activity_policy:options.desktopAdmission?"monitored_desktop_v1":undefined,status,ready:status==="ready",checked_at:Date.now()/1000,informational_only:true,resources_reserved:false,attempt_consumed:false,extraction_rechecks:true,
        checks:{ram:{met:status!=="insufficient_ram",available_gib:status==="insufficient_ram"?7:9,required_gib:8},gpu_memory:{met:status!=="insufficient_vram",free_mib:status==="insufficient_vram"?400:4096,required_mib:512},jobs:{met:status!=="conflicting_processing",active_count:status==="conflicting_processing"?1:0},coordination:{met:true},quiet_gpu:{met:status==="ready",consecutive:status==="ready"?5:0,required:5}},
        diagnostics:{contributors:status==="gpu_activity"?[{pid:99,name:"desktop.exe",scope:"external",engine:"3d",percent:.2}]:[]}}});
    }
    if(url.pathname.endsWith("/capabilities"))return route.fulfill({json:{enabled:true,request_feedback_version:options.candidateVersion&&!options.badCandidateVersion?"active-review-request-feedback-1.3.0":options.modern?"active-review-request-feedback-1.1.0":undefined,request_interpretation_version:options.candidateVersion?"outfit-review-request-1.1.0":options.structuredRequest||options.modern?"outfit-review-request-1.0.0":undefined,analysis_version:"quick-photo-analysis-e16a-0.1.0",analysis_enabled:!options.unavailable,student1_extraction_version:options.extraction||options.wrapper?"quick-student1-extraction-e17b-0.1.0":undefined,student1_extraction_enabled:!!options.extraction,extraction_admission_profile:options.desktopAdmission?"monitored_desktop_v1":"strict_quiet_v1",...(options.request14?{request_interpretation_version:"outfit-review-request-1.4.0",request_feedback_version:"active-review-request-feedback-1.6.2"}:{}),...(options.request15?{request_interpretation_version:"outfit-review-request-1.5.0",request_feedback_version:"active-review-request-feedback-1.7.0"}:{}),quick_feedback_version:"quick-outfit-relationships-e6-0.1.0",occasion_feedback_version:"interactive-occasion-pilot-e14b-0.1.0"}});
    if(url.pathname.endsWith("/photos")){uploads++;return route.fulfill({json:{id:uploads===1?"unitphoto":"replacement-photo"}});}
    if(req.method()==="GET"&&/\/photos\/[^/]+$/.test(url.pathname))return route.fulfill({contentType:"image/png",body:Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j3U0AAAAASUVORK5CYII=","base64")});
    if(url.pathname.endsWith("/cancel")){
      cancelled=true;
      if(extracted)extracted={...extracted,state:"failed",error:{message:"Cancelled",reason:"User cancelled review extraction"}};
      return route.fulfill({json:{state:"cancelling",automatic_retry:false}});
    }
    if(url.pathname.endsWith("/extract")){
      posts++;
      if(options.delay)await new Promise(resolve=>setTimeout(resolve,400));
      if(options.httpFailure)return route.fulfill({status:options.httpFailure.status,json:{detail:options.httpFailure.detail}});
      if(options.progress){extracted={state:"checking_resources",binding:{photo_id:"unitphoto",request_id:body.request_id}};await new Promise(resolve=>setTimeout(resolve,4500));}
      if(cancelled)return route.fulfill({json:extracted});
      if(options.extractionFailure||options.extractionReason){extracted={state:"failed",binding:{photo_id:"unitphoto",request_id:body.request_id},error:{message:"Manual details are preserved",reason:options.extractionReason??"Preload available RAM below8GiB; model not started"}};return route.fulfill({json:extracted});}
      const garments=[{id:"student1-1",category:"top",role:"upper"},{id:"student1-2",category:"shorts",role:"lower"},{id:"student1-3",category:"top",role:"upper"}].map(g=>({...g,colours:unknown,pattern:unknown,style:unknown,source_item_id:g.id,confirmed:false,category_review_required:true,...(options.wrapper?{sleeve_length:g.role==="upper"?{state:"observed",values:["short"]}:unknown,sleeve_state:unknown}:{})}));
      extracted={version:"quick-student1-extraction-e17b-0.1.0",state:"review_needed",binding:{photo_id:options.wrongPhoto?"foreign-photo":"unitphoto",request_id:body.request_id},capture_sha256:"f".repeat(64),proposals:{garments,overlaps:[{first:"student1-1",second:"student1-2",pixels:10}],supporting:garments.map(g=>({source_item_id:g.id,mask_sha256:(options.duplicateMasks&&g.id!=="student1-3"?"a":g.id==="student1-1"?"a":g.id==="student1-2"?"b":"c").repeat(64),...(options.structuredRequest?{unmapped_attributes:{fashionpedia_visible_attributes:{pattern:{value:"plain"},neckline:{value:"crew (neck)"},sleeve_length:{value:"short (length)"}}}}:{}),detector_class:g.category==="top"?"short_sleeve_top":"shorts",source_pixel_palette:{palette:[{hex:"#000000",percentage:.6},{hex:"#ff0000",percentage:.4}]}}))}};
      if(options.modern){
        extracted.editable_suggestions={version:"review-palette-suggestions-1.0.0",policy_sha256:"a".repeat(64),rows:garments.map(g=>({garment_id:g.id,palette:[{hex:"#000000",percentage:.6,suggested_family:"black",confirmed:false},{hex:"#ff0000",percentage:.4,suggested_family:"red",confirmed:false}]}))};
        for(const g of garments){Object.assign(g,{pattern:{state:"observed",values:["plain"]}});if(g.role==="upper")Object.assign(g,{sleeve_length:{state:"observed",values:["short"]}});}
      }
      if(options.networkLoss)return route.abort("failed");
      return route.fulfill({json:extracted});
    }
    if(url.pathname.endsWith("/extraction")||url.pathname.includes("/extraction/")){
      if(url.pathname.includes("/items/"))return route.fulfill({contentType:"image/png",body:Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j3U0AAAAASUVORK5CYII=","base64")});
      if(posts&&options.recoveryFailure)return route.fulfill({status:options.recoveryFailure.status,json:{detail:options.recoveryFailure.detail}});
      if(options.progress&&extracted?.state==="checking_resources"&&++statusReads>=2)extracted.state="extracting";
      return extracted?route.fulfill({json:extracted}):route.fulfill({status:404,json:{detail:"No saved extraction for this photo"}});
    }
    if(url.pathname.endsWith("/analyze")){
      if(options.delay)await new Promise(resolve=>setTimeout(resolve,400));
      if(options.failure)return route.fulfill({json:{version:"quick-photo-analysis-e16a-0.1.0",state:"failed",binding:{photo_id:"unitphoto",request_id:body.request_id},error:{code:"ResourceSafetyStop",message:"AI analysis isn't available right now. You can enter the clothing details manually.",reason:"Preload available RAM below8GiB; model not started"}}});
      const rows=JSON.parse(JSON.stringify(proposals));
      if(options.layers){rows[1].category="jacket";rows[1].role="outerwear";rows[1].unit="single";}
      saved={version:"quick-photo-analysis-e16a-0.1.0",state:"completed",binding:{photo_id:options.wrongPhoto?"foreign-photo":"unitphoto",request_id:body.request_id,original_sha256:"a".repeat(64),pixels_sha256:"b".repeat(64),stored_png_sha256:"c".repeat(64)},observation_sha256:"d".repeat(64),proposals:{usable:!options.ambiguous,garments:rows,layers:options.layers?[{over:"ai2",under:"ai1",wearer_confirmed:false,ai_state:"observed"}]:[],issues:options.ambiguous?["identity_review_required"]:[],footwear_visibility:"not_visible",confirmed:false,note:"AI proposal test double"},observation:{raw_response:"CPU browser double; not real inference"}};
      if(options.partial){
        // Synthetic structural control only; the genuine response stays private.
        rows[0].category_alternatives=["t_shirt"];
        rows[1].category="shorts";rows[1].role="lower";rows[1].unit="single";rows[1].category_alternatives=["skirt"];
        rows.push({...JSON.parse(JSON.stringify(rows[1])),id:"ai3",source_item_id:"mock-socks",category:"socks",role:"hosiery",unit:"pair",category_alternatives:[]});
        for(const row of rows)for(const field of ["colours","pattern","style"])row[field]={state:"unknown",values:[]};
        saved.proposals.usable=false;saved.proposals.footwear_visibility="unknown";
        saved.proposals.issues=["mock-jersey:unresolved_identity","mock-lower:unresolved_identity"];
        saved.proposal_view=JSON.parse(JSON.stringify(saved.proposals));saved.proposal_view.version="quick-photo-partial-proposals-e16b-0.1.0";saved.proposal_view.usable=true;
        for(const row of saved.proposal_view.garments){row.category_candidates=[row.category,...row.category_alternatives];row.category_review_required=row.category_alternatives.length>0;}
      }
      if(options.networkLoss)return route.abort("failed");
      if(options.partialAfterRefresh){const legacy=JSON.parse(JSON.stringify(saved));delete legacy.proposal_view;return route.fulfill({json:legacy});}
      return route.fulfill({json:saved});
    }
    if(url.pathname.includes("/analysis/"))return route.fulfill({json:saved});
    if(url.pathname.endsWith("/evaluate")){
      const occasion=JSON.parse(JSON.stringify(wire.cases.A));occasion.assessment.inventory=body.garments;occasion.assessment.scenario.occasion=body.occasion;occasion.assessment.appearance_comparison.target_style=body.occasion_review?.intended_style??"casual";
      if(options.structuredRequest){occasion.version="active-review-request-feedback-1.0.0";occasion.review_assessment={version:occasion.version,request:{version:"outfit-review-request-1.0.0",fully_interpreted:true}};occasion.presentation.summary="A partial appearance review";occasion.presentation.explanation="Confirmed source facts support a limited appearance assessment; no dress code was inferred.";occasion.presentation.improvement="No specific clothing change is justified by the available evidence.";}
      if(options.assessmentCondition){
        occasion.version="active-review-request-feedback-1.0.1";occasion.review_assessment.version=occasion.version;
        occasion.presentation.summary=options.assessmentCondition==="shorts"?"A stated requirement conflicts with the confirmed details":"A partial review; some request details need clarification";
        occasion.presentation.explanation=options.assessmentCondition==="shorts"?"Confirmed shorts conflict with your mandatory prohibition.":"Cotton cannot be established from confirmed visual evidence.";
        occasion.presentation.improvement="No verified replacement garment is available.";
      }
      if(options.candidateCase)Object.assign(occasion,structuredClone(rendering.cases[options.candidateCase]));
      if(options.request14||options.request15){
        occasion.version=options.request15?"active-review-request-feedback-1.7.0":"active-review-request-feedback-1.6.2";
        occasion.review_assessment={...occasion.review_assessment,version:occasion.version,
          request:{...occasion.review_assessment?.request,version:options.request15?"outfit-review-request-1.5.0":"outfit-review-request-1.4.0"},
          appearance_evaluation:{...occasion.review_assessment?.appearance_evaluation,version:options.request15?"review-consolidated-appearance-1.0.0":"review-activity-category-appearance-1.0.2"}};
      }
      if(options.ambiguousQuestion){
        occasion.presentation.summary="Which occasion should this outfit be assessed for?";
        occasion.presentation.explanation="Shopping and wedding are both stated. Please choose the occasion.";
        occasion.presentation.improvement="Clarify the occasion while retaining your confirmed clothing details.";
        occasion.review_assessment.request.fully_interpreted=false;
        occasion.review_assessment.request.unresolved=[{kind:"event_conflict",reason:"Choose the occasion"}];
      }
      return route.fulfill({json:{mode:"quick",exposure:"CPU intercepted response",human_validation_credit:0,feedback:wire.cases.A.assessment.e6,baseline:{text:"Unit summary",renderer:"Unit renderer"},candidate:{text:"CPU only",confirmed_facts:{},unconfirmed_details:{},wearer_declared_layers:body.layers,interpretations:[],known_requirements:[],policy_verification:"Unverified"},...(body.occasion_review?{occasion_feedback:occasion}:{})}});
    }
    return route.fulfill({status:422,json:{detail:"No unapproved browser request"}});
  });
  await page.goto(options.wrapper?"http://localhost:3000/outfit-review":"http://localhost:3000/outfit-review-pilot");await page.addScriptTag({path:options.production?productionBundle:options.wrapper?normalBundle:bundle});return calls;
}
async function upload(page:Page){
  await page.getByLabel("I have permission",{exact:false}).check();
  await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"cpu.png",mimeType:"image/png",buffer:Buffer.from("CPU HTTP double")});
  await page.getByRole("button",{name:"Upload reference photo",exact:true}).click();
  await expect(page.getByText("Photo saved privately",{exact:false})).toBeVisible();
}
async function permit(page:Page){await confirmRealPhoto(page);await page.getByLabel("My games are closed",{exact:false}).check();}
async function openAdvanced(page:Page){
  const advanced=page.getByText("Advanced settings",{exact:true});
  if(await advanced.count()&&!await advanced.locator('..').evaluate((e:HTMLDetailsElement)=>e.open))await advanced.click();
  const occasion=page.getByText("Optional occasion and requirements",{exact:true});
  if(await occasion.count()&&!await occasion.locator('..').evaluate((e:HTMLDetailsElement)=>e.open))await occasion.click();
  const appearance=page.getByText("Optional appearance settings",{exact:true});
  if(await appearance.count()&&await appearance.isVisible()&&!await appearance.locator('..').evaluate((e:HTMLDetailsElement)=>e.open))await appearance.click();
}
async function goal(page:Page){await page.getByLabel("My full outfit goal",{exact:true}).fill("Does my sporty outfit suit playing volleyball?");await openAdvanced(page);await page.getByLabel("Intended occasion (Unknown if not known)",{exact:true}).fill("Playing volleyball");}
function inventoryConfirmation(page:Page){return page.getByLabel(/I confirmed every|I reviewed the listed garments for the intended person/);}
async function confirmRealPhoto(page:Page){const old=page.getByLabel("This is my real example",{exact:false});if(await old.count())await old.check();else await expect(page.getByLabel("I have permission to use this real photo for outfit review.",{exact:true})).toBeChecked();}
async function confirmChoices(page:Page){const old=page.getByLabel("I checked these choices",{exact:false});if(await old.count())await old.check();}
async function confirms(page:Page){await inventoryConfirmation(page).check();const old=page.getByLabel("The full actual goal",{exact:false});if(await old.count())await old.check();}

test("explicit scan prefills unconfirmed proposals; corrections and missing shorts reach E14C",async({page})=>{
  const calls=await mount(page);await upload(page);
  expect(calls.some(c=>c.path.endsWith("/analyze"))).toBe(false);
  await expect(page.getByRole("button",{name:"Analyze outfit",exact:true})).toBeDisabled();
  await permit(page);await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await expect(page.getByText("AI found these clothes. Please check the details.",{exact:true})).toBeVisible();
  await expect(page.getByLabel("Garment ai1 category",{exact:true})).toHaveValue("jersey");
  await expect(inventoryConfirmation(page)).not.toBeChecked();
  await expect(page.getByRole("button",{name:"Analyze outfit",exact:true})).toBeDisabled();
  await page.getByRole("button",{name:"Remove ai2",exact:true}).click();
  const top=page.locator("article").filter({has:page.getByLabel("Garment ai1 category",{exact:true})});
  await top.getByLabel("Style certainty",{exact:true}).selectOption("observed");await top.getByLabel("Style values",{exact:false}).fill("sporty");
  await top.getByLabel("Colours values",{exact:false}).fill("black, red");
  await page.getByRole("button",{name:"Add garment",exact:true}).click();
  await page.getByLabel("Garment g2 category",{exact:true}).selectOption("shorts");
  const shorts=page.locator("article").filter({has:page.getByLabel("Garment g2 category",{exact:true})});
  for(const [field,value] of [["Colours","black"],["Pattern","plain"],["Style","sporty"]]){await shorts.getByLabel(field+" certainty",{exact:true}).selectOption("observed");await shorts.getByLabel(field+" values",{exact:false}).fill(value);}
  await goal(page);await page.getByLabel("Include occasion-aware styling feedback",{exact:true}).check();
  await page.getByLabel("Appearance I want for this occasion",{exact:true}).selectOption("sporty");
  await confirmChoices(page);await confirms(page);
  await page.getByRole("button",{name:"Review occasion suitability",exact:true}).click();
  await expect(page.getByText("Looks like a good option for the sporty look you want.",{exact:true})).toBeVisible();
  for(const name of ["Verdict","Why?","What could be better?"])await expect(page.getByRole("heading",{name,exact:true})).toBeVisible();
  const sent=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(sent.garments.map((g:any)=>g.category)).toEqual(["jersey","shorts"]);
  expect(sent.analysis_source).toMatchObject({observation_sha256:"d".repeat(64),reviewed:true});
  expect(sent.occasion_review.dress_code).toBeNull();expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(1);
});

test("pending scan shows progress and suppresses rapid duplicate requests",async({page})=>{
  const calls=await mount(page,{delay:true});await upload(page);await permit(page);
  await page.getByRole("button",{name:"Analyze outfit",exact:true}).evaluate((el:HTMLButtonElement)=>{el.click();el.click();});
  await expect(page.getByText("Analyzing outfit — safety checks and model inference… Please wait. Do not resubmit.",{exact:true})).toBeVisible();
  await expect(page.getByLabel("My full outfit goal",{exact:true})).toBeDisabled();
  await expect(page.getByText("Analysis completed",{exact:true})).toBeVisible();
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(1);
});

test("resource refusal preserves an edited manual draft and allows manual feedback",async({page})=>{
  const calls=await mount(page,{failure:true});await upload(page);await permit(page);
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await expect(page.getByRole("button",{name:"Analyze outfit",exact:true})).toBeDisabled();
  await page.getByLabel("Replace my current draft",{exact:false}).check();await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await expect(page.getByRole("alert")).toContainText("below8GiB");
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  await goal(page);await confirms(page);await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  await expect(page.getByRole("region",{name:"Quick preview results"})).toBeVisible();
  expect(calls.find(c=>c.path.endsWith("/evaluate"))!.body).not.toHaveProperty("analysis_source");
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(1);
});

test("replacement photo invalidates AI proposals and confirmations",async({page})=>{
  const calls=await mount(page);await upload(page);await permit(page);await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await expect(page.getByLabel("Garment ai1 category",{exact:true})).toBeVisible();await confirms(page);
  await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"new.png",mimeType:"image/png",buffer:Buffer.from("NEW CPU DOUBLE")});
  await expect(page.getByLabel("Garment ai1 category",{exact:true})).toHaveCount(0);
  await expect(inventoryConfirmation(page)).not.toBeChecked();
  await expect(page.getByLabel("This is my real example",{exact:false})).not.toBeChecked();
  await page.getByRole("button",{name:"Upload reference photo",exact:true}).click();
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("unknown");
  await expect(page.getByRole("button",{name:"Show quick preview",exact:true})).toBeDisabled();
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(1);
});

test("foreign-photo response cannot replace the current manual inventory",async({page})=>{
  await mount(page,{wrongPhoto:true});await upload(page);await permit(page);await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await expect(page.getByRole("alert")).toContainText("belongs to another photo");
  await expect(page.getByLabel("Garment ai1 category",{exact:true})).toHaveCount(0);
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("unknown");
});

test("AI layers stay unchecked and must be explicitly reviewed",async({page})=>{
  const calls=await mount(page,{layers:true});await upload(page);await permit(page);await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await expect(page.getByLabel("I confirm layer 1 is actually worn in this order.",{exact:true})).not.toBeChecked();
  await page.getByLabel("I confirm layer 1 is actually worn in this order.",{exact:true}).check();
  await goal(page);await confirms(page);await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  expect(calls.find(c=>c.path.endsWith("/evaluate"))!.body!.layers).toEqual([{over:"ai2",under:"ai1",wearer_confirmed:true}]);
});

test("ambiguous recognition falls back to manual entry without inventing a clean inventory",async({page})=>{
  await mount(page,{ambiguous:true});await upload(page);await permit(page);await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await expect(page.getByText("The people or garment identities were not clear enough",{exact:false})).toBeVisible();
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("unknown");
  await expect(page.getByLabel("Garment ai1 category",{exact:true})).toHaveCount(0);
});

test("recovering a lost response never overwrites newer manual corrections",async({page})=>{
  const calls=await mount(page,{networkLoss:true});await upload(page);await permit(page);await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await expect(page.getByRole("button",{name:"Check analysis status",exact:true})).toBeVisible();
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await page.getByRole("button",{name:"Check analysis status",exact:true}).click();
  await expect(page.getByText("Your manual edits were kept.",{exact:false})).toBeVisible();
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  await expect(page.getByLabel("Garment ai1 category",{exact:true})).toHaveCount(0);
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(1);
});

test("unavailable AI does not block manual entry and formal mode has no scan button",async({page})=>{
  const calls=await mount(page,{unavailable:true});await upload(page);await permit(page);
  await expect(page.getByText("Resource unavailable — AI analysis isn't enabled here.",{exact:false})).toBeVisible();
  await expect(page.getByRole("button",{name:"Analyze outfit",exact:true})).toBeDisabled();
  await expect(page.getByRole("button",{name:"Add garment",exact:true})).toBeEnabled();
  await page.getByLabel("Evaluation mode",{exact:true}).selectOption("formal");
  await expect(page.getByRole("button",{name:"Analyze outfit",exact:true})).toHaveCount(0);
  expect(calls.some(c=>c.path.endsWith("/analyze"))).toBe(false);
});

test("E16B prefills type proposals with Unknown attributes and requires explicit alternatives review",async({page})=>{
  const calls=await mount(page,{partial:true});await upload(page);await permit(page);
  await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await expect(page.getByLabel("Garment ai1 category",{exact:true})).toHaveValue("jersey");
  await expect(page.getByLabel("Garment ai2 category",{exact:true})).toHaveValue("shorts");
  await expect(page.getByLabel("Garment ai3 category",{exact:true})).toHaveValue("socks");
  await expect(page.getByText("AI proposed jersey; alternatives:",{exact:false})).toBeVisible();
  await expect(page.getByText("AI proposed shorts; alternatives: skirt.",{exact:false})).toBeVisible();
  await expect(page.getByText("The people or garment identities were not clear enough",{exact:false})).toHaveCount(0);
  for(const select of await page.getByLabel("Colours certainty",{exact:true}).all())await expect(select).toHaveValue("unknown");
  await goal(page);await confirms(page);
  await expect(page.getByRole("button",{name:"Show quick preview",exact:true})).toBeDisabled();
  await expect(page.getByText("Check each uncertain clothing type",{exact:false})).toBeVisible();
  await page.getByLabel("I reviewed the clothing type for ai1",{exact:false}).check();
  await page.getByLabel("I reviewed the clothing type for ai2",{exact:false}).check();
  await page.getByLabel("Garment ai2 category",{exact:true}).selectOption("skirt");
  await expect(page.getByLabel("I reviewed the clothing type for ai2",{exact:false})).not.toBeChecked();
  await page.getByLabel("I reviewed the clothing type for ai2",{exact:false}).check();
  await page.getByRole("button",{name:"Remove ai3",exact:true}).click();await confirms(page);
  await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  const sent=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(sent.analysis_source).toMatchObject({projection_version:"quick-photo-partial-proposals-e16b-0.1.0",category_reviews:[{id:"ai1",category:"jersey"},{id:"ai2",category:"skirt"}],reviewed:true});
  for(const garment of sent.garments)for(const field of ["colours","pattern","style"])expect(garment[field]).toEqual({state:"unknown",values:[]});
  expect(sent.garments.some((g:any)=>g.category==="footwear")).toBe(false);
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(1);
});

test("E16B Unknown is an explicit valid category-review outcome",async({page})=>{
  const calls=await mount(page,{partial:true});await upload(page);await permit(page);await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await page.getByLabel("Garment ai1 category",{exact:true}).selectOption("unknown");
  await page.getByLabel("I reviewed the clothing type for ai1",{exact:false}).check();
  await page.getByLabel("I reviewed the clothing type for ai2",{exact:false}).check();
  await goal(page);await confirms(page);await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  const sent=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(sent.garments[0].category).toBe("unknown");
  expect(sent.analysis_source.category_reviews[0]).toEqual({id:"ai1",category:"unknown"});
});

test("E16B removed alternative proposals do not need a spurious category confirmation",async({page})=>{
  const calls=await mount(page,{partial:true});await upload(page);await permit(page);await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await page.getByRole("button",{name:"Remove ai2",exact:true}).click();
  await page.getByLabel("I reviewed the clothing type for ai1",{exact:false}).check();
  await goal(page);await confirms(page);await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  expect(calls.find(c=>c.path.endsWith("/evaluate"))!.body!.analysis_source.category_reviews).toEqual([{id:"ai1",category:"jersey"}]);
});

test("E16B saved legacy refusal can be refreshed and explicitly imported without a second inference",async({page})=>{
  const calls=await mount(page,{partial:true,partialAfterRefresh:true});await upload(page);await permit(page);await page.getByRole("button",{name:"Analyze outfit",exact:true}).click();
  await expect(page.getByText("The people or garment identities were not clear enough",{exact:false})).toBeVisible();
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await page.getByRole("button",{name:"Refresh saved proposals (no inference)",exact:true}).click();
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  await expect(page.getByRole("button",{name:"Use saved AI proposals as draft (no inference)",exact:true})).toBeDisabled();
  await page.getByLabel("Replace my current draft with these saved AI proposals.",{exact:false}).check();
  await page.getByRole("button",{name:"Use saved AI proposals as draft (no inference)",exact:true}).click();
  await expect(page.getByLabel("Garment ai1 category",{exact:true})).toHaveValue("jersey");
  await expect(page.getByLabel("I reviewed the clothing type for ai1",{exact:false})).not.toBeChecked();
  expect(calls.filter(c=>c.path.endsWith("/analyze"))).toHaveLength(1);
  expect(calls.filter(c=>c.path.includes("/analysis/"))).toHaveLength(1);
});


test("modern cards show editable proposals immediately and final review is explicit",async({page})=>{
  const calls=await mount(page,{wrapper:true,modern:true,extraction:true});await upload(page);

  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  const upper=page.getByRole("article",{name:"Clothing item 1",exact:true}),lower=page.getByRole("article",{name:"Clothing item 2",exact:true});
  await expect(upper.getByLabel("Clothing type 1",{exact:true})).toHaveValue("top");
  await expect(lower.getByLabel("Clothing type 2",{exact:true})).toHaveValue("shorts");
  await expect(upper.getByLabel("Pattern for item 1",{exact:true})).toHaveValue("plain");
  await expect(lower.getByLabel("Sleeve length for item 2",{exact:true})).toHaveCount(0);
  await expect(upper.getByRole("button",{name:"Remove black from item 1",exact:true})).toBeVisible();
  await lower.getByRole("button",{name:"Remove red from item 2",exact:true}).click();
  await page.getByRole("button",{name:"Remove clothing item 3",exact:true}).click();
  await page.getByLabel("What would you like to know about your outfit?",{exact:true}).fill("Do these colours work together?");
  const confirm=page.getByLabel("I checked the clothes for the intended person",{exact:false});
  await expect(confirm).not.toBeChecked();await expect(page.getByRole("button",{name:"Review my outfit",exact:true})).toBeDisabled();
  await confirm.check();await page.getByRole("button",{name:"Review my outfit",exact:true}).click();
  await expect.poll(()=>calls.some(c=>c.path.endsWith("/evaluate"))).toBe(true);
  const body=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(body.garments[1].colours).toEqual({state:"observed",values:["black"]});
  expect(body.student1_source.garment_reviews.find((r:any)=>r.id==="student1-3").decision).toBe("removed_by_user");
  expect(body.occasion).toBe("");expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
  await expect(page.getByText("Informal unblinded preview",{exact:false})).not.toBeVisible();
});

test("modern Unknown action and category edits revoke confirmation without inventing a style",async({page})=>{
  await mount(page,{wrapper:true,modern:true});await upload(page);
  await page.getByLabel("Clothing type 1",{exact:true}).selectOption("shirt");
  await page.getByLabel("What would you like to know about your outfit?",{exact:true}).fill("How can I improve this outfit?");
  const item=page.getByRole("article",{name:"Clothing item 1",exact:true});
  await item.getByLabel("Style for item 1",{exact:true}).selectOption("casual");
  const confirm=page.getByLabel("I checked the clothes for the intended person",{exact:false});await confirm.check();
  await item.getByRole("button",{name:"Leave optional details Unknown",exact:true}).click();
  await expect(item.getByLabel("Style for item 1",{exact:true})).toHaveValue("");await expect(confirm).not.toBeChecked();
  await item.getByLabel("Clothing type 1",{exact:true}).selectOption("shorts");
  await expect(item.getByLabel("Sleeve length for item 1",{exact:true})).toHaveCount(0);
});

// Candidate responses are deterministic retained-inventory controls, not actual
// new NLP results. This verifies the normal React form and versioned rendering.
for(const [key,question] of [
 ["presentation","does this outfit look suitable for my academic presentation?"],
 ["volleyball","does this outfit look suitable for playing volleyball?"],
 ["colour","Do the colours of my outfit match?"],
 ["transformation","How can I make this outfit look more casual?"],
 ["prohibition","I need an outfit without trousers."]
] as const)test(`candidate ${key}: actual browser form, narrow scope and edit invalidation`,async({page})=>{
 const calls=await mount(page,{wrapper:true,modern:true,candidateVersion:true,candidateCase:key});await upload(page);
 await page.getByLabel("Clothing type 1",{exact:true}).selectOption("top");
 await page.getByLabel("Add colour to item 1",{exact:true}).selectOption("white");
 await page.getByLabel("Style for item 1",{exact:true}).selectOption("formal");
 await page.getByRole("button",{name:"Add garment",exact:true}).click();
 await page.getByLabel("Clothing type 2",{exact:true}).selectOption("trousers");
 await page.getByLabel("Add colour to item 2",{exact:true}).selectOption("black");
 await page.getByLabel("Style for item 2",{exact:true}).selectOption("formal");
 const goal=page.getByLabel("What would you like to know about your outfit?",{exact:true});await goal.fill(question);
 const confirm=page.getByLabel("I checked the clothes for the intended person",{exact:false});
 const submit=page.getByRole("button",{name:"Review my outfit",exact:true});
 await expect(submit).toBeDisabled();await confirm.check();await submit.click();
 const review=page.getByRole("region",{name:"Occasion suitability",exact:true});
 await expect(review.getByText(rendering.cases[key].presentation.summary,{exact:true})).toBeVisible();
 if(key==="colour"){
  await expect(review.getByRole("heading",{name:"Colour coordination",exact:true})).toBeVisible();
  for(const title of ["Style compatibility","Pattern compatibility","Occasion compatibility"])await expect(review.getByRole("heading",{name:title,exact:true})).toHaveCount(0);
 }
 if(key==="presentation"){
  await expect(review.getByRole("heading",{name:"Please clarify",exact:true})).toBeVisible();
  await expect(review.getByText("Are you giving this presentation or attending it?",{exact:true})).toBeVisible();
  await expect(review.locator("details")).not.toHaveAttribute("open");
 }
 const sent=calls.filter(c=>c.path.endsWith("/evaluate"));expect(sent).toHaveLength(1);
 expect(sent[0].body).toMatchObject({review_request_version:"outfit-review-request-1.1.0",goal:question,occasion:"",requirements:"",manual_confirmed:true});
 expect(sent[0].body!.occasion_review.goal_text).toBe(question);
 await goal.fill("Do these colours match?");await expect(confirm).not.toBeChecked();await expect(submit).toBeDisabled();
 await expect(page.getByRole("region",{name:"Quick preview results",exact:true})).toHaveCount(0);
 expect(calls.filter(c=>c.path.endsWith("/extract")||c.path.endsWith("/analyze"))).toHaveLength(0);
});

test("candidate capability mismatch fails closed without a review submission",async({page})=>{
 const calls=await mount(page,{wrapper:true,modern:true,candidateVersion:true,badCandidateVersion:true});
 await expect(page.getByRole("alert")).toContainText("versions do not match");
 await expect(page.getByRole("button",{name:"Review my outfit",exact:true})).toHaveCount(0);
 expect(calls.filter(c=>c.path.endsWith("/evaluate"))).toHaveLength(0);
});

test("normal current review persists, supports another question and never fetches history",async({page})=>{
 const calls=await mount(page,{wrapper:true,modern:true,candidateVersion:true,candidateCase:"colour"});
 const historyUI=/Saved reviews|Refresh saved reviews|Saved outfit review|Earlier saved reviews|Open earlier review|Earlier review sessions|Recorded feedback; expired photographs/;
 await expect(page.getByText(historyUI)).toHaveCount(0);
 await expect(page.getByRole("region",{name:"Saved outfit reviews",exact:true})).toHaveCount(0);
 await upload(page);await page.getByLabel("Clothing type 1",{exact:true}).selectOption("top");
 await page.getByLabel("Add colour to item 1",{exact:true}).selectOption("white");
 await page.getByRole("button",{name:"Add garment",exact:true}).click();
 await page.getByLabel("Clothing type 2",{exact:true}).selectOption("trousers");
 await page.getByLabel("Add colour to item 2",{exact:true}).selectOption("black");
 const goal=page.getByLabel("What would you like to know about your outfit?",{exact:true});
 const confirm=page.getByLabel("I checked the clothes for the intended person",{exact:false});
 const submit=page.getByRole("button",{name:"Review my outfit",exact:true});
 const current=page.getByRole("region",{name:"Quick preview results",exact:true});
 await goal.fill("Do the colours of my outfit match?");await confirm.check();await submit.click();
 await expect(current.getByText(rendering.cases.colour.presentation.summary,{exact:true})).toBeVisible();
 // UI-only disclosure and clock updates cannot replace the current result.
 await page.getByText("Advanced settings",{exact:true}).click();
 await expect(current.getByText(rendering.cases.colour.presentation.summary,{exact:true})).toBeVisible();
 await expect(current.getByText("Compare existing feedback",{exact:true})).toHaveCount(0);
 await expect(current.getByText("D2-style factual feedback",{exact:true})).toHaveCount(0);
 const first=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
 await goal.fill("Do these colours match?");await expect(confirm).not.toBeChecked();await expect(submit).toBeDisabled();await expect(current).toHaveCount(0);
 await expect(page.getByLabel("Clothing type 1",{exact:true})).toHaveValue("top");
 await expect(page.getByLabel("Clothing type 2",{exact:true})).toHaveValue("trousers");
 await confirm.check();await submit.click();
 await expect(current.getByText(rendering.cases.colour.presentation.summary,{exact:true})).toBeVisible();
 const reviews=calls.filter(c=>c.path.endsWith("/evaluate"));expect(reviews).toHaveLength(2);
 expect(reviews[1].body!.goal).toBe("Do these colours match?");
 expect(reviews[1].body!.occasion_review.goal_text).toBe(reviews[1].body!.goal);
 expect(reviews[1].body!.garments).toEqual(first.garments);
 expect(reviews[1].path).toBe(reviews[0].path);
 expect(calls.filter(c=>c.path.endsWith("/photos"))).toHaveLength(1);
 expect(calls.filter(c=>/\/(history|legacy|extract|analyze)$/.test(c.path))).toHaveLength(0);
 await expect(page.getByText(historyUI)).toHaveCount(0);
 // Starting a new upload clears the bound result and confirmation.
 await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"next.png",mimeType:"image/png",buffer:Buffer.from("second CPU-only upload control")});
 await expect(current).toHaveCount(0);await expect(confirm).not.toBeChecked();
});

test("disclosed extraction action polls serially and stops at completion",async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true,desktopAdmission:true,progress:true});
  page.on("dialog",()=>{throw new Error("Extraction must not open a dialog");});
  await upload(page);await confirmRealPhoto(page);
  await expect(page.getByText(/By clicking Extract clothes/)).toContainText("monitored desktop activity");
  await page.getByRole("button",{name:"Extract clothes",exact:true}).dblclick();
  await expect(page.getByText("Extraction completed",{exact:true})).toBeVisible({timeout:15000});
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
  // Status polling ends at the request ID. Crop/overlay fetches continue as
  // cards mount and are not status polls, even though they share the prefix.
  const statusReads=()=>calls.filter(c=>/\/extraction\/[^/]+$/.test(c.path));
  const reads=statusReads().length;
  await page.waitForTimeout(3500);
  expect(statusReads()).toHaveLength(reads);
  await expect(page.getByRole("button",{name:"Check extraction status",exact:true})).toHaveCount(0);
});

test("reload recovers a saved failure without extraction or polling",async({page})=>{
  const calls=await mount(page,{wrapper:true,extraction:true,extractionFailure:true});
  await upload(page);await confirmRealPhoto(page);
  await page.getByRole("button",{name:"Extract clothes",exact:true}).click();
  await expect(page.getByRole("alert",{name:"Extraction failed",exact:true})).toBeVisible();
  await page.reload();await page.addScriptTag({path:normalBundle});
  await expect(page.getByRole("alert",{name:"Extraction failed",exact:true})).toBeVisible();
  expect(calls.filter(c=>c.path.endsWith("/extract"))).toHaveLength(1);
  const reads=calls.filter(c=>c.path.includes("/extraction")).length;
  await page.waitForTimeout(3500);
  expect(calls.filter(c=>c.path.includes("/extraction"))).toHaveLength(reads);
  await expect(page.getByRole("button",{name:"Extract clothes",exact:true})).toBeDisabled();
});

for(const requestRevision of ["1.4.0","1.5.0"] as const)for(const [kind,question] of [
  ["ordinary","Is this outfit suitable for a job interview?"],
  ["combined","I'm going shopping and I want my colours to contrast."],
  ["ambiguous","Is this outfit suitable for shopping or a wedding?"],
  ["mandatory","I must not wear trousers."],
] as const)test(`request ${requestRevision} question-only ${kind} submission and stale annotation isolation`,async({page})=>{
  const calls=await mount(page,{wrapper:true,modern:true,request14:requestRevision==="1.4.0",request15:requestRevision==="1.5.0",ambiguousQuestion:kind==="ambiguous",candidateCase:kind==="mandatory"?"prohibition":"colour"});
  for(const label of ["Advanced settings","Intended occasion (Unknown if not known)","Known requirements (one per line; leave blank if unknown)","My colour goal","My saved-style goal","Appearance I want for this occasion","What do I know about the requirements?"]){
    await expect(page.getByText(label,{exact:true})).toHaveCount(0);
  }
  await upload(page);
  await page.getByLabel("Clothing type 1",{exact:true}).selectOption("top");
  await page.getByLabel("Add colour to item 1",{exact:true}).selectOption("white");
  await page.getByRole("button",{name:"Add garment",exact:true}).click();
  await page.getByLabel("Clothing type 2",{exact:true}).selectOption("trousers");
  await page.getByLabel("Add colour to item 2",{exact:true}).selectOption("black");
  const goal=page.getByLabel("What would you like to know about your outfit?",{exact:true});
  await goal.fill(question);
  // Simulate the tab draft produced by an older version's advanced controls.
  await page.evaluate(()=>{
    const key=Object.keys(sessionStorage).find(k=>k.startsWith("smart_wardrobe_review_draft_v1:"));
    if(!key)throw new Error("Draft key was not saved");
    const draft=JSON.parse(sessionStorage.getItem(key)!);
    Object.assign(draft,{occasion:"wedding",requirements:"formal",palette:"ambiguous",style:"intentional_contrast",
      colourDifference:true,occasionUse:"informal_physical_activity",footwearOutside:true,
      occasionChoice:{intended_style:"formal",requirements_state:"code_only",dress_code:"formal",confirmed:true}});
    sessionStorage.setItem(key,JSON.stringify(draft));
  });
  await page.reload();await page.addScriptTag({path:normalBundle});
  await expect(goal).toHaveValue(question);
  const confirm=page.getByLabel("I checked the clothes for the intended person",{exact:false});
  const submit=page.getByRole("button",{name:"Review my outfit",exact:true});
  await expect(submit).toBeDisabled();await confirm.check();await submit.click();
  await expect(page.getByRole("region",{name:"Quick preview results",exact:true})).toBeVisible();
  if(kind==="ambiguous")await expect(page.getByText("Which occasion should this outfit be assessed for?",{exact:true})).toBeVisible();
  if(kind==="mandatory")await expect(page.getByText(rendering.cases.prohibition.presentation.summary,{exact:true})).toBeVisible();
  const sent=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(sent).toMatchObject({review_request_version:`outfit-review-request-${requestRevision}`,goal:question,occasion:"",requirements:"",
    palette_goal:"not_requested",style_goal:"not_requested",manual_confirmed:true,
    occasion_review:{goal_text:question,occasion_text:"",requirements_text:"",intended_style:null,requirements_state:"none_known",dress_code:null,confirmed:true},
    preview_options:{intentional_colour_difference:false,occasion_use:"unspecified",occasion_use_source:null,footwear_outside_review:false}});
  expect(calls.filter(c=>/\/(extract|analyze)$/.test(c.path))).toHaveLength(0);
  await goal.fill(question+" Please explain.");
  await expect(confirm).not.toBeChecked();await expect(submit).toBeDisabled();
});
