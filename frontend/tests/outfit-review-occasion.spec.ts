/** Real React UI, intercepted HTTP only. No app servers or live requests. */
import { test, expect, type Page } from "@playwright/test";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { createRequire } from "node:module";
import wire from "./fixtures/pilot-occasion-demo.json";
import { friendlyOccasionCopy } from "../lib/occasion-feedback-copy";
import type { OccasionFeedback } from "../lib/outfit-review-pilot";

const copyA=friendlyOccasionCopy(wire.cases.A as unknown as OccasionFeedback);
const copyB=friendlyOccasionCopy(wire.cases.B as unknown as OccasionFeedback);

test("1.2 appearance copy retains qualified positive, priority conflict and no-score semantics",()=>{
  const value=JSON.parse(JSON.stringify(wire.cases.A));value.version="active-review-request-feedback-1.2.0";
  value.review_assessment={version:value.version,request:{version:"outfit-review-request-1.0.0"},appearance_evaluation:{version:"review-appearance-heuristics-1.0.0",scores:null}};
  value.presentation.summary="Yes—this works as an appearance choice";
  value.presentation.explanation="The plain piece balances the pattern under the stated guideline.";
  value.presentation.improvement="No major appearance change is needed for the criteria assessed.";
  const before=JSON.stringify(value),positive=friendlyOccasionCopy(value);
  expect(positive.verdict).toBe(value.presentation.summary);expect(positive.improvement).toBe(value.presentation.improvement);
  expect(JSON.stringify(value)).toBe(before);
  value.presentation.summary="A stated requirement conflicts with the confirmed outfit";
  expect(friendlyOccasionCopy(value).verdict).toBe(value.presentation.summary);
  expect(value.review_assessment.appearance_evaluation.scores).toBeNull();
});

test("occasion contrast wording and one-piece suggestion remain qualified",()=>{
  const value=JSON.parse(JSON.stringify(wire.cases.A));
  value.version="active-review-request-feedback-1.5.0";
  value.review_assessment={version:value.version,request:{version:"outfit-review-request-1.3.0"},appearance_evaluation:{version:"review-activity-category-appearance-1.0.0"}};
  value.presentation.summary="The outfit has an appearance contrast to consider for this occasion.";
  value.presentation.improvement="If you want the recorded smart-casual appearance, consider a shirt. This is a suggested type, not a verified item you own.";
  const before=JSON.stringify(value),copy=friendlyOccasionCopy(value);
  expect(copy.verdict).toBe("Your outfit does not fully match the suggested style for this occasion.");
  expect(copy.improvement).toContain("one possible change");
  expect(copy.improvement).toContain("not a verified item you own");
  expect(copy.improvement).toContain("suggested smart-casual style");
  expect(JSON.stringify(value)).toBe(before);
});

for(const version of ["active-review-request-feedback-1.0.0","active-review-request-feedback-1.0.1"]){
  test(`${version} preserves server requirement conflicts and unresolved material evidence`,()=>{
    const value=JSON.parse(JSON.stringify(wire.cases.A));
    value.version=version;
    value.review_assessment={version,request:{version:"outfit-review-request-1.0.0"}};
    value.presentation={...value.presentation,
      summary:"A stated requirement conflicts with the confirmed details",
      explanation:"The shorts conflict with your stated prohibition. Cotton remains unresolved.",
      improvement:"Check the stated requirement before changing clothes. No replacement has been verified.",
      uncertainties:["Material evidence is unavailable; Unknown does not establish cotton."]};
    const result=friendlyOccasionCopy(value);
    expect(result.verdict).toBe(value.presentation.summary);
    expect(result.why).toBe(value.presentation.explanation);
    expect(result.improvement).toBe(value.presentation.improvement);
    expect(result.thingsToKnow).toEqual(value.presentation.uncertainties);
    expect(result.why).not.toContain("outfit_recommendation");
  });
}

