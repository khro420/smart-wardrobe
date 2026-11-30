/** CPU-only browser tests: bundle the real client, intercept all HTTP, no server. */
import { test, expect, type Page } from "@playwright/test";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { createRequire } from "node:module";

let bundle:string;
test.beforeAll(async()=>{
  const root=path.resolve(__dirname,".."),temp=mkdtempSync(path.join(tmpdir(),"wardrobe-pilot-ui-"));
  const loader=path.join(temp,"loader.cjs"),entry=path.join(temp,"entry.tsx");
  writeFileSync(loader,`const ts=require(${JSON.stringify(require.resolve("typescript"))}); module.exports=function(source){return ts.transpileModule(source,{compilerOptions:{jsx:ts.JsxEmit.ReactJSX,module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2020}}).outputText;};`);
  writeFileSync(entry,`import React from "react";import {createRoot} from "react-dom/client";import Pilot from ${JSON.stringify(path.join(root,"components/OutfitReviewPilot"))};createRoot(document.getElementById("app")!).render(<Pilot/>);`);
  const webpack=createRequire(path.join(root,"package.json"))("next/dist/compiled/webpack/webpack").webpack;
  await new Promise<void>((resolve,reject)=>webpack({mode:"development",devtool:false,entry,
    output:{path:temp,filename:"pilot.js"},resolve:{extensions:[".ts",".tsx",".js"],alias:{"@":root},modules:[path.join(root,"node_modules"),"node_modules"]},
    module:{rules:[{test:/\.tsx?$/,exclude:/node_modules/,use:loader}]},
    plugins:[new webpack.DefinePlugin({"process.env.NEXT_PUBLIC_API_URL":"undefined"})],
  },(error:Error|null,stats:{hasErrors:()=>boolean;toString:()=>string})=>{if(error||stats.hasErrors())reject(error??new Error(stats.toString()));else resolve();}));
  bundle=path.join(temp,"pilot.js");
});

