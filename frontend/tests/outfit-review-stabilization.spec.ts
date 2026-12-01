/** Real React + authenticated backend routes + disposable storage; retained NLP.
 * Synthetic upload and confirmation doubles are not genuine human evidence. */
import {test,expect} from "@playwright/test";
import {mkdtempSync,writeFileSync,readFileSync,existsSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {spawn,type ChildProcess} from "node:child_process";
import {createServer} from "node:net";
import {createRequire} from "node:module";
import {friendlyOccasionCopy,structuredAppearance} from "../lib/occasion-feedback-copy";
import type {OccasionFeedback} from "../lib/outfit-review-pilot";
let worker:ChildProcess,origin:string,bundle:string,folder:string,token:string;
test.beforeAll(async()=>{
 const frontend=path.resolve(__dirname,".."),backend=path.resolve(frontend,"../backend");folder=mkdtempSync(path.join(tmpdir(),"wardrobe-review-stabilization-"));
 const port=await new Promise<number>(resolve=>{const s=createServer();s.listen(0,"127.0.0.1",()=>{const p=(s.address() as {port:number}).port;s.close(()=>resolve(p));});});
 origin=`http://127.0.0.1:${port}`;
 worker=spawn(path.join(backend,".venv/Scripts/python.exe"),["-B","tests/reviewer_stabilization_browser_server.py","--root",folder,"--port",String(port)],{cwd:backend,windowsHide:true,stdio:["ignore","pipe","pipe"]});
 let log="";worker.stdout?.on("data",b=>log+=b.toString());worker.stderr?.on("data",b=>log+=b.toString());
 for(let n=0;n<60;n++){if(worker.exitCode!==null)throw new Error(log);try{if((await fetch(origin+"/health")).ok)break;}catch{}await new Promise(r=>setTimeout(r,250));if(n===59)throw new Error("Disposable backend not ready: "+log);}
 token=JSON.parse(readFileSync(path.join(folder,"AUTH.private.json"),"utf8")).access_token;
 const loader=path.join(folder,"loader.cjs"),entry=path.join(folder,"entry.tsx");bundle=path.join(folder,"browser.js");
 writeFileSync(loader,`const ts=require(${JSON.stringify(require.resolve("typescript"))});module.exports=function(source){return ts.transpileModule(source,{compilerOptions:{jsx:ts.JsxEmit.ReactJSX,module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2020}}).outputText;};`);
 writeFileSync(entry,`import React from "react";import {createRoot} from "react-dom/client";import Review from ${JSON.stringify(path.join(frontend,"components/OutfitReview"))};createRoot(document.getElementById("app")!).render(<Review/>);`);
 const webpack=createRequire(path.join(frontend,"package.json"))("next/dist/compiled/webpack/webpack").webpack;
 await new Promise<void>((resolve,reject)=>webpack({mode:"development",devtool:false,entry,output:{path:folder,filename:"browser.js"},resolve:{extensions:[".ts",".tsx",".js"],alias:{"@":frontend},modules:[path.join(frontend,"node_modules"),"node_modules"]},module:{rules:[{test:/\.tsx?$/,exclude:/node_modules/,use:loader}]},plugins:[new webpack.DefinePlugin({"process.env.NEXT_PUBLIC_API_URL":"undefined"})]},(e:Error|null,s:{hasErrors:()=>boolean;toString:()=>string})=>e||s.hasErrors()?reject(e??new Error(s.toString())):resolve()));
});
test.afterAll(async()=>{
 if(worker&&worker.exitCode===null){
  await fetch(origin+"/test-stop",{method:"POST",headers:{Authorization:"Bearer "+token}});
  for(let n=0;n<40&&worker.exitCode===null;n++)await new Promise(r=>setTimeout(r,100));
  expect(worker.exitCode).toBe(0);
 }
});

test("occasion patch keeps unanswered suitability visible through real routes",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_OCCASION_BROWSER!=="true","Requires the focused offline occasion controls");
 const errors:string[]=[];page.on("pageerror",e=>errors.push(e.message));
 await page.goto(origin);await page.evaluate(t=>sessionStorage.setItem("smart_wardrobe_access_token",t),token);await page.addScriptTag({path:bundle});
 await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"synthetic-control.png",mimeType:"image/png",buffer:readFileSync(path.join(folder,"synthetic-control.png"))});
 await page.getByLabel("I have permission to use this real photo for outfit review.",{exact:true}).check();
 await page.getByRole("button",{name:"Upload reference photo",exact:true}).click();
 await expect(page.getByText("Photo saved privately outside the wardrobe. Confirm the facts below.",{exact:true})).toBeVisible();
 await page.getByLabel("Clothing type 1",{exact:true}).selectOption("shirt");
 await page.getByLabel("Add colour to item 1",{exact:true}).selectOption("white");
 await page.getByRole("button",{name:"Add garment",exact:true}).click();
 await page.getByLabel("Clothing type 2",{exact:true}).selectOption("shorts");
 await page.getByLabel("Add colour to item 2",{exact:true}).selectOption("black");
 const input=page.getByLabel("What would you like to know about your outfit?",{exact:true});
 const confirmed=page.getByLabel("I checked the clothes for the intended person",{exact:false});
 const result=page.getByRole("region",{name:"Quick preview results",exact:true});
 const responses:unknown[]=[];
 for(const [question,label] of [["Is this outfit suitable for a wedding?","wedding"],["Is this outfit suitable for the office?","office day"]]){
  await input.fill(question);await expect(confirmed).not.toBeChecked();await confirmed.check();
  const response=page.waitForResponse(r=>r.url().endsWith("/evaluate")&&r.request().method()==="POST");
  await page.getByRole("button",{name:"Review my outfit",exact:true}).click();
  const saved=await response;expect(saved.status()).toBe(200);const body=await saved.json();responses.push(body);
  expect(body.occasion_feedback.version).toBe("active-review-request-feedback-1.4.8");
  await expect(result.getByText(`I cannot yet tell whether this outfit suits the ${label}.`,{exact:true})).toBeVisible();
  await expect(result.getByText(/What look is expected for/)).toBeVisible();
  await expect(result.getByText(/Confirm the style of your shirt and shorts/)).toBeVisible();
  await expect(result.getByText(/No major appearance change|You can keep this combination/)).toHaveCount(0);
  await expect(page.getByLabel("Clothing type 1",{exact:true})).toHaveValue("shirt");
 }
 expect(errors).toEqual([]);
 await page.screenshot({path:path.join(folder,"occasion-patch.png")});
 writeFileSync(path.join(folder,"OCCASION_RESULTS.json"),JSON.stringify({responses,errors,disposable:true,new_model_calls:0},null,2));
});

test("candidate actual routes preserve corrections, current result, second question and binding",async({page})=>{
 const requests:string[]=[];page.on("request",r=>{if(r.url().includes("/api/"))requests.push(r.method()+" "+new URL(r.url()).pathname);});
 await page.goto(origin);await page.evaluate(t=>sessionStorage.setItem("smart_wardrobe_access_token",t),token);await page.addScriptTag({path:bundle});
 await expect(page.getByLabel("JPEG or PNG",{exact:false})).toBeVisible();
 // Generated test pixels, explicitly not a real wearer photograph.
 await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"synthetic-control.png",mimeType:"image/png",buffer:readFileSync(path.join(folder,"synthetic-control.png"))});
 await page.getByLabel("I have permission to use this real photo for outfit review.",{exact:true}).check();
 await page.getByRole("button",{name:"Upload reference photo",exact:true}).click();
 await expect(page.getByText("Photo saved privately outside the wardrobe. Confirm the facts below.",{exact:true})).toBeVisible();
 await page.getByLabel("Clothing type 1",{exact:true}).selectOption("shirt");
 await page.getByLabel("Add colour to item 1",{exact:true}).selectOption("white");
 await page.getByRole("button",{name:"Add garment",exact:true}).click();
 await page.getByLabel("Clothing type 2",{exact:true}).selectOption("trousers");
 await page.getByLabel("Add colour to item 2",{exact:true}).selectOption("black");
 const question=page.getByLabel("What would you like to know about your outfit?",{exact:true});
 const confirmation=page.getByLabel("I checked the clothes for the intended person",{exact:false});
 const submit=page.getByRole("button",{name:"Review my outfit",exact:true});
 await question.fill("I am not sure about this look. Does it come across well?");await confirmation.check();await submit.click();
 const result=page.getByRole("region",{name:"Quick preview results",exact:true});await expect(result.getByRole("heading",{name:"Overall appearance assessment",exact:true})).toBeVisible();
 await expect(result.getByText(/Black and white work well together/)).toBeVisible();
 await expect(result.getByText("Tell me which occasion you're dressing for and the look you want.",{exact:true})).toHaveCount(0);
 await expect(result.getByText(/outfit_recommendation/)).toHaveCount(0);
 await question.fill("Is this suitable for attending an academic presentation?");await expect(confirmation).not.toBeChecked();await expect(result).toHaveCount(0);await expect(submit).toBeDisabled();
 await confirmation.check();await submit.click();await expect(result.getByRole("heading",{name:"Overall appearance assessment",exact:true})).toBeVisible();
 await expect(result.getByText(/Black and white work well together/)).toBeVisible();
 await expect(page.getByLabel("Clothing type 1",{exact:true})).toHaveValue("shirt");
 expect(requests.filter(r=>r.endsWith("/evaluate"))).toHaveLength(2);
 expect(requests.filter(r=>/\/(history|legacy|extract|analyze)$/.test(r))).toHaveLength(0);
 expect(existsSync(path.join(folder,"active"))).toBeTruthy();
 await page.screenshot({path:path.join(folder,"candidate-result.png")});
 writeFileSync(path.join(folder,"BROWSER_RESULT.json"),JSON.stringify({passed:true,requests,disposable:true,new_model_calls:0},null,2));
});