let bundle:string;
test.beforeAll(async()=>{
  const root=path.resolve(__dirname,".."),temp=mkdtempSync(path.join(tmpdir(),"wardrobe-occasion-ui-")),loader=path.join(temp,"loader.cjs"),entry=path.join(temp,"entry.tsx");
  writeFileSync(loader,`const ts=require(${JSON.stringify(require.resolve("typescript"))});module.exports=function(source){return ts.transpileModule(source,{compilerOptions:{jsx:ts.JsxEmit.ReactJSX,module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2020}}).outputText;};`);
  writeFileSync(entry,`import React from "react";import {createRoot} from "react-dom/client";import Pilot from ${JSON.stringify(path.join(root,"components/OutfitReviewPilot"))};createRoot(document.getElementById("app")!).render(<Pilot/>);`);
  const webpack=createRequire(path.join(root,"package.json"))("next/dist/compiled/webpack/webpack").webpack;
  await new Promise<void>((resolve,reject)=>webpack({mode:"development",devtool:false,entry,output:{path:temp,filename:"pilot.js"},resolve:{extensions:[".ts",".tsx",".js"],alias:{"@":root},modules:[path.join(root,"node_modules"),"node_modules"]},module:{rules:[{test:/\.tsx?$/,exclude:/node_modules/,use:loader}]},plugins:[new webpack.DefinePlugin({"process.env.NEXT_PUBLIC_API_URL":"undefined"})]},(e:Error|null,s:{hasErrors:()=>boolean;toString:()=>string})=>e||s.hasErrors()?reject(e??new Error(s.toString())):resolve()));
  bundle=path.join(temp,"pilot.js");
});
const status={examples:0,enrolled_reviewer_declarations:0,part_a_submissions:0,part_b_submissions:0,released_outputs:0,human_validation_passed:false,data_collection_complete:false,missing_inputs:{real_examples:4},reviewers:[],cases:["REAL-DEV-01"]};
async function mount(page:Page,options:{older?:boolean;demoError?:boolean;delay?:boolean;uncertain?:"requirements"|"styles"}={}) {
  const calls:{path:string;body:Record<string,unknown>|null}[]=[];
  await page.addInitScript(()=>sessionStorage.setItem("smart_wardrobe_access_token","DISPOSABLE_BROWSER_DOUBLE"));
  await page.route("**/*",async route=>{
    const req=route.request(),url=new URL(req.url());
    if(url.pathname==="/outfit-review-pilot")return route.fulfill({contentType:"text/html",body:'<!doctype html><div id="app"></div>'});
    if(!url.pathname.startsWith("/api/v1/outfit-review-pilot"))return route.abort();
    expect(req.headers().authorization).toBe("Bearer DISPOSABLE_BROWSER_DOUBLE");
    const body=req.headers()["content-type"]?.includes("application/json")?req.postDataJSON():null;
    calls.push({path:url.pathname,body});
    if(url.pathname.endsWith("/capabilities"))return route.fulfill({json:{enabled:true,quick_feedback_version:"quick-outfit-relationships-e6-0.1.0",...(!options.older?{occasion_feedback_version:"interactive-occasion-pilot-e14b-0.1.0"}:{})}});
    if(url.pathname.endsWith("/occasion-demo/image")||url.pathname.endsWith("/photos/unitphoto"))return route.fulfill({contentType:"image/png",body:Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j3U0AAAAASUVORK5CYII=","base64")});
    if(url.pathname.endsWith("/occasion-demo"))return route.fulfill({json:wire.catalog});
    if(url.pathname.endsWith("/occasion-demo/evaluate")){
      if(options.delay)await new Promise(resolve=>setTimeout(resolve,300));
      if(options.demoError)return route.fulfill({status:422,json:{detail:"Verified demo source is unavailable; your selection is preserved."}});
      const value=JSON.parse(JSON.stringify(wire.cases[body.scenario_id as "A"|"B"]));
      if(options.uncertain==="requirements"){
        value.assessment.styling_assessment="unresolved_stated_requirements";
        value.assessment.appearance_comparison.unresolved_additional_requirements=["Unit conflicting requirements, not a real user submission"];
      }
      if(options.uncertain==="styles"){
        value.assessment.styling_assessment="unresolved";value.assessment.appearance_comparison.truth=null;
        for(const g of value.assessment.inventory)g.style={state:"unknown",values:[]};
      }
      return route.fulfill({json:value});
    }
    if(url.pathname.endsWith("/photos"))return route.fulfill({json:{id:"unitphoto"}});
    if(url.pathname.endsWith("/evaluate"))return route.fulfill({json:body?.mode==="formal"?{mode:"formal",status}:{mode:"quick",exposure:"Unit preview",human_validation_credit:0,feedback:wire.cases.A.assessment.e6,baseline:{text:"Unit source projection",renderer:"Unit fixture"},candidate:{text:"Unit candidate",confirmed_facts:{},unconfirmed_details:{},wearer_declared_layers:[],interpretations:[],policy_verification:"Unverified",known_requirements:[]},...(body?.occasion_review?{occasion_feedback:wire.cases.B}:{})}});
    if(url.pathname.endsWith("/formal"))return route.fulfill({json:status});
    return route.fulfill({status:422,json:{detail:"No unapproved request in browser test"}});
  });
  await page.goto("http://localhost:3000/outfit-review-pilot");await page.addScriptTag({path:bundle});return calls;
}
async function real(page:Page){
  await page.getByLabel("I have permission",{exact:false}).check();
  await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"unit.png",mimeType:"image/png",buffer:Buffer.from("CPU browser double; decoder tested separately")});
  await page.getByRole("button",{name:"Upload reference photo",exact:true}).click();
  await page.getByLabel("My full outfit goal",{exact:true}).fill("Does my outfit suit this meeting?");
  await page.getByLabel("Intended occasion (Unknown if not known)",{exact:true}).fill("Company networking dinner");
  await page.getByLabel("This is my real example",{exact:false}).check();
}
async function confirmReal(page:Page){await page.getByLabel("I confirmed every",{exact:false}).check();await page.getByLabel("The full actual goal",{exact:false}).check();}