const result={mode:"quick",exposure:"Informal unblinded development preview",human_validation_credit:0,baseline:{text:"Recorded outfit: white shirt [g1].",renderer:"D2-style projection; not historical D2"},candidate:{text:"Research only",confirmed_facts:{"item1.colours":{garment_ids:["g1"],value:["white"]}},unconfirmed_details:{"item1.style":{garment_ids:["g1"],state:"unknown",value:[]}},wearer_declared_layers:[],interpretations:[{criterion_id:"palette_goal_cohesion",status:"unresolved",explanation:"No colour-harmony rule is established.",missing_information:["No approved palette policy"]}],policy_verification:"Context unverified",known_requirements:[]}};
const status={examples:1,enrolled_reviewer_declarations:0,part_a_submissions:0,part_b_submissions:0,released_outputs:0,human_validation_passed:false,data_collection_complete:false,missing_inputs:{real_examples:3,reviewer_declarations:2,part_a_submissions:8,part_b_submissions:8},reviewers:[],cases:["REAL-DEV-01"]};
async function mount(page:Page,options:{enabled?:boolean;refuse?:boolean;e5?:boolean;e6?:boolean}={}) {
  const calls:{path:string;body:Record<string,unknown>|null}[]=[];
  const quickVersion=options.e6?"quick-outfit-relationships-e6-0.1.0":"quick-outfit-relationships-e5-0.1.0";
  await page.addInitScript(()=>sessionStorage.setItem("smart_wardrobe_access_token","DISPOSABLE_BROWSER_DOUBLE"));
  await page.route("**/*",async route=>{
    const request=route.request(),url=new URL(request.url());
    if(!url.pathname.startsWith("/api/v1/outfit-review-pilot")){
      if(url.pathname==="/outfit-review-pilot")return route.fulfill({contentType:"text/html",body:'<!doctype html><html><body><div id="app"></div></body></html>'});
      return route.abort();
    }
    expect(request.headers()["authorization"]).toBe("Bearer DISPOSABLE_BROWSER_DOUBLE");
    let body=null;if(request.headers()["content-type"]?.includes("application/json"))body=request.postDataJSON();
    calls.push({path:url.pathname,body});
    if(url.pathname.endsWith("/capabilities"))return route.fulfill({json:{enabled:options.enabled!==false,cpu_only:true,...(options.e5||options.e6?{quick_feedback_version:quickVersion}:{})}});
    if(request.method()==="GET"&&url.pathname.endsWith("/photos/unitphoto"))return route.fulfill({contentType:"image/png",body:Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j3U0AAAAASUVORK5CYII=","base64")});
    if(url.pathname.endsWith("/photos"))return route.fulfill({json:{id:"unitphoto"}});
    if(url.pathname.endsWith("/evaluate")){
      if(options.refuse)return route.fulfill({status:409,json:{detail:"This photograph was already exposed. Use a new formal example."}});
      return route.fulfill({json:body?.mode==="formal"?{mode:"formal",status}:options.e5||options.e6?{...result,feedback:{version:quickVersion,human_validated:false,sections:[
        {id:"colour",title:"Colour coordination",status:"unresolved",text:"There are not enough confirmed garment colours to explain how the pieces relate.",evidence_ids:[],garment_ids:["g1"]},
        {id:"style",title:"Style",status:"not_requested",text:"No explicit style goal was selected.",evidence_ids:[],garment_ids:[]},
        {id:"occasion",title:"Occasion",status:"context_unverified",text:"No dress-code compliance is established.",evidence_ids:[],garment_ids:[]},
        {id:"improvements",title:"Possible improvements",status:"no_change_justified",text:"No specific clothing change is justified by the available evidence.",evidence_ids:[],garment_ids:[]}
      ],limitations:["Not proven attractiveness."],source_references:{}}}:result});
    }
    if(url.pathname.endsWith("/release"))return route.fulfill({status:422,json:{detail:"Need two genuinely enrolled reviewers before output release"}});
    if(url.pathname.endsWith("/reviewers"))return route.fulfill({json:{...status,enrolled_reviewer_declarations:1,reviewers:[{reviewer_id:body?.reviewer_id,person_ref:body?.person_ref}]}});
    if(url.pathname.endsWith("/formal"))return route.fulfill({json:status});
    return route.fulfill({status:422,json:{detail:"Incomplete independent submission"}});
  });
  await page.goto("http://localhost:3000/outfit-review-pilot");await page.addScriptTag({path:bundle});
  return calls;
}
async function fill(page:Page) {
  await page.getByLabel("I have permission",{exact:false}).check();
  await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"test-double.png",mimeType:"image/png",buffer:Buffer.from("unit browser fixture; backend decoding tested separately")});
  await page.getByRole("button",{name:"Upload reference photo",exact:true}).click();
  await expect(page.getByText("Photo saved privately",{exact:false})).toBeVisible();
  await page.getByLabel("My full outfit goal",{exact:true}).fill("I want to compare my actual outfit colours.");
  await page.getByLabel("Intended occasion (Unknown if not known)",{exact:true}).fill("Library");
  await page.getByLabel("Garment g1 category",{exact:true}).selectOption("shirt");
  await page.getByLabel("Colours certainty",{exact:true}).selectOption("observed");
  await page.getByLabel("Colours values",{exact:false}).fill("white");
  await page.getByLabel("I confirmed every",{exact:false}).check();
  await page.getByLabel("The full actual goal",{exact:false}).check();
  await page.getByLabel("This is my real example",{exact:false}).check();
}