test("all seven genuine captures retain their distinct backend meaning in the response reader",()=>{
 const fixture=JSON.parse(readFileSync(path.resolve(__dirname,"../../backend/tests/fixtures/reviewer_live_integration_exposed.json"),"utf8"));
 const displayed=[];
 for(const row of fixture.cases){
  const feedback=row.saved_feedback as OccasionFeedback,before=JSON.stringify(feedback),copy=friendlyOccasionCopy(feedback);
  expect(copy.verdict,row.id).toBe(feedback.presentation.summary);
  expect(copy.why,row.id).toBe(feedback.presentation.explanation);
  expect(copy.improvement,row.id).toBe(feedback.presentation.improvement);
  expect(copy.thingsToKnow,row.id).toEqual(feedback.presentation.uncertainties);
  expect(structuredAppearance(feedback)?.version).toBe("review-appearance-heuristics-1.1.0");
  expect(JSON.stringify(feedback)).toBe(before);displayed.push(JSON.stringify(copy));
 }
 expect(new Set(displayed).size).toBe(7);
});

test("incompatible structured versions explain the contract problem rather than inventing a missing occasion",()=>{
 const fixture=JSON.parse(readFileSync(path.resolve(__dirname,"../../backend/tests/fixtures/reviewer_live_integration_exposed.json"),"utf8"));
 for(const changed of ['request','assessment','policy']){
  const feedback=structuredClone(fixture.cases[0].saved_feedback);
  if(changed==='request')feedback.review_assessment.request.version='outfit-review-request-1.1.0';
  if(changed==='assessment')feedback.review_assessment.version='active-review-request-feedback-1.3.0';
  if(changed==='policy')feedback.review_assessment.appearance_evaluation.version='unknown-policy';
  const copy=friendlyOccasionCopy(feedback);
  expect(copy.why).toContain('versions do not match');expect(copy.why).not.toContain('occasion');
  expect(structuredAppearance(feedback)).toBeUndefined();
 }
});

test("normal reviewer renders request-specific real assessments for seven manual cases and three development controls",async({page})=>{
 const cases=JSON.parse(readFileSync(path.join(folder,"CONTROL_CASES.json"),"utf8")) as {id:string;kind:string;sources:{goal:string;occasion:string;requirements:string}}[];
 const casesById=Object.fromEntries(cases.map(r=>[r.id,r]));
 const normalPage=process.env.SMART_WARDROBE_LIVE_FRONTEND_VERIFY==='true',liveWrites:string[]=[];
 if(normalPage){
  // Exercise the existing Next page. Only reviewer traffic is transparently
  // forwarded to real authenticated disposable routes; no final JSON double.
  const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,"SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json"),"utf8"));
  await page.addInitScript(t=>sessionStorage.setItem('smart_wardrobe_access_token',t),auth.access_token);
  await page.route('**/api/**',async route=>{
   const request=route.request(),url=new URL(request.url());
   if(url.pathname.startsWith('/api/v1/outfit-reviews/clothes/')){
    const response=await route.fetch({url:origin+url.pathname+url.search,headers:{...request.headers(),authorization:'Bearer '+token}});
    return route.fulfill({response});
   }
   if(request.method()!=='GET'){liveWrites.push(url.pathname);return route.abort();}
   return route.continue();
  });
  await page.goto('http://localhost:3000/outfit-review',{waitUntil:'domcontentloaded'});
 }else{
  await page.goto(origin);await page.evaluate(t=>sessionStorage.setItem("smart_wardrobe_access_token",t),token);await page.addScriptTag({path:bundle});
 }
 await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"synthetic-control.png",mimeType:"image/png",buffer:readFileSync(path.join(folder,"synthetic-control.png"))});
 await page.getByLabel("I have permission to use this real photo for outfit review.",{exact:true}).check();await page.getByRole("button",{name:"Upload reference photo",exact:true}).click();
 await expect(page.getByText("Photo saved privately outside the wardrobe. Confirm the facts below.",{exact:true})).toBeVisible();
 await page.getByLabel("Clothing type 1",{exact:true}).selectOption("shirt");await page.getByLabel("Add colour to item 1",{exact:true}).selectOption("white");
 await page.getByLabel("Pattern for item 1",{exact:true}).selectOption("plain");await page.getByLabel("Style for item 1",{exact:true}).selectOption("formal");
 await page.getByLabel("Sleeve length for item 1",{exact:true}).selectOption("long");await page.getByLabel("Sleeve state for item 1",{exact:true}).selectOption("not_rolled");
 await page.getByRole("button",{name:"Add garment",exact:true}).click();await page.getByLabel("Clothing type 2",{exact:true}).selectOption("shorts");await page.getByLabel("Add colour to item 2",{exact:true}).selectOption("black");
 await page.getByLabel("Pattern for item 2",{exact:true}).selectOption("plain");await page.getByLabel("Style for item 2",{exact:true}).selectOption("sporty");
 const question=page.getByLabel("What would you like to know about your outfit?",{exact:true}),confirmation=page.getByLabel("I checked the clothes for the intended person",{exact:false}),submit=page.getByRole("button",{name:"Review my outfit",exact:true});
 const outputs:any[]=[];let photoPath:string|undefined;const identities=new Set<string>();
 for(const id of ['M01','M02','M03','M04','M05','M06','M07','DEV08','DEV09','DEV10']){
  const current=casesById[id];await question.fill(current.sources.goal);
  await expect(confirmation).not.toBeChecked();await expect(page.getByRole('region',{name:'Quick preview results',exact:true})).toHaveCount(0);
  await confirmation.check();const next=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await submit.click();
  const response=await next;expect(response.status(),id).toBe(200);const actual=await response.json(),sent=response.request().postDataJSON();
  const path=new URL(response.url()).pathname;if(photoPath)expect(path).toBe(photoPath);else photoPath=path;
  expect(sent.review_request_version).toBe('outfit-review-request-1.2.0');expect(sent.occasion).toBe('');expect(sent.requirements).toBe('');expect(sent.goal).toBe(current.sources.goal);
  const feedback=actual.occasion_feedback as OccasionFeedback;
  const request=(actual.occasion_feedback.review_assessment.request);expect(request.sources).toEqual(current.sources);expect(identities.has(request.identity_sha256)).toBe(false);identities.add(request.identity_sha256);
  expect(actual.occasion_feedback.assessment.inventory.map((g:any)=>({category:g.category,colours:g.colours.values,style:g.style.values,pattern:g.pattern.values}))).toEqual([{category:'shirt',colours:['white'],style:['formal'],pattern:['plain']},{category:'shorts',colours:['black'],style:['sporty'],pattern:['plain']}]);
  expect(sent.garments[0].sleeve_length.values).toEqual(['long']);expect(sent.garments[0].sleeve_state.values).toEqual(['not_rolled']);
  const review=page.getByRole('region',{name:'Occasion suitability',exact:true});
  await expect(review.getByText(feedback.presentation.summary,{exact:true})).toBeVisible();
  for(const d of feedback.review_assessment!.appearance_evaluation!.dimensions)await expect(review.getByText(d.text,{exact:true}).first(),id+' '+d.dimension).toBeVisible();
  await expect(review.getByText("Tell me which occasion you're dressing for and the look you want.",{exact:true})).toHaveCount(0);
  const visible=await review.innerText();
  if(id==='M01')expect(visible).toMatch(/Black and white[\s\S]*formal styling[\s\S]*sporty styling/);
  if(id==='M02'){expect(visible).toContain('style contrast');expect(visible).not.toContain('not enough confirmed');}
  if(id==='M03')expect(visible).toContain('A cafe visit or social outing');
  if(id==='M04'){expect(visible).toContain('shirt supports a professional appearance');expect(visible).toContain('shorts give it a more relaxed direction');}
  if(id==='M05'){expect(visible).toContain('formal direction of the shirt');expect(visible).toContain('hypothetical option');}
  if(id==='M06'){expect(visible).toContain('more formal');expect(visible).toContain('unchanged takes priority');expect(visible).not.toMatch(/replace (your |the )?shorts/i);}
  if(id==='M07'){expect(visible).toContain('grey');expect(visible).toContain('black');expect(visible).toContain('optional preference is not met');expect(visible).toContain('not a mandatory failure');}
  if(id==='DEV08'){expect(visible).toContain('Black and white');expect(visible).toContain('more formal');}
  if(id==='DEV09'){expect(visible).toContain('Please clarify');expect(visible).toContain('Physical fit');}
  if(id==='DEV10'){expect(visible).toContain('conflict');expect(visible).toContain('shorts');}
  outputs.push({id,kind:current.kind,sent,response:actual,visible});
 }
 expect(identities.size).toBe(10);writeFileSync(path.join(folder,'REQUEST_SPECIFIC_BROWSER_RESULTS.json'),JSON.stringify(outputs,null,2));
 expect(liveWrites).toHaveLength(0);writeFileSync(path.join(folder,'BROWSER_TRANSPORT.json'),JSON.stringify({normal_next_page:normalPage,disposable_authenticated_backend:origin,live_api_writes:liveWrites,new_model_calls:0},null,2));
 await page.screenshot({path:path.join(folder,'request-specific-assessment.png')});
});