test("switch demo A/B without changing inventory or requiring a false genuine-photo assertion",async({page})=>{
  const calls=await mount(page);await page.getByLabel("Review source",{exact:true}).selectOption("demo");
  await expect(page.getByRole("heading",{name:"Synthetic development example — not a real wearer submission.",exact:true})).toBeVisible();
  await expect(page.getByLabel("This is my real example",{exact:false})).toHaveCount(0);
  const inventory=await page.getByRole("heading",{name:"Same outfit in both scenarios"}).locator("..").innerText();
  await page.getByRole("button",{name:"Review this occasion",exact:true}).click();
  await expect(page.getByText(copyA.verdict,{exact:true})).toBeVisible();
  for(const name of ["Verdict","Why?","What could be better?"])await expect(page.getByRole("heading",{name,exact:true})).toBeVisible();
  const review=page.getByRole("region",{name:"Occasion suitability",exact:true});
  await expect(review.getByText(copyA.thingsToKnow[0],{exact:true})).not.toBeVisible();
  await review.getByText("Things to know",{exact:true}).click();
  await expect(review.getByText(copyA.thingsToKnow[0],{exact:true})).toBeVisible();
  await page.getByLabel("Demonstration scenario",{exact:true}).selectOption("B");
  await expect(page.getByRole("region",{name:"Occasion suitability",exact:true})).toHaveCount(0);
  await page.getByRole("button",{name:"Review this occasion",exact:true}).click();
  await expect(page.getByText(copyB.verdict,{exact:true})).toBeVisible();
  await expect(page.getByText(copyB.improvement,{exact:true})).toBeVisible();
  expect(await page.getByRole("heading",{name:"Same outfit in both scenarios"}).locator("..").innerText()).toBe(inventory);
  await page.getByText("Compare existing E6 feedback",{exact:true}).click();
  await expect(page.getByRole("heading",{name:"Occasion",exact:true})).toBeVisible();
  expect(calls.filter(c=>c.path.endsWith("/occasion-demo/evaluate")).map(c=>c.body)).toEqual([{scenario_id:"A"},{scenario_id:"B"}]);
  expect(calls.some(c=>c.path.includes("/photos")||c.path.includes("/formal"))).toBe(false);
});