test("default-off screen does not upload or evaluate",async({page})=>{
  const calls=await mount(page,{enabled:false});
  await expect(page.getByRole("heading",{name:"Local pilot unavailable"})).toBeVisible();
  await expect(page.getByRole("button",{name:"Upload reference photo"})).toHaveCount(0);
  expect(calls).toHaveLength(1);
});
test("manual quick preview preserves Unknown, full goal and separate research judgments",async({page})=>{
  const calls=await mount(page);await fill(page);
  await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  await expect(page.getByRole("region",{name:"Quick preview results"})).toBeVisible();
  await expect(page.getByText("No colour-harmony rule is established.",{exact:true})).toBeVisible();
  await expect(page.getByText("No layering conclusion is available.",{exact:true})).toBeVisible();
  const sent=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(sent.goal).toBe("I want to compare my actual outfit colours.");
  expect(sent).not.toHaveProperty('preview_options'); // older backend stays usable
  expect(sent).toMatchObject({mode:"quick",manual_confirmed:true,garments:[{id:"g1",category:"shirt",role:"upper",colours:{state:"observed",values:["white"]},style:{state:"unknown",values:[]},pattern:{state:"unknown",values:[]}}],layers:[]});
  expect(calls.some(c=>/analy|feedback|qwen|outfit-reviews\//.test(c.path))).toBe(false);
});
test("fact edits revoke confirmation; uncertain alternatives remain editable",async({page})=>{
  await mount(page);await fill(page);
  await page.getByLabel("Colours certainty",{exact:true}).selectOption("uncertain");
  await page.getByLabel("Colours values",{exact:false}).fill("blue, grey");
  await expect(page.getByRole("button",{name:"Show quick preview",exact:true})).toBeDisabled();
  await expect(page.getByLabel("I confirmed every",{exact:false})).not.toBeChecked();
  await expect(page.getByLabel("Colours values",{exact:false})).toHaveValue("blue, grey");
  await page.getByLabel("Colours certainty",{exact:true}).selectOption("unknown");
  await expect(page.getByLabel("Colours values",{exact:false})).toHaveCount(0);
});
test("formal intake shows incomplete study and no early E3 output",async({page})=>{
  const calls=await mount(page);await fill(page);
  await page.getByLabel("Evaluation mode",{exact:true}).selectOption("formal");
  await page.getByLabel("This example has not previously",{exact:false}).check();
  await page.getByRole("button",{name:"Register formal example",exact:true}).click();
  await expect(page.getByText("Human validation: not established.",{exact:false})).toBeVisible();
  await expect(page.getByRole("region",{name:"Quick preview results"})).toHaveCount(0);
  await page.getByRole("button",{name:"Release comparison after both Part As",exact:true}).click();
  await expect(page.getByRole("alert")).toHaveText("Need two genuinely enrolled reviewers before output release");
  expect(calls.filter(c=>c.path.endsWith("/evaluate"))).toHaveLength(1);
  expect(calls.some(c=>c.path.endsWith("/submissions"))).toBe(false);
});
test("refusal preserves the photo, garment edits and original goal",async({page})=>{
  await mount(page,{refuse:true});await fill(page);
  await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  await expect(page.getByRole("alert")).toContainText("already exposed");
  await expect(page.getByLabel("My full outfit goal",{exact:true})).toHaveValue("I want to compare my actual outfit colours.");
  await expect(page.getByLabel("Garment g1 category",{exact:true})).toHaveValue("shirt");
  await expect(page.getByRole("button",{name:"Show quick preview",exact:true})).toBeEnabled();
});

test("wearer participation stays explicit and creates no reviewer judgments",async({page})=>{
  const calls=await mount(page);
  await page.getByLabel("Evaluation mode",{exact:true}).selectOption("formal");
  await page.getByText("Register an actual consenting reviewer (maximum two)",{exact:true}).click();
  await page.getByLabel("Reviewer ID (letters, digits, underscores or hyphens)",{exact:true}).fill("R_WEARER");
  await page.getByLabel("This reviewer is me",{exact:false}).check();
  await page.getByLabel("Consent and source reference",{exact:false}).fill("Unit-test genuine-consent stand-in, never a real submission");
  await page.getByLabel("This is an actual person",{exact:false}).check();
  await page.getByRole("button",{name:"Register genuine reviewer",exact:true}).click();
  await expect(page.getByText("Reviewer declaration recorded",{exact:false})).toBeVisible();
  expect(calls.find(c=>c.path.endsWith("/reviewers"))!.body).toMatchObject({reviewer_id:"R_WEARER",person_ref:"LOCAL_WEARER",actual_human:true});
  expect(calls.some(c=>c.path.endsWith("/submissions"))).toBe(false);
});

test("E5 renders concise sections and sends only explicit optional annotations",async({page})=>{
  const calls=await mount(page,{e5:true});await fill(page);
  await page.getByLabel("I confirm the intended occasion use",{exact:true}).selectOption("informal_physical_activity");
  await page.getByLabel("Footwear is intentionally outside this review.",{exact:true}).check();
  await expect(page.getByRole("button",{name:"Show quick preview",exact:true})).toBeDisabled();
  await page.getByLabel("I confirmed every",{exact:false}).check();
  await page.getByLabel("The full actual goal",{exact:false}).check();
  await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  for(const title of ["Colour coordination","Style","Occasion","Possible improvements"])await expect(page.getByRole("heading",{name:title,exact:true})).toBeVisible();
  await expect(page.getByText("No specific clothing change is justified by the available evidence.",{exact:true})).toBeVisible();
  expect(calls.find(c=>c.path.endsWith("/evaluate"))!.body!.preview_options).toEqual({intentional_colour_difference:false,occasion_use:"informal_physical_activity",footwear_outside_review:true});
  await page.getByText("Evidence and limitations",{exact:true}).click();
  await expect(page.getByText("Not proven attractiveness.",{exact:true})).toBeVisible();
});

test("E5 options stay out of the unchanged formal protocol",async({page})=>{
  const calls=await mount(page,{e5:true});await fill(page);
  await page.getByLabel("Footwear is intentionally outside this review.",{exact:true}).check();
  await page.getByLabel("I confirmed every",{exact:false}).check();
  await page.getByLabel("The full actual goal",{exact:false}).check();
  await page.getByLabel("Evaluation mode",{exact:true}).selectOption("formal");
  await expect(page.getByText("Optional preview clarifications",{exact:true})).toHaveCount(0);
  await page.getByLabel("This example has not previously",{exact:false}).check();
  await page.getByRole("button",{name:"Register formal example",exact:true}).click();
  await expect(page.getByText("Human validation: not established.",{exact:false})).toBeVisible();
  expect(calls.find(c=>c.path.endsWith("/evaluate"))!.body!).not.toHaveProperty("preview_options");
});

test("E6 activity confirmation binds the current occasion and clears on edits",async({page})=>{
  const calls=await mount(page,{e6:true});await fill(page);
  const occasion=page.getByLabel("Intended occasion (Unknown if not known)",{exact:true});
  const use=page.getByLabel("I confirm the intended occasion use",{exact:true});
  await occasion.fill("Casual volleyball practice");await use.selectOption("informal_physical_activity");
  await occasion.fill("A wedding reception");
  await expect(use).toHaveValue("unspecified");
  await expect(page.getByRole("button",{name:"Show quick preview",exact:true})).toBeDisabled();
  await page.getByLabel("I confirmed every",{exact:false}).check();await page.getByLabel("The full actual goal",{exact:false}).check();
  await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  const request=calls.find(c=>c.path.endsWith("/evaluate"))!.body!;
  expect(request.occasion).toBe("A wedding reception");
  expect(request.preview_options).toMatchObject({occasion_use:"unspecified",occasion_use_source:null});
  await expect(page.getByRole("heading",{name:"Occasion",exact:true})).toBeVisible();
});

test("E6 sends a newly confirmed activity with its exact source text",async({page})=>{
  const calls=await mount(page,{e6:true});await fill(page);
  await page.getByLabel("Intended occasion (Unknown if not known)",{exact:true}).fill("Casual volleyball practice");
  await page.getByLabel("I confirm the intended occasion use",{exact:true}).selectOption("informal_physical_activity");
  await page.getByLabel("I confirmed every",{exact:false}).check();await page.getByLabel("The full actual goal",{exact:false}).check();
  await page.getByRole("button",{name:"Show quick preview",exact:true}).click();
  expect(calls.find(c=>c.path.endsWith("/evaluate"))!.body!.preview_options).toMatchObject({occasion_use:"informal_physical_activity",occasion_use_source:"Casual volleyball practice"});
});