test("practical natural review answers all eight latest requests on the normal page",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_PRACTICAL_BROWSER!=='true','Separate versioned deterministic candidate run');
 const cases=JSON.parse(readFileSync(path.join(folder,'CONTROL_CASES.json'),'utf8')) as {id:string;sources:{goal:string;occasion:string;requirements:string}}[];
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,'SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json'),'utf8'));
 await page.addInitScript(t=>sessionStorage.setItem('smart_wardrobe_access_token',t),auth.access_token);
 await page.route('**/api/**',async route=>{
  const request=route.request(),url=new URL(request.url());
  if(url.pathname.startsWith('/api/v1/outfit-reviews/clothes/')){
   const response=await route.fetch({url:origin+url.pathname+url.search,headers:{...request.headers(),authorization:'Bearer '+token}});return route.fulfill({response});
  }
  if(request.method()!=='GET')return route.abort();return route.continue();
 });
 await page.goto('http://localhost:3000/outfit-review',{waitUntil:'domcontentloaded'});
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'synthetic-control.png',mimeType:'image/png',buffer:readFileSync(path.join(folder,'synthetic-control.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('shirt');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('white');await page.getByLabel('Pattern for item 1',{exact:true}).selectOption('plain');await page.getByLabel('Style for item 1',{exact:true}).selectOption('casual');
 await page.getByLabel('Sleeve length for item 1',{exact:true}).selectOption('long');await page.getByLabel('Sleeve state for item 1',{exact:true}).selectOption('not_rolled');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('shorts');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('black');await page.getByLabel('Pattern for item 2',{exact:true}).selectOption('plain');await page.getByLabel('Style for item 2',{exact:true}).selectOption('sporty');
 const question=page.getByLabel('What would you like to know about your outfit?',{exact:true}),confirm=page.getByLabel('I checked the clothes for the intended person',{exact:false}),submit=page.getByRole('button',{name:'Review my outfit',exact:true});
 const results:any[]=[];let photoPath:string|undefined;
 for(const control of cases){
  await question.fill(control.sources.goal);await expect(confirm).not.toBeChecked();await expect(page.getByRole('region',{name:'Quick preview results',exact:true})).toHaveCount(0);await confirm.check();
  const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await submit.click();const response=await pending;expect(response.status()).toBe(200);
  const result=await response.json(),feedback=result.occasion_feedback,sent=response.request().postDataJSON(),path=new URL(response.url()).pathname;
  if(photoPath)expect(path).toBe(photoPath);else photoPath=path;
  expect(sent.review_request_version).toBe('outfit-review-request-1.2.1');expect(feedback.version).toBe('active-review-request-feedback-1.4.1');expect(feedback.review_assessment.request.sources).toEqual(control.sources);
  expect(sent.garments[0].style.values).toEqual(['casual']);expect(sent.garments[1].style.values).toEqual(['sporty']);
  const review=page.getByRole('region',{name:'Occasion suitability',exact:true});await expect(review.getByRole('heading',{name:feedback.presentation.summary,exact:true})).toBeVisible();
  for(const dimension of feedback.review_assessment.appearance_evaluation.dimensions)if(dimension.display!==false)await expect(review.getByText(dimension.text,{exact:true}).first()).toBeVisible();
  const visible=await review.innerText();expect(visible).not.toMatch(/recorded details|confirmed style labels|appearance direction|identified garment|criteria assessed|hypothetical counterpart|shorts \(shorts\)|Tell me which occasion/);
  if(control.id==='P01')expect(visible).toContain('works for a relaxed look');
  if(control.id==='P02'){expect(visible).toContain('shirt is casual');expect(visible).toContain('shorts are sporty');}
  if(control.id==='P03')expect(visible).toContain('relaxed outing');
  if(control.id==='P04'){expect(visible).toContain('too casual');expect(visible).toContain('smart casual trousers');}
  if(control.id==='P05')expect(visible).toContain('casual T-shirt');
  if(control.id==='P06'){expect(visible).toContain('White and black');expect(visible).toContain('formal');expect(feedback.review_assessment.request.unresolved).toHaveLength(0);}
  if(control.id==='P07'){expect(visible).toContain('smarter shirt');expect(visible).toContain('sporty touch');expect(visible).not.toMatch(/instead of your shorts|replace your shorts/);}
  if(control.id==='P08'){expect(visible).toContain('black rather than grey');expect(visible).toContain('consider grey shorts');expect(visible).not.toContain('not enough');}
  if(control.id==='DEV09')expect(visible).toContain('physical fit');
  if(control.id==='DEV10')expect(visible).toContain('asked not to wear');
  results.push({id:control.id,sent,result,visible});
 }
 writeFileSync(path.join(folder,'PRACTICAL_BROWSER_RESULTS.json'),JSON.stringify(results,null,2));await page.screenshot({path:path.join(folder,'practical-result.png')});
});

test("diverse real manual requests produce grounded answers on the normal page",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_DIVERSE_BROWSER!=='true','Separate versioned deterministic candidate run');
 const cases=JSON.parse(readFileSync(path.join(folder,'CONTROL_CASES.json'),'utf8')) as {id:string;sources:{goal:string;occasion:string;requirements:string}}[];
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,'SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json'),'utf8'));
 await page.addInitScript(t=>sessionStorage.setItem('smart_wardrobe_access_token',t),auth.access_token);
 await page.route('**/api/**',async route=>{
  const request=route.request(),url=new URL(request.url());
  if(url.pathname.startsWith('/api/v1/outfit-reviews/clothes/')){
   const response=await route.fetch({url:origin+url.pathname+url.search,headers:{...request.headers(),authorization:'Bearer '+token}});return route.fulfill({response});
  }
  if(request.method()!=='GET')return route.abort();return route.continue();
 });
 await page.goto('http://localhost:3000/outfit-review',{waitUntil:'domcontentloaded'});
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'synthetic-control.png',mimeType:'image/png',buffer:readFileSync(path.join(folder,'synthetic-control.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('t_shirt');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('white');await page.getByLabel('Pattern for item 1',{exact:true}).selectOption('plain');await page.getByLabel('Style for item 1',{exact:true}).selectOption('casual');
 await page.getByLabel('Sleeve length for item 1',{exact:true}).selectOption('short');await page.getByLabel('Sleeve state for item 1',{exact:true}).selectOption('');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('jeans');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('navy');await page.getByLabel('Pattern for item 2',{exact:true}).selectOption('plain');await page.getByLabel('Style for item 2',{exact:true}).selectOption('casual');
 const question=page.getByLabel('What would you like to know about your outfit?',{exact:true}),confirm=page.getByLabel('I checked the clothes for the intended person',{exact:false}),submit=page.getByRole('button',{name:'Review my outfit',exact:true});
 const results:any[]=[];let photoPath:string|undefined;
 for(const control of cases){
  await question.fill(control.sources.goal);await expect(confirm).not.toBeChecked();await expect(page.getByRole('region',{name:'Quick preview results',exact:true})).toHaveCount(0);await confirm.check();
  const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await submit.click();const response=await pending;expect(response.status()).toBe(200);
  const result=await response.json(),feedback=result.occasion_feedback,sent=response.request().postDataJSON(),path=new URL(response.url()).pathname;
  if(photoPath)expect(path).toBe(photoPath);else photoPath=path;
  expect(sent.review_request_version).toBe('outfit-review-request-1.2.2');expect(feedback.version).toBe('active-review-request-feedback-1.4.2');expect(feedback.review_assessment.request.sources).toEqual(control.sources);
  expect(sent.garments[0].style.values).toEqual(['casual']);expect(sent.garments[1].style.values).toEqual(['casual']);
  const review=page.getByRole('region',{name:'Occasion suitability',exact:true});await expect(review.getByRole('heading',{name:feedback.presentation.summary,exact:true})).toBeVisible();
  for(const dimension of feedback.review_assessment.appearance_evaluation.dimensions)if(dimension.display!==false)await expect(review.getByText(dimension.text,{exact:true}).first()).toBeVisible();
  const visible=await review.innerText();expect(visible).not.toMatch(/recorded details|confirmed style labels|appearance direction|identified garment|criteria assessed|hypothetical counterpart|shorts \(shorts\)|Tell me which occasion/);
  expect(feedback.review_assessment.appearance_evaluation.version).toBe('review-appearance-heuristics-1.1.2');
  expect(feedback.review_assessment.appearance_evaluation.scores).toBeNull();
  if(['D01','D02','D05'].includes(control.id)){expect(visible).toContain('White and navy');expect(visible).toContain('plain pieces');expect(visible).toContain('consistent style');}
  if(control.id==='D03'){expect(visible).toContain('relaxed outing');expect(visible).not.toContain('mix of styles');}
  if(control.id==='D04')expect(visible).toContain('smart-casual');
  if(control.id==='D06'){expect(visible).toContain('button-down');expect(visible).not.toContain('keep this combination');}
  if(control.id==='D07'){expect(visible).toContain('setting is not specified');expect(visible).toContain('button-down');}
  if(control.id==='D08')expect(visible).toContain('keep this combination');
  if(control.id==='D09'){expect(visible).toContain('smarter shirt');expect(visible).toContain('jeans');expect(visible).not.toMatch(/instead of your jeans|replace your jeans/);}
  if(control.id==='D10'){expect(visible).toContain('date');expect(visible).toContain('White and navy');}
  if(control.id==='D11'){expect(visible).toContain('short-sleeved');expect(visible).toContain('long sleeves');expect(visible).not.toContain('wrist-length');}
  if(control.id==='D12'){expect(visible).toContain('care label');expect(visible).not.toContain('keep this combination');expect(feedback.review_assessment.appearance_evaluation.dimensions).toHaveLength(0);}
  expect(visible).not.toMatch(/your these clothes|more smart casual|Conditional and exception|A modifier|No hypothetical condition/);
  results.push({id:control.id,sent,result,visible});
 }
 writeFileSync(path.join(folder,'DIVERSE_BROWSER_RESULTS.json'),JSON.stringify(results,null,2));await page.screenshot({path:path.join(folder,'diverse-result.png')});
});