test("pending CPU review prevents duplicate submits and scenario changes",async({page})=>{
  const calls=await mount(page,{delay:true});await page.getByLabel("Review source",{exact:true}).selectOption("demo");
  const button=page.getByRole("button",{name:"Review this occasion",exact:true});await expect(button).toBeVisible();
  await button.evaluate((el:HTMLButtonElement)=>{el.click();el.click();});
  await expect(page.getByLabel("Demonstration scenario",{exact:true})).toBeDisabled();
  await expect(page.getByText(copyA.verdict,{exact:true})).toBeVisible();
  expect(calls.filter(c=>c.path.endsWith("/occasion-demo/evaluate"))).toHaveLength(1);
});

test("demo failure is actionable without auto retry or loss of real input",async({page})=>{
  const calls=await mount(page,{demoError:true});await real(page);
  await page.getByLabel("Review source",{exact:true}).selectOption("demo");
  await page.getByLabel("Demonstration scenario",{exact:true}).selectOption("B");
  await page.getByRole("button",{name:"Review this occasion",exact:true}).click();
  await expect(page.getByRole("alert")).toContainText("Verified demo source is unavailable");
  await expect(page.getByLabel("Demonstration scenario",{exact:true})).toHaveValue("B");
  expect(calls.filter(c=>c.path.endsWith("/occasion-demo/evaluate"))).toHaveLength(1);
  await page.getByLabel("Review source",{exact:true}).selectOption("real");
  await expect(page.getByLabel("My full outfit goal",{exact:true})).toHaveValue("Does my outfit suit this meeting?");
});

test("real review binds explicit choices and edits revoke confirmation",async({page})=>{
  const calls=await mount(page);await real(page);
  await page.getByLabel("Known requirements (one per line; leave blank if unknown)",{exact:true}).fill("Smart casual");
  await page.getByLabel("Include occasion-aware styling feedback",{exact:true}).check();
  await page.getByLabel("Appearance I want for this occasion",{exact:true}).selectOption("casual");
  await page.getByLabel("What do I know about the requirements?",{exact:true}).selectOption("code_only");
  await page.getByLabel("Explicit dress code",{exact:true}).selectOption("smart_casual");
  await page.getByLabel("I checked these choices",{exact:false}).check();await confirmReal(page);
  await page.getByRole("button",{name:"Review occasion suitability",exact:true}).click();
  await expect(page.getByText(copyB.verdict,{exact:true})).toBeVisible();
  expect(calls.find(c=>c.path.endsWith("/photos/unitphoto/evaluate"))!.body!.occasion_review).toMatchObject({goal_text:"Does my outfit suit this meeting?",occasion_text:"Company networking dinner",requirements_text:"Smart casual",requirements_state:"code_only",dress_code:"smart_casual",confirmed:true});
  await page.getByLabel("Intended occasion (Unknown if not known)",{exact:true}).fill("Another event");
  await expect(page.getByLabel("I checked these choices",{exact:false})).not.toBeChecked();
  await expect(page.getByRole("button",{name:"Review occasion suitability",exact:true})).toBeDisabled();
});

test("unresolved choices stay Unknown and formal requests omit occasion review",async({page})=>{
  const calls=await mount(page);await real(page);
  await page.getByLabel("Include occasion-aware styling feedback",{exact:true}).check();
  await page.getByLabel("What do I know about the requirements?",{exact:true}).selectOption("unresolved");
  await expect(page.getByLabel("Explicit dress code",{exact:true})).toHaveCount(0);
  await page.getByLabel("I checked these choices",{exact:false}).check();await confirmReal(page);
  await page.getByLabel("Evaluation mode",{exact:true}).selectOption("formal");
  await expect(page.getByLabel("Include occasion-aware styling feedback",{exact:true})).toHaveCount(0);
  await page.getByLabel("This example has not previously",{exact:false}).check();
  await page.getByRole("button",{name:"Register formal example",exact:true}).click();
  expect(calls.find(c=>c.path.endsWith("/photos/unitphoto/evaluate"))!.body).not.toHaveProperty("occasion_review");
});