test("colour manual requests and one labelled keep control use actual confirmed palettes",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_COLOUR_BROWSER!=='true','Separate versioned deterministic candidate run');
 const cases=JSON.parse(readFileSync(path.join(folder,'CONTROL_CASES.json'),'utf8')) as {id:string;sources:{goal:string;occasion:string;requirements:string}}[];
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,'SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json'),'utf8'));
 await page.addInitScript(t=>sessionStorage.setItem('smart_wardrobe_access_token',t),auth.access_token);
 await page.route('**/api/**',async route=>{
  const request=route.request(),url=new URL(request.url());
  if(url.pathname.startsWith('/api/v1/outfit-reviews/clothes/')){
   const response=await route.fetch({url:origin+url.pathname+url.search,headers:{...request.headers(),authorization:'Bearer '+token}});return route.fulfill({response});
  }
  if(request.method()!=='GET')return route.abort();return route.continue();
 });
 await page.goto('http://localhost:3000/outfit-review',{waitUntil:'domcontentloaded'});
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'synthetic-control.png',mimeType:'image/png',buffer:readFileSync(path.join(folder,'synthetic-control.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('shirt');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('olive');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('green');await page.getByLabel('Pattern for item 1',{exact:true}).selectOption('plain');await page.getByLabel('Style for item 1',{exact:true}).selectOption('casual');
 await page.getByLabel('Sleeve length for item 1',{exact:true}).selectOption('long');await page.getByLabel('Sleeve state for item 1',{exact:true}).selectOption('');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('trousers');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('beige');await page.getByLabel('Pattern for item 2',{exact:true}).selectOption('plain');await page.getByLabel('Style for item 2',{exact:true}).selectOption('casual');
 const question=page.getByLabel('What would you like to know about your outfit?',{exact:true}),confirm=page.getByLabel('I checked the clothes for the intended person',{exact:false}),submit=page.getByRole('button',{name:'Review my outfit',exact:true});
 const results:any[]=[];let photoPath:string|undefined;
 for(const control of cases){
  await question.fill(control.sources.goal);await expect(confirm).not.toBeChecked();await expect(page.getByRole('region',{name:'Quick preview results',exact:true})).toHaveCount(0);await confirm.check();
  const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await submit.click();const response=await pending;expect(response.status()).toBe(200);
  const result=await response.json(),feedback=result.occasion_feedback,sent=response.request().postDataJSON(),path=new URL(response.url()).pathname;
  if(photoPath)expect(path).toBe(photoPath);else photoPath=path;
  expect(sent.review_request_version).toBe('outfit-review-request-1.2.3');expect(feedback.version).toBe('active-review-request-feedback-1.4.3');expect(feedback.review_assessment.request.sources).toEqual(control.sources);
  expect(sent.garments[0].style.values).toEqual(['casual']);expect(sent.garments[1].style.values).toEqual(['casual']);
  const review=page.getByRole('region',{name:'Occasion suitability',exact:true});await expect(review.getByRole('heading',{name:feedback.presentation.summary,exact:true})).toBeVisible();
  for(const dimension of feedback.review_assessment.appearance_evaluation.dimensions)if(dimension.display!==false)await expect(review.getByText(dimension.text,{exact:true}).first()).toBeVisible();
  const visible=await review.innerText();expect(visible).not.toMatch(/recorded details|confirmed style labels|appearance direction|identified garment|criteria assessed|hypothetical counterpart|shorts \(shorts\)|Tell me which occasion/);
  expect(feedback.review_assessment.appearance_evaluation.version).toBe('review-appearance-heuristics-1.2.0');
  expect(feedback.review_assessment.appearance_evaluation.scores).toBeNull();
  expect(sent.garments[0].colours).toEqual({state:'observed',values:['olive','green']});expect(sent.garments[1].colours).toEqual({state:'observed',values:['beige']});
  const appearance=feedback.review_assessment.appearance_evaluation;
  expect(visible).not.toMatch(/at least two pieces|Which garment detail is required|Check the missing detail/);
  if(!['C06','C08'].includes(control.id)){expect(visible.toLowerCase()).toContain('olive');expect(visible.toLowerCase()).toContain('beige');expect(visible).toContain('earthy');}
  if(['C01','C03','C04','C05','C07','DEV_KEEP'].includes(control.id)){expect(appearance.dimensions.some((d:{dimension:string})=>['style','pattern'].includes(d.dimension))).toBe(false);}
  if(control.id==='C03')expect(visible).toContain('does not need fixing');
  if(control.id==='C04'){expect(visible).toContain('contrast');expect(visible).toContain('not measured');}
  if(control.id==='C05'){expect(visible).toContain('optional');expect(visible).toContain('navy or a deeper green');expect(visible).not.toContain('must');}
  if(['C06','C08'].includes(control.id)){expect(visible).toContain('trousers are beige');expect(visible).toContain('need to wear black trousers');expect(visible).toContain('black pair');expect(feedback.review_assessment.requirements[0].truth).toBe(false);}
  if(control.id==='C07'){expect(visible).toContain('date');expect(visible).toContain('no dress code');}
  if(control.id==='DEV_KEEP'){expect(visible).toContain('Keep your trousers');expect(appearance.advice.every((a:{garment_ids:string[]})=>!a.garment_ids.includes(sent.garments[1].id))).toBe(true);}
  results.push({id:control.id,sent,result,visible});
 }
 // Explicit synthetic colour-edit control: no recognition or new language inference.
 await question.fill(cases[0].sources.goal);await page.getByRole('button',{name:'Remove beige from item 2',exact:true}).click();await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('black');
 await expect(confirm).not.toBeChecked();await expect(page.getByRole('region',{name:'Quick preview results',exact:true})).toHaveCount(0);await confirm.check();
 const editPending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await submit.click();const editResponse=await editPending;expect(editResponse.status()).toBe(200);const edited=await editResponse.json();
 const editedReview=page.getByRole('region',{name:'Occasion suitability',exact:true});await expect(editedReview.getByRole('heading',{name:edited.occasion_feedback.presentation.summary,exact:true})).toBeVisible();const editedVisible=await editedReview.innerText();
 expect(editedVisible.toLowerCase()).toContain('black');expect(editedVisible.toLowerCase()).not.toContain('beige');expect(edited.occasion_feedback.review_assessment.evidence_references['item2.colours'].value).toEqual(['black']);
 results.push({id:'DEV_EDIT_PALETTE',evidence:'Synthetic confirmation/edit control, not an additional genuine manual assessment',sent:editResponse.request().postDataJSON(),result:edited,visible:editedVisible});
 writeFileSync(path.join(folder,'COLOUR_BROWSER_RESULTS.json'),JSON.stringify(results,null,2));await page.screenshot({path:path.join(folder,'colour-result.png')});
});

test("session capacity refusal is visible beside submission and preserves the draft",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_QUOTA_CONTROL!=='true','Separate versioned deterministic candidate run');
 const cases=JSON.parse(readFileSync(path.join(folder,'CONTROL_CASES.json'),'utf8')) as {id:string;sources:{goal:string;occasion:string;requirements:string}}[];
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,'SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json'),'utf8'));
 await page.addInitScript(t=>sessionStorage.setItem('smart_wardrobe_access_token',t),auth.access_token);
 await page.route('**/api/**',async route=>{
  const request=route.request(),url=new URL(request.url());
  if(url.pathname.startsWith('/api/v1/outfit-reviews/clothes/')){
   const response=await route.fetch({url:origin+url.pathname+url.search,headers:{...request.headers(),authorization:'Bearer '+token}});return route.fulfill({response});
  }
  if(request.method()!=='GET')return route.abort();return route.continue();
 });
 await page.goto('http://localhost:3000/outfit-review',{waitUntil:'domcontentloaded'});
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'synthetic-control.png',mimeType:'image/png',buffer:readFileSync(path.join(folder,'synthetic-control.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();const uploadedResponse=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/photos'));await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();const uploaded=await(await uploadedResponse).json();expect((await fetch(origin+'/test-fill-capacity/'+uploaded.id,{method:'POST',headers:{authorization:'Bearer '+token}})).ok).toBe(true);
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('shirt');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('olive');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('green');await page.getByLabel('Pattern for item 1',{exact:true}).selectOption('plain');await page.getByLabel('Style for item 1',{exact:true}).selectOption('casual');
 await page.getByLabel('Sleeve length for item 1',{exact:true}).selectOption('long');await page.getByLabel('Sleeve state for item 1',{exact:true}).selectOption('');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('trousers');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('beige');await page.getByLabel('Pattern for item 2',{exact:true}).selectOption('plain');await page.getByLabel('Style for item 2',{exact:true}).selectOption('casual');
 const question=page.getByLabel('What would you like to know about your outfit?',{exact:true}),confirm=page.getByLabel('I checked the clothes for the intended person',{exact:false}),submit=page.getByRole('button',{name:'Review my outfit',exact:true});
 const results:any[]=[];let photoPath:string|undefined;
 await question.fill(cases[0].sources.goal);await confirm.check();const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await submit.click();const response=await pending;
 expect(response.status()).toBe(429);const payload=await response.json();expect(payload.detail).toContain('60-question');const alert=page.getByRole('alert').filter({hasText:'60-question'});await expect(alert).toHaveCount(1);await expect(alert).toBeInViewport();await expect(submit).toBeEnabled();
 writeFileSync(path.join(folder,'SILENCE_AFTER.json'),JSON.stringify({status:response.status(),body:payload,error_in_dom:true,error_in_viewport:true,banner_box:await alert.boundingBox(),submit_box:await submit.boundingBox(),models:0},null,2));
});

test("pattern requests and labelled controls show useful feedback through normal routes",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_PATTERN_BROWSER!=='true','Separate versioned deterministic candidate run');
 const cases=JSON.parse(readFileSync(path.join(folder,'CONTROL_CASES.json'),'utf8')) as {id:string;sources:{goal:string;occasion:string;requirements:string}}[];
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,'SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json'),'utf8'));
 await page.addInitScript(t=>sessionStorage.setItem('smart_wardrobe_access_token',t),auth.access_token);
 await page.route('**/api/**',async route=>{
  const request=route.request(),url=new URL(request.url());
  if(url.pathname.startsWith('/api/v1/outfit-reviews/clothes/')){
   const response=await route.fetch({url:origin+url.pathname+url.search,headers:{...request.headers(),authorization:'Bearer '+token}});return route.fulfill({response});
  }
  if(request.method()!=='GET')return route.abort();return route.continue();
 });
 await page.goto('http://localhost:3000/outfit-review',{waitUntil:'domcontentloaded'});
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'synthetic-control.png',mimeType:'image/png',buffer:readFileSync(path.join(folder,'synthetic-control.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('shirt');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('orange');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('white');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('navy');await page.getByLabel('Pattern for item 1',{exact:true}).selectOption('striped');await page.getByLabel('Style for item 1',{exact:true}).selectOption('casual');
 await page.getByLabel('Sleeve length for item 1',{exact:true}).selectOption('short');await page.getByLabel('Sleeve state for item 1',{exact:true}).selectOption('not_rolled');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('trousers');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('blue');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('grey');await page.getByLabel('Pattern for item 2',{exact:true}).selectOption('checked');await page.getByLabel('Style for item 2',{exact:true}).selectOption('smart_casual');
 const question=page.getByLabel('What would you like to know about your outfit?',{exact:true}),confirm=page.getByLabel('I checked the clothes for the intended person',{exact:false}),submit=page.getByRole('button',{name:'Review my outfit',exact:true});
 const results:any[]=[];let photoPath:string|undefined;
 for(const control of cases){
  await question.fill(control.sources.goal);await expect(confirm).not.toBeChecked();await expect(page.getByRole('region',{name:'Quick preview results',exact:true})).toHaveCount(0);await confirm.check();
  const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await submit.click();const response=await pending;expect(response.status()).toBe(200);
  const result=await response.json(),feedback=result.occasion_feedback,sent=response.request().postDataJSON(),path=new URL(response.url()).pathname;
  if(photoPath)expect(path).toBe(photoPath);else photoPath=path;
  expect(sent.review_request_version).toBe('outfit-review-request-1.2.4');expect(feedback.version).toBe('active-review-request-feedback-1.4.4');expect(feedback.review_assessment.request.sources).toEqual(control.sources);
  expect(sent.garments[0].style.values).toEqual(['casual']);expect(sent.garments[1].style.values).toEqual(['smart_casual']);
  const review=page.getByRole('region',{name:'Occasion suitability',exact:true});await expect(review.getByRole('heading',{name:feedback.presentation.summary,exact:true})).toBeVisible();
  for(const dimension of feedback.review_assessment.appearance_evaluation.dimensions)if(dimension.display!==false)await expect(review.getByText(dimension.text,{exact:true}).first()).toBeVisible();
  const visible=await review.innerText();expect(visible).not.toMatch(/recorded details|confirmed style labels|appearance direction|identified garment|criteria assessed|hypothetical counterpart|shorts \(shorts\)|Tell me which occasion/);
  expect(feedback.review_assessment.appearance_evaluation.version).toBe('review-appearance-heuristics-1.3.0');
  expect(feedback.review_assessment.appearance_evaluation.scores).toBeNull();
  const appearance=feedback.review_assessment.appearance_evaluation;
  expect(sent.garments[0].pattern.values).toEqual(['striped']);expect(sent.garments[1].pattern.values).toEqual(['checked']);
  expect(visible).not.toMatch(/Check the colour and identify|check their colours|Multiple pattern labels|Pattern evidence is incomplete/);
  if(['P01','P02','REPORTED03','REPORTED04','REPORTED05','DEV_COMBINED'].includes(control.id)){expect(visible).toContain('striped shirt');expect(visible).toContain('checked trousers');expect(visible).toContain('busier');expect(visible).toContain('plain trousers');}
  if(control.id==='REPORTED05'){expect(visible).toContain('Keep your shirt');expect(appearance.advice.every((a:{garment_ids:string[]})=>!a.garment_ids.includes(sent.garments[0].id))).toBe(true);}
  if(control.id==='DEV_OPTIONAL'){expect(visible).toContain('optional');expect(visible).toContain('checked');}
  if(control.id==='DEV_REQUIRED'){expect(visible).toContain('plain shirt');expect(feedback.review_assessment.requirements[0].truth).toBe(false);}
  if(control.id==='DEV_COMBINED')expect(appearance.dimensions.some((d:{dimension:string})=>d.dimension==='colour')).toBe(true);
  if(control.id==='DEV_PRESENTER'){expect(visible).toContain('presentation');expect(feedback.review_assessment.request.occasions[0].interpretation.role).toBe('presenter');}
  results.push({id:control.id,sent,result,visible});
 }
 writeFileSync(path.join(folder,'PATTERN_BROWSER_RESULTS.json'),JSON.stringify(results,null,2));await page.screenshot({path:path.join(folder,'pattern-result.png')});
});

test("submission failures stay visible across review types without retries",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_PATTERN_BROWSER!=='true','Separate versioned deterministic candidate run');
 const cases=JSON.parse(readFileSync(path.join(folder,'CONTROL_CASES.json'),'utf8')) as {id:string;sources:{goal:string;occasion:string;requirements:string}}[];
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,'SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json'),'utf8'));
 await page.addInitScript(t=>sessionStorage.setItem('smart_wardrobe_access_token',t),auth.access_token);
 await page.route('**/api/**',async route=>{
  const request=route.request(),url=new URL(request.url());
  if(url.pathname.startsWith('/api/v1/outfit-reviews/clothes/')){
   const response=await route.fetch({url:origin+url.pathname+url.search,headers:{...request.headers(),authorization:'Bearer '+token}});return route.fulfill({response});
  }
  if(request.method()!=='GET')return route.abort();return route.continue();
 });
 await page.goto('http://localhost:3000/outfit-review',{waitUntil:'domcontentloaded'});
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'synthetic-control.png',mimeType:'image/png',buffer:readFileSync(path.join(folder,'synthetic-control.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('shirt');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('orange');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('white');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('navy');await page.getByLabel('Pattern for item 1',{exact:true}).selectOption('striped');await page.getByLabel('Style for item 1',{exact:true}).selectOption('casual');
 await page.getByLabel('Sleeve length for item 1',{exact:true}).selectOption('short');await page.getByLabel('Sleeve state for item 1',{exact:true}).selectOption('not_rolled');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('trousers');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('blue');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('grey');await page.getByLabel('Pattern for item 2',{exact:true}).selectOption('checked');await page.getByLabel('Style for item 2',{exact:true}).selectOption('smart_casual');
 const question=page.getByLabel('What would you like to know about your outfit?',{exact:true}),confirm=page.getByLabel('I checked the clothes for the intended person',{exact:false}),submit=page.getByRole('button',{name:'Review my outfit',exact:true});
 const results:any[]=[];let photoPath:string|undefined;
 const faults=[
  {question:'Do these patterns match?',status:500,message:'The review could not be completed.'},
  {question:'Do these colours match?',status:503,message:'Language processing is unavailable.'},
  {question:'Do these styles match?',status:422,message:'Please clarify the style comparison.'},
  {question:'Would this work for a presentation?',status:401,message:'Sign in again to continue.'},
  {question:'Which garment is worn over the other?',status:409,message:'The source binding could not be verified.'},
  {question:'Does this outfit look too busy?',status:0,message:'Could not connect to the wardrobe service.'},
  {question:'I must wear a plain shirt.',status:410,message:'The review photo expired. Upload a new photo.'}];
 let current=faults[0],release:()=>void=()=>{},gate:Promise<void>,calls=0;
 await page.route('**/api/v1/outfit-reviews/clothes/**/evaluate',async route=>{calls++;await gate;if(current.status===0)return route.abort('failed');return route.fulfill({status:current.status,contentType:'application/json',body:JSON.stringify({detail:current.message})});});
 const output=[];
 for(const fault of faults){current=fault;gate=new Promise<void>(resolve=>{release=resolve;});await question.fill(fault.question);await confirm.check();const before=calls;await submit.click();
  await expect(submit).toBeDisabled();await expect(page.getByRole('status').filter({hasText:'Preparing your outfit review'})).toBeInViewport();expect(calls).toBe(before+1);release();
  const alert=page.getByRole('alert').filter({hasText:fault.message});await expect(alert).toBeInViewport();await expect(alert.getByRole('heading',{name:'Review unavailable'})).toBeVisible();if(fault.status===410)await expect(submit).toBeDisabled();else await expect(submit).toBeEnabled();expect(calls).toBe(before+1);
  expect(await page.getByLabel('Pattern for item 1',{exact:true}).inputValue()).toBe('striped');await expect(question).toHaveValue(fault.question);output.push({question:fault.question,injected_error:fault.message,status:fault.status,requests:1,visible:true,edits_preserved:true});
 }
 writeFileSync(path.join(folder,'ERROR_VISIBILITY.json'),JSON.stringify({method:'Explicit browser transport-fault injection; no mocked assessment results or model calls',results:output},null,2));
});