test("older backend keeps original Quick Preview and explains unavailable new view",async({page})=>{
  const calls=await mount(page,{older:true});await real(page);await confirmReal(page);
  await expect(page.getByText("The occasion-aware view needs the updated backend loaded.",{exact:false})).toBeVisible();
  await expect(page.getByLabel("Include occasion-aware styling feedback",{exact:true})).toHaveCount(0);
  await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  expect(calls.find(c=>c.path.endsWith("/photos/unitphoto/evaluate"))!.body).not.toHaveProperty("occasion_review");
});

for(const uncertain of ["requirements","styles"] as const)test(`essential ${uncertain} uncertainty stays visible without expanding details`,async({page})=>{
  await mount(page,{uncertain});await page.getByLabel("Review source",{exact:true}).selectOption("demo");
  await page.getByRole("button",{name:"Review this occasion",exact:true}).click();
  const review=page.getByRole("region",{name:"Occasion suitability",exact:true});
  await expect(review.getByText("I'm not sure yet.",{exact:true})).toBeVisible();
  await expect(review.getByText(uncertain==="requirements"?/requirements are unclear, conflicting/:/garment styles still need confirming/)).toBeVisible();
  await expect(review.getByText(copyA.thingsToKnow[0],{exact:true})).not.toBeVisible();
});

test("active partial appearance is visibly scoped and preserves server decisions",()=>{
  const value=structuredClone(wire.cases.A);
  value.version="active-review-partial-appearance-1.0.0";
  Object.assign(value,{partial_appearance:{state:"partial",overall_suitability:null,rule:"jersey-shorts-active-sport-appearance-v1"}});
  value.presentation.summary="A sporty appearance, with limits";
  value.presentation.explanation="The confirmed categories support a sporty appearance, not an overall suitability verdict.";
  value.presentation.improvement="No clothing change is established by this check.";
  value.presentation.uncertainties=["No physical suitability or dress-code compliance has been verified."];
  const before=JSON.stringify(value),copy=friendlyOccasionCopy(value as unknown as OccasionFeedback);
  expect(copy.verdict).toBe(value.presentation.summary);expect(copy.why).toContain("not an overall");
  expect(copy.thingsToKnow).toContain(value.presentation.uncertainties[0]);expect(JSON.stringify(value)).toBe(before);
});

test("wording does not mutate server decisions or produce unconditional yes/no",()=>{
  for(const value of [wire.cases.A,wire.cases.B]){
    const before=JSON.stringify(value),result=friendlyOccasionCopy(value as unknown as OccasionFeedback);
    expect(JSON.stringify(value)).toBe(before);
    expect(result.verdict).not.toMatch(/^(Yes|No)[,!]/);
    expect([result.verdict,result.why,result.improvement].join(" ")).not.toMatch(/plausible appearance|known style labels|styling direction you confirmed|requirement comparison|recorded colour|No specific clothing change is indicated/i);
  }
});

test("unsupported or inconsistent assessment data cannot get a positive verdict",()=>{
  for(const change of ["missing","inconsistent","unknown_occasion"]){
    const value=JSON.parse(JSON.stringify(wire.cases.A));
    if(change==="missing")delete value.assessment.appearance_comparison;
    if(change==="inconsistent")value.assessment.styling_assessment="recorded_requirement_mismatch";
    if(change==="unknown_occasion")value.assessment.scenario.occasion="Unknown";
    expect(friendlyOccasionCopy(value).verdict).toBe("I'm not sure yet.");
  }
});

test("unknown styles cannot be hidden behind a positive status",()=>{
  const value=JSON.parse(JSON.stringify(wire.cases.A));value.assessment.inventory[0].style={state:"unknown",values:[]};
  expect(friendlyOccasionCopy(value).verdict).toBe("I'm not sure yet.");
});

test("no source suggestion means no invented clothing replacement",()=>{
  const value=JSON.parse(JSON.stringify(wire.cases.B));value.assessment.suggestions=[];
  const result=friendlyOccasionCopy(value);
  expect(result.improvement).not.toContain("shirt");expect(result.improvement).toContain("no verified alternative");
  expect(copyA.improvement).toContain("keep this combination");
});