test("complete normal workflow updates stale contracts and preserves generic Top",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_COMPLETION_BROWSER!=='true','Separate versioned deterministic candidate run');
 const cases=(JSON.parse(readFileSync(path.join(folder,'CONTROL_CASES.json'),'utf8')) as {id:string;sources:{goal:string;occasion:string;requirements:string}}[]).filter(r=>r.id.startsWith('LIVE'));
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,'SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json'),'utf8'));
 await page.addInitScript(t=>sessionStorage.setItem('smart_wardrobe_access_token',t),auth.access_token);
 let firstCapability=true,evaluationRequests=0;
 await page.route('**/api/**',async route=>{
  const request=route.request(),url=new URL(request.url());
  if(url.pathname.startsWith('/api/v1/outfit-reviews/clothes/')){
   if(request.method()==='POST'&&url.pathname.endsWith('/evaluate')){evaluationRequests++;await fetch(origin+'/test-advance',{method:'POST',headers:{authorization:'Bearer '+token}});}
   const response=await route.fetch({url:origin+url.pathname+url.search,headers:{...request.headers(),authorization:'Bearer '+token}});
   if(url.pathname.endsWith('/capabilities')&&firstCapability){const value=await response.json();value.request_interpretation_version='outfit-review-request-1.2.3';value.request_feedback_version='active-review-request-feedback-1.4.3';return route.fulfill({response,json:value});}
   return route.fulfill({response});
  }
  if(request.method()!=='GET')return route.abort();return route.continue();
 });
 await page.goto('http://localhost:3000/outfit-review',{waitUntil:'domcontentloaded'});
 await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'synthetic-control.png',mimeType:'image/png',buffer:readFileSync(path.join(folder,'synthetic-control.png'))});
 await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
 await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
 await page.getByLabel('Clothing type 1',{exact:true}).selectOption('top');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('orange');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('white');await page.getByLabel('Add colour to item 1',{exact:true}).selectOption('navy');await page.getByLabel('Pattern for item 1',{exact:true}).selectOption('striped');await page.getByLabel('Style for item 1',{exact:true}).selectOption('casual');
 await page.getByLabel('Sleeve length for item 1',{exact:true}).selectOption('short');await page.getByLabel('Sleeve state for item 1',{exact:true}).selectOption('not_rolled');
 await page.getByRole('button',{name:'Add garment',exact:true}).click();await page.getByLabel('Clothing type 2',{exact:true}).selectOption('trousers');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('blue');await page.getByLabel('Add colour to item 2',{exact:true}).selectOption('grey');await page.getByLabel('Pattern for item 2',{exact:true}).selectOption('checked');await page.getByLabel('Style for item 2',{exact:true}).selectOption('smart_casual');
 const question=page.getByLabel('What would you like to know about your outfit?',{exact:true}),confirm=page.getByLabel('I checked the clothes for the intended person',{exact:false}),submit=page.getByRole('button',{name:'Review my outfit',exact:true});
 const results:any[]=[];let photoPath:string|undefined;
 firstCapability=false;await question.fill(cases[0].sources.goal);await confirm.check();await submit.click();await expect(page.getByRole('alert').filter({hasText:'The reviewer was updated'})).toBeInViewport();await expect(confirm).not.toBeChecked();expect(evaluationRequests).toBe(0);
 for(const control of cases){
  await question.fill(control.sources.goal);await expect(confirm).not.toBeChecked();await expect(page.getByRole('region',{name:'Quick preview results',exact:true})).toHaveCount(0);await confirm.check();
  const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await submit.click();const response=await pending;expect(response.status()).toBe(200);
  const result=await response.json(),feedback=result.occasion_feedback,sent=response.request().postDataJSON(),path=new URL(response.url()).pathname;
  if(photoPath)expect(path).toBe(photoPath);else photoPath=path;
  expect(sent.review_request_version).toBe('outfit-review-request-1.2.5');expect(feedback.version).toBe('active-review-request-feedback-1.4.5');expect(feedback.review_assessment.request.sources).toEqual(control.sources);
  expect(sent.garments[0].style.values).toEqual(['casual']);expect(sent.garments[1].style.values).toEqual(['smart_casual']);
  const review=page.getByRole('region',{name:'Occasion suitability',exact:true});await expect(review.getByRole('heading',{name:feedback.presentation.summary,exact:true})).toBeVisible();
  for(const dimension of feedback.review_assessment.appearance_evaluation.dimensions)if(dimension.display!==false)await expect(review.getByText(dimension.text,{exact:true}).first()).toBeVisible();
  const visible=await review.innerText();expect(visible).not.toMatch(/recorded details|confirmed style labels|appearance direction|identified garment|criteria assessed|hypothetical counterpart|shorts \(shorts\)|Tell me which occasion/);
  expect(feedback.review_assessment.appearance_evaluation.version).toBe('review-appearance-heuristics-1.3.1');
  expect(feedback.review_assessment.appearance_evaluation.scores).toBeNull();
  const appearance=feedback.review_assessment.appearance_evaluation;
  expect(sent.garments[0].pattern.values).toEqual(['striped']);expect(sent.garments[1].pattern.values).toEqual(['checked']);
  expect(visible).not.toMatch(/Check the colour and identify|check their colours|Multiple pattern labels|Pattern evidence is incomplete/);
  const raw=control.sources.goal;
  expect(sent.garments[0].category).toBe('top');
  if(raw.includes('shirt')&&!raw.includes('plain shirt')){expect(visible).toContain('Top');expect(visible).toContain('shirt');expect(appearance.advice).toHaveLength(0);}
  else if(raw.includes('plain shirt')){expect(visible).toContain('striped');expect(feedback.review_assessment.requirements[0].truth).toBe(false);}
  else if(raw.includes('presentation'))expect(visible).toContain('presentation');
  else if(raw.includes('prefer')){expect(visible).toContain('optional');expect(visible).toContain('checked');}
  else{expect(visible).toContain('busier');expect(visible).toContain('plain trousers');}
  expect(visible).not.toMatch(/existing hue ring|overlapping green-family|exact representation|hypothetical condition has become/);
  results.push({id:control.id,sent,result,visible});
 }
 writeFileSync(path.join(folder,'COMPLETION_BROWSER_RESULTS.json'),JSON.stringify(results,null,2));await page.screenshot({path:path.join(folder,'completion-result.png')});
});

test("normal reviewer handles layered, one-piece, sporty, formal, mixed and incomplete outfits",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_COMPLETION_BROWSER!=='true','Completion candidate only');
 const cases=JSON.parse(readFileSync(path.join(folder,'CONTROL_CASES.json'),'utf8')).filter((r:{id:string})=>r.id.startsWith('DEV_'));
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,'SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json'),'utf8'));
 await page.addInitScript(t=>sessionStorage.setItem('smart_wardrobe_access_token',t),auth.access_token);
 await page.route('**/api/**',async route=>{const req=route.request(),url=new URL(req.url());if(url.pathname.startsWith('/api/v1/outfit-reviews/clothes/')){
  if(req.method()==='POST'&&url.pathname.endsWith('/evaluate'))await fetch(origin+'/test-advance',{method:'POST',headers:{authorization:'Bearer '+token}});
  return route.fulfill({response:await route.fetch({url:origin+url.pathname+url.search,headers:{...req.headers(),authorization:'Bearer '+token}})});
 }if(req.method()!=='GET')return route.abort();return route.continue();});
 const results=[];
 for(const control of cases){
  await page.goto('http://localhost:3000/outfit-review',{waitUntil:'domcontentloaded'});
  const newPhoto=page.getByRole('button',{name:'Start another review',exact:true});if(await newPhoto.count())await newPhoto.click();
  await page.getByLabel('JPEG or PNG',{exact:false}).setInputFiles({name:'synthetic-control.png',mimeType:'image/png',buffer:readFileSync(path.join(folder,'synthetic-control.png'))});await page.getByLabel('I have permission to use this real photo for outfit review.',{exact:true}).check();await page.getByRole('button',{name:'Upload reference photo',exact:true}).click();
  await expect(page.getByText('Photo saved privately outside the wardrobe. Confirm the facts below.',{exact:true})).toBeVisible();
  for(let n=0;n<control.garments.length;n++){
   if(n)await page.getByRole('button',{name:'Add garment',exact:true}).click();const g=control.garments[n];await page.getByLabel(`Clothing type ${n+1}`,{exact:true}).selectOption(g.category);
   if(g.colours.state==='observed')for(const c of g.colours.values)await page.getByLabel(`Add colour to item ${n+1}`,{exact:true}).selectOption(c);
   for(const f of ['pattern','style'])if(g[f].state==='observed'&&g[f].values.length===1)await page.getByLabel(`${f==='style'?'Style':'Pattern'} for item ${n+1}`,{exact:true}).selectOption(g[f].values[0]);
  }
  if(control.id==='DEV_LAYERS'){
   await page.getByText('Optional layering',{exact:true}).click();await page.getByRole('button',{name:'Add known layer',exact:true}).click();
   const over=await page.getByLabel('Layer 1 worn over',{exact:true}).locator('option').filter({hasText:'jacket'}).getAttribute('value');const under=await page.getByLabel('Layer 1 worn under',{exact:true}).locator('option').filter({hasText:'shirt'}).getAttribute('value');await page.getByLabel('Layer 1 worn over',{exact:true}).selectOption(over!);await page.getByLabel('Layer 1 worn under',{exact:true}).selectOption(under!);await page.getByLabel('I confirm layer 1 is actually worn in this order.',{exact:true}).check();
   await expect(page.getByLabel('Layer 1 worn over',{exact:true}).locator('option:checked')).toContainText('Jacket');
  }
  await page.getByLabel('What would you like to know about your outfit?',{exact:true}).fill(control.sources.goal);await page.getByLabel('I checked the clothes for the intended person',{exact:false}).check();
  const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith('/evaluate'));await page.getByRole('button',{name:'Review my outfit',exact:true}).click();const response=await pending;expect(response.status()).toBe(200);const result=await response.json();const feedback=result.occasion_feedback;
  const review=page.getByRole('region',{name:'Occasion suitability',exact:true});await expect(review.getByRole('heading',{name:feedback.presentation.summary,exact:true})).toBeVisible();const visible=await review.innerText();
  expect(feedback.version).toBe('active-review-request-feedback-1.4.5');
  if(control.id==='DEV_LAYERS'){expect(visible).toContain('jacket');expect(visible).toContain('over');expect(feedback.review_assessment.appearance_evaluation.dimensions.some((d:{dimension:string;garment_ids:string[]})=>d.dimension==='layering'&&d.garment_ids.length===2)).toBe(true);}
  if(control.id==='DEV_DRESS'){expect(visible).not.toContain('plain trousers');expect(response.request().postDataJSON().garments).toHaveLength(1);}
  if(control.id==='DEV_SPORT')expect(visible).toContain('sporty');
  if(control.id==='DEV_FORMAL')expect(visible).toContain('formal');
  if(control.id==='DEV_MIX')expect(visible).toContain('contrast');
  if(control.id==='DEV_UNKNOWN')expect(visible).toMatch(/Unknown|unknown|unconfirmed|not confirmed/);
  results.push({id:control.id,sent:response.request().postDataJSON(),result,visible});
 }
 writeFileSync(path.join(folder,'CORE_BROWSER_RESULTS.json'),JSON.stringify(results,null,2));
});



test("conditional occasion and concise feedback survive the normal authenticated workflow",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_CONDITIONAL_BROWSER!=="true","Separate conditional candidate control");
 const cases=JSON.parse(readFileSync(path.join(folder,"CONTROL_CASES.json"),"utf8"));
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,"SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json"),"utf8"));
 await page.addInitScript(t=>sessionStorage.setItem("smart_wardrobe_access_token",t),auth.access_token);
 const errors:string[]=[];page.on("pageerror",e=>errors.push(e.message));
 await page.route("**/api/**",async route=>{const req=route.request(),url=new URL(req.url());if(url.pathname.startsWith("/api/v1/outfit-reviews/clothes/")){
  if(req.method()==="POST"&&url.pathname.endsWith("/evaluate"))await fetch(origin+"/test-advance",{method:"POST",headers:{authorization:"Bearer "+token}});
  return route.fulfill({response:await route.fetch({url:origin+url.pathname+url.search,headers:{...req.headers(),authorization:"Bearer "+token}})});
 }if(req.method()!=="GET")return route.abort();return route.continue();});
 await page.goto("http://localhost:3000/outfit-review",{waitUntil:"domcontentloaded"});
 await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"synthetic-control.png",mimeType:"image/png",buffer:readFileSync(path.join(folder,"synthetic-control.png"))});
 await page.getByLabel("I have permission to use this real photo for outfit review.",{exact:true}).check();await page.getByRole("button",{name:"Upload reference photo",exact:true}).click();
 await expect(page.getByText("Photo saved privately outside the wardrobe. Confirm the facts below.",{exact:true})).toBeVisible();
 await page.getByLabel("Clothing type 1",{exact:true}).selectOption("shirt");for(const c of ["orange","white","navy"])await page.getByLabel("Add colour to item 1",{exact:true}).selectOption(c);
 await page.getByLabel("Pattern for item 1",{exact:true}).selectOption("striped");await page.getByLabel("Style for item 1",{exact:true}).selectOption("casual");
 await page.getByRole("button",{name:"Add garment",exact:true}).click();await page.getByLabel("Clothing type 2",{exact:true}).selectOption("trousers");for(const c of ["blue","grey"])await page.getByLabel("Add colour to item 2",{exact:true}).selectOption(c);
 await page.getByLabel("Pattern for item 2",{exact:true}).selectOption("checked");await page.getByLabel("Style for item 2",{exact:true}).selectOption("smart_casual");
 const question=page.getByLabel("What would you like to know about your outfit?",{exact:true}),confirm=page.getByLabel("I checked the clothes for the intended person",{exact:false}),submit=page.getByRole("button",{name:"Review my outfit",exact:true}),output=[];
 for(const control of cases){await question.fill(control.sources.goal);await expect(confirm).not.toBeChecked();await expect(page.getByRole("region",{name:"Occasion suitability",exact:true})).toHaveCount(0);await confirm.check();
  const wait=page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname.endsWith("/evaluate"));await submit.click();const response=await wait;expect(response.status()).toBe(200);const result=await response.json(),f=result.occasion_feedback,a=f.review_assessment,e=a.appearance_evaluation;
  expect(f.version).toBe("active-review-request-feedback-1.4.6");expect(e.version).toBe("review-appearance-heuristics-1.3.2");expect(e.scores).toBeNull();
  const review=page.getByRole("region",{name:"Occasion suitability",exact:true});await expect(review.getByRole("heading",{name:f.presentation.summary,exact:true})).toBeVisible();const visible=await review.innerText();
  for(const d of e.dimensions)if(d.display!==false)await expect(review.getByText(d.text,{exact:true}).first()).toBeVisible();
  expect(visible).not.toMatch(/trousers helps|contrasting colour direction|blue-family|universally unsuitable|supported exact representation/);
  if(control.sources.goal.includes("if im")){expect(a.request.unresolved).toHaveLength(0);expect(a.request.clauses).toHaveLength(0);expect(a.request.occasions[0].interpretation.role).toBe("presenter");expect(visible).toContain("trousers help create");expect(visible).not.toContain("if-then clothing rule");}
  if(control.sources.goal.includes("plain shirt")){expect(a.requirements[0].truth).toBe(false);expect(visible).toContain("consider a plain shirt");}
  if(control.sources.goal.includes("without changing")){expect(visible).toContain("Keep your shirt");expect(e.advice.every((v:{garment_ids:string[]})=>!v.garment_ids.includes(response.request().postDataJSON().garments[0].id))).toBe(true);}
  output.push({id:control.id,sent:response.request().postDataJSON(),result,visible,verification:control.verification});
 }
 expect(errors).toEqual([]);writeFileSync(path.join(folder,"CONDITIONAL_BROWSER_RESULTS.json"),JSON.stringify(output,null,2));await page.screenshot({path:path.join(folder,"conditional-result.png")});
});