test("partial known mismatch keeps unknown garment styles prominent",()=>{
  const value=JSON.parse(JSON.stringify(wire.cases.B));value.assessment.inventory[1].style={state:"unknown",values:[]};
  const result=friendlyOccasionCopy(value);
  expect(result.verdict).toContain("may");expect(result.importantUncertainty).toContain("partial review");
});

test("noncasual mismatches are not described as automatically too casual",()=>{
  const value=JSON.parse(JSON.stringify(wire.cases.B));for(const g of value.assessment.inventory)g.style={state:"observed",values:["formal"]};
  expect(friendlyOccasionCopy(value).verdict).toBe("It may not match the smart-casual look requested.");
});

test("E15 partial alignment binds each style to its actual garments",()=>{
  const value=JSON.parse(JSON.stringify(wire.cases.B));
  value.assessment.inventory[0].category="shirt";
  value.assessment.inventory[0].style={state:"observed",values:["smart_casual"]};
  value.assessment.fixture_references["item1.category"].raw_fixture.category="shirt";
  const lower=value.assessment.inventory[1];
  value.assessment.suggestions[0].garment_id=lower.id;
  value.assessment.suggestions[0].source_evidence=["item2.style"];
  const before=JSON.stringify(value),result=friendlyOccasionCopy(value);
  expect(result.why).toBe("The shirt is described as smart-casual; the cargo trousers and sneakers are described as casual. You specified smart-casual for “Company networking dinner”.");
  expect(result.verdict).toBe("It may not match the smart-casual look requested.");
  expect(result.improvement).toContain("instead of the cargo trousers");
  expect(result.improvement).toContain("one change may not be enough");
  expect(JSON.stringify(value)).toBe(before);
});

test("E15 approved A/B wording remains exact and no change is forced",()=>{
  expect(copyA).toMatchObject({verdict:"Looks like a good option for the casual look you want.",
    why:"The T-shirt, cargo trousers and sneakers share the casual look you want for “Relaxed casual café meetup with friends”.",
    improvement:"You can keep this combination for that look; there's no clear reason to change a piece based on the details provided."});
  expect(copyB).toMatchObject({verdict:"It may be too casual for the smart-casual request.",
    why:"The T-shirt, cargo trousers and sneakers are described as casual. You specified smart-casual for “Company networking dinner”.",
    improvement:"You could explore a shirt with a smart-casual look instead of the T-shirt. Check it with the rest of the outfit; one change may not be enough."});
});

test("E15 one matching garment plus unknown others cannot align the whole outfit",()=>{
  const value=JSON.parse(JSON.stringify(wire.cases.A));
  value.assessment.styling_assessment="unresolved";
  value.assessment.appearance_comparison.truth=null;
  value.assessment.inventory[1].style={state:"uncertain",values:["casual","smart_casual"]};
  value.assessment.inventory[2].style={state:"unknown",values:[]};
  const result=friendlyOccasionCopy(value);
  expect(result.verdict).toBe("I'm not sure yet.");
  expect(result.why).toContain("Some garment styles still need confirming");
  expect(result.improvement).not.toContain("instead of");
});


test("submission version check preserves the original legacy shape and rejects incomplete modern pairs",async()=>{
  const {reviewerCapabilitiesMatch:match}=await import("../lib/occasion-feedback-copy");
  expect(match("outfit-review-request-1.0.0",undefined)).toBe(true);
  expect(match("outfit-review-request-1.2.5",undefined)).toBe(false);
  expect(match("outfit-review-request-1.2.4","active-review-request-feedback-1.4.5")).toBe(false);
  expect(match("outfit-review-request-1.2.5","active-review-request-feedback-1.4.5")).toBe(true);
  expect(match("outfit-review-request-1.3.1","active-review-request-feedback-1.5.1")).toBe(true);
  expect(match("outfit-review-request-1.3.0","active-review-request-feedback-1.5.1")).toBe(false);
  expect(match(undefined,undefined)).toBe(false);
});