test("conversational request scopes and suggestions survive the normal authenticated workflow",async({page})=>{
 test.skip(process.env.SMART_WARDROBE_CONVERSATION_BROWSER!=="true","Separate conversational candidate control");
 test.setTimeout(60000);
 const allCases=JSON.parse(readFileSync(path.join(folder,"CONTROL_CASES.json"),"utf8"));
 const finalUI=process.env.SMART_WARDROBE_FINAL_UI_EVIDENCE;
 const cases=finalUI?allCases.filter((c:{id:string})=>['CPU_colour_link','CPU_interviewer','CPU_sleeves_permission','CPU_keep_colours'].includes(c.id)):allCases;
 if(finalUI)expect(cases).toHaveLength(4);
 const auth=JSON.parse(readFileSync(path.join(process.env.LOCALAPPDATA!,"SmartWardrobe/reviews/reviewer_comprehensive_20261128/AUTH.private.json"),"utf8"));
 await page.addInitScript(t=>sessionStorage.setItem("smart_wardrobe_access_token",t),token);
 const errors:string[]=[];page.on("pageerror",e=>errors.push(e.message));
 await page.route("**/api/**",async route=>{const req=route.request(),url=new URL(req.url());if(url.pathname.startsWith("/api/v1/outfit-reviews/clothes/")){
  if(req.method()==="POST"&&url.pathname.endsWith("/evaluate"))await fetch(origin+"/test-advance",{method:"POST",headers:{authorization:"Bearer "+token}});
  return route.fulfill({response:await route.fetch({url:origin+url.pathname+url.search,headers:{...req.headers(),authorization:"Bearer "+token}})});
 }if(url.pathname==='/api/v1/account/profile'&&req.method()==='GET')return route.fulfill({json:auth.profile});
 if(finalUI&&req.method()==='GET')return route.fulfill({json:url.pathname.endsWith('/activity')?{jobs:[]}:[]});
 if(req.method()!=="GET")return route.abort();return route.continue();});
 await page.goto("http://localhost:3000/outfit-review",{waitUntil:"domcontentloaded"});
 await page.getByLabel("JPEG or PNG",{exact:false}).setInputFiles({name:"synthetic-control.png",mimeType:"image/png",buffer:readFileSync(path.join(folder,"synthetic-control.png"))});
 await page.getByLabel("I have permission to use this real photo for outfit review.",{exact:true}).check();await page.getByRole("button",{name:"Upload reference photo",exact:true}).click();
 await expect(page.getByText("Photo saved privately outside the wardrobe. Confirm the facts below.",{exact:true})).toBeVisible();
 await page.getByLabel("Clothing type 1",{exact:true}).selectOption("shirt");for(const c of ["orange","white","navy"])await page.getByLabel("Add colour to item 1",{exact:true}).selectOption(c);
 await page.getByLabel("Pattern for item 1",{exact:true}).selectOption("striped");await page.getByLabel("Style for item 1",{exact:true}).selectOption("casual");await page.getByLabel("Sleeve length for item 1",{exact:true}).selectOption("short");await page.getByLabel("Sleeve state for item 1",{exact:true}).selectOption("not_rolled");
 await page.getByRole("button",{name:"Add garment",exact:true}).click();await page.getByLabel("Clothing type 2",{exact:true}).selectOption("trousers");for(const c of ["blue","grey"])await page.getByLabel("Add colour to item 2",{exact:true}).selectOption(c);
 await page.getByLabel("Pattern for item 2",{exact:true}).selectOption("checked");await page.getByLabel("Style for item 2",{exact:true}).selectOption("smart_casual");
 const question=page.getByLabel("What would you like to know about your outfit?",{exact:true}),confirm=page.getByLabel("I checked the clothes for the intended person",{exact:false}),submit=page.getByRole("button",{name:"Review my outfit",exact:true}),output=[];
 for(const control of cases){await question.fill(control.sources.goal);await expect(confirm).not.toBeChecked();await expect(page.getByRole("region",{name:"Occasion suitability",exact:true})).toHaveCount(0);await confirm.check();
  const wait=page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname.endsWith("/evaluate"));await submit.click();const response=await wait;expect(response.status()).toBe(200);const result=await response.json(),f=result.occasion_feedback,a=f.review_assessment,e=a.appearance_evaluation;
  expect(f.version).toBe("active-review-request-feedback-1.4.7");expect(e.version).toBe("review-appearance-heuristics-1.3.3");expect(e.scores).toBeNull();
  const review=page.getByRole("region",{name:"Occasion suitability",exact:true});await expect(review.getByRole("heading",{name:f.presentation.summary,exact:true})).toBeVisible();const visible=await review.innerText();
  for(const d of e.dimensions)if(d.display!==false)await expect(review.getByText(d.text,{exact:true}).first()).toBeVisible();
  expect(visible).not.toMatch(/trousers helps|contrasting colour direction|blue-family|universally unsuitable|supported exact representation/);
  if(control.id==='CPU_alternative'){expect(visible).toContain('plain counterpart');expect(a.requirements).toHaveLength(0);expect(e.clarifications).toHaveLength(0);}
  if(control.id==='CPU_colour_link'){expect(e.dimensions.map((d:{dimension:string})=>d.dimension)).toEqual(['colour']);expect(visible).not.toContain('Your striped shirt');}
  if(control.id==='CPU_existential'){expect(visible).toContain('At least one garment');expect(a.requirements[0].quantifier).toBe('exists');}
  if(control.id==='CPU_sleeves_permission'){expect(a.requirements[0].truth).toBe(true);expect(e.dimensions.every((d:{dimension:string})=>d.dimension==='requirements')).toBe(true);}
  if(control.id==='CPU_keep_both'){expect(e.advice).toHaveLength(0);expect(e.restriction_bindings[0].garment_ids).toHaveLength(2);}
  if(control.id==='CPU_keep_colours'){expect(e.advice[0].preserved_attributes).toEqual(['colours']);expect(visible).toContain('same blue and grey');}
  if(control.id==='CPU_preference_acceptance'){expect(visible).toContain('explicitly said');expect(e.advice).toHaveLength(0);}
  if(control.id==='CPU_partial_role'){expect(e.clarifications.length).toBeGreaterThan(0);expect(e.advice[0].garment_ids).toEqual([response.request().postDataJSON().garments[1].id]);expect(visible).toContain('more professional');}
  if(control.id==='CPU_interviewer'){expect(visible).toContain('conducting an interview');expect(visible).not.toContain('being interviewed');}
  if(control.id==='C01'){expect(e.clarifications).toHaveLength(0);expect(a.request.clauses).toHaveLength(0);}
  if(control.id==='C03'){expect(visible).toContain('change is optional');expect(e.restriction_bindings).toHaveLength(0);}
  if(control.id==='C04')expect(visible).toContain('not the only factor');
  if(control.id==='C05'){expect(visible).toContain('plain counterpart');expect(e.clarifications).toHaveLength(0);expect(a.requirements).toHaveLength(0);}
  if(control.id==='C06'){expect(f.presentation.summary).toContain('related blue tones');expect(e.dimensions.map((d:{dimension:string})=>d.dimension)).toEqual(['colour']);}
  if(['C07','C18','T08'].includes(control.id)){expect(f.presentation.summary).toContain('smarter');expect(f.presentation.improvement).toContain('smarter');expect(e.advice.some((v:{dimension:string})=>v.dimension==='appearance_target')).toBe(true);}
  if(control.id==='C08'){expect(e.advice).toHaveLength(0);expect(e.restriction_bindings[0].garment_ids).toHaveLength(2);}
  if(control.id==='C09')expect(e.advice[0].preserved_attributes).toEqual(['colours']);
  if(control.id==='C10'){expect(a.request.occasions[0].interpretation.role).toBe('attendee');expect(e.clarifications).toHaveLength(0);}
  if(control.id==='C11'){expect(visible).toContain('conducting an interview');expect(visible).not.toContain('job interview');}
  if(control.id==='C12'){expect(visible).toContain('too formal');expect(e.advice).toHaveLength(0);}
  if(control.id==='C13'){expect(visible).toContain('explicitly said');expect(e.advice).toHaveLength(0);}
  if(['C14','T06'].includes(control.id)){expect(visible).toContain('At least one garment');expect(a.requirements[0].quantifier).toBe('exists');expect(a.requirements[0].truth).toBe(false);}
  if(control.id==='C15'){expect(visible).toContain('short sleeves');expect(e.dimensions.every((d:{dimension:string})=>d.dimension==='requirements')).toBe(true);}
  if(control.id==='C16')expect(a.requirements[0].truth).toBe(true);
  if(control.id==='C17'){expect(visible).toContain('which contributes more');expect(e.dimensions.some((d:{dimension:string})=>d.dimension==='pattern')).toBe(true);expect(e.dimensions.some((d:{dimension:string})=>d.dimension==='colour')).toBe(true);}
  if(control.id==='C19'){expect(a.request.occasions[0].interpretation.context).toBe('social.date');expect(e.advice.every((v:{garment_ids:string[]})=>v.garment_ids.includes(response.request().postDataJSON().garments[1].id))).toBe(true);}
  if(control.id==='C20'){expect(e.clarifications).toHaveLength(1);expect(visible).toContain('more professional');expect(e.advice[0].garment_ids).toEqual([response.request().postDataJSON().garments[1].id]);}
  if(['T10','T11'].includes(control.id)){expect(a.request.unresolved.length).toBeGreaterThan(0);expect(e.advice).toHaveLength(0);}
  if(control.id==='T12'){expect(e.advice).toHaveLength(0);expect(e.restriction_bindings[0].garment_ids).toHaveLength(2);}
  output.push({id:control.id,sent:response.request().postDataJSON(),result,visible,verification:control.verification});
 }
 expect(errors).toEqual([]);writeFileSync(path.join(folder,"CONVERSATION_BROWSER_RESULTS.json"),JSON.stringify(output,null,2));await page.screenshot({path:path.join(folder,"conversation-result.png")});
 if(finalUI){
  writeFileSync(path.join(finalUI,'REVIEWER_ACTUAL_ROUTE_RESULTS.private.json'),JSON.stringify({scope:'disposable authenticated routes; retained NLP; synthetic manual test inventory; no inference',results:output},null,2));
  await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:path.join(finalUI,'reviewer-desktop.private.png'),fullPage:true});
  await page.setViewportSize({width:390,height:844});
  const size=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));expect(size.scroll).toBeLessThanOrEqual(size.width);
  await page.screenshot({path:path.join(finalUI,'reviewer-mobile.private.png'),fullPage:true});
 }
});
