/** Actual browser rendering of retained ranking facts. No live writes or NLP. */
import {test,expect} from '@playwright/test';
import {mkdtempSync,writeFileSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createServer,type Server} from 'node:http';
import {createRequire} from 'node:module';
let server:Server,origin:string;
test.beforeAll(async()=>{
 const front=path.resolve(__dirname,'..'),folder=mkdtempSync(path.join(tmpdir(),'wardrobe-recommender-browser-'));
 const archive=process.env.SMART_WARDROBE_RECOMMENDER_BASELINE;
 if(!archive)throw new Error('Explicit retained development baseline required');
 const cases=JSON.parse(readFileSync(archive,'utf8'));
 const loader=path.join(folder,'loader.cjs'),entry=path.join(folder,'entry.tsx');
 writeFileSync(loader,`const ts=require(${JSON.stringify(require.resolve('typescript'))});module.exports=s=>ts.transpileModule(s,{compilerOptions:{jsx:ts.JsxEmit.ReactJSX,module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2020}}).outputText;`);
 writeFileSync(entry,`import React from 'react';import {createRoot} from 'react-dom/client';import Fashion from ${JSON.stringify(path.join(front,'components/FashionCompatibilityExplanation'))};import Context from ${JSON.stringify(path.join(front,'components/MixedContextExplanation'))};import Assistant from ${JSON.stringify(path.join(front,'components/OutfitAssistant'))};const cases=${JSON.stringify(cases)};createRoot(document.getElementById('app')!).render(location.search.includes('assistant')?<Assistant/>:<main>{cases.filter(c=>c.decision.status==='Selected').map(c=><article key={c.id} aria-label={c.id}><h1>{c.raw}</h1><Context value={c.decision.context}/><Fashion value={c.decision.fashion} items={c.decision.items}/></article>)}</main>);`);
 const webpack=createRequire(path.join(front,'package.json'))('next/dist/compiled/webpack/webpack').webpack;
 await new Promise<void>((resolve,reject)=>webpack({mode:'development',devtool:false,entry,output:{path:folder,filename:'browser.js'},resolve:{extensions:['.ts','.tsx','.js'],alias:{'@':front},modules:[path.join(front,'node_modules'),'node_modules']},module:{rules:[{test:/\.tsx?$/,exclude:/node_modules/,use:loader}]},plugins:[new webpack.DefinePlugin({'process.env':JSON.stringify({NODE_ENV:'development',__NEXT_ROUTER_BASEPATH:'',__NEXT_TRAILING_SLASH:false})})]},(error:Error|null,stats:{hasErrors:()=>boolean;toString:()=>string})=>error||stats.hasErrors()?reject(error??new Error(stats.toString())):resolve()));
 server=createServer((req,res)=>{res.setHeader('Content-Type',req.url==='/browser.js'?'application/javascript':'text/html');res.end(req.url==='/browser.js'?readFileSync(path.join(folder,'browser.js')):'<div id="app"></div><script src="/browser.js"></script>');});
 await new Promise<void>(resolve=>server.listen(0,'127.0.0.1',resolve));origin=`http://127.0.0.1:${(server.address() as {port:number}).port}`;
});
test.afterAll(async()=>{if(server)await new Promise<void>(resolve=>server.close(()=>resolve()));});

test('reported practical requests use registered garments and persist explicit ratings',async({page})=>{
 test.setTimeout(240000);
 test.skip(process.env.SMART_WARDROBE_PRACTICAL_BROWSER!=='true','Explicit private disposable registered source only');
 const backend=process.env.SMART_WARDROBE_RECOMMENDER_ROUTE_ORIGIN!;
 const auth=JSON.parse(readFileSync(process.env.SMART_WARDROBE_RECOMMENDER_BROWSER_AUTH!,'utf8'));
 const errors:string[]=[];let candidateReads=0;page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/api/v1/**',async route=>{const u=new URL(route.request().url());if(u.pathname.includes('/candidate'))candidateReads++;const response=await route.fetch({url:backend+u.pathname+u.search});await route.fulfill({response});});
 await page.addInitScript(({token,profile_id})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile_id);},auth);
 await page.goto('http://localhost:3000/assistant');
 await page.getByRole('combobox',{name:'Select active wardrobe profile',exact:true}).selectOption(auth.profile_id);
 await expect(page.getByRole('button',{name:'Suggest an outfit',exact:true})).toBeDisabled();
 const captured:unknown[]=[];
 await page.setViewportSize({width:1440,height:1000});
 for(const raw of ["I'm going shopping with my friends",process.env.SMART_WARDROBE_PRACTICAL_ACTUAL_NLP==='true'?'I want to look sporty':'I want to look sporty.','I need black trousers.',"I'm a candidate for a job interview."]){
  await page.getByLabel('What would you like to wear?',{exact:true}).fill(raw);
  const pending=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
  await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();
  const result=await pending;expect(result.status()).toBe(201);const payload=await result.json();captured.push(payload);
  expect(payload.recommendation.registered_wardrobe_display.scope).toBe('owned_confirmed_registered_only');
  expect(payload.recommendation.provenance.registered_wardrobe_selection.version).toBe('registered-wardrobe-quality-1.2.0');
  const card=page.getByTestId('recommendation-result');await expect(card).toBeVisible();
  await expect(card.getByRole('button',{name:'Like this outfit',exact:true})).toBeEnabled({timeout:60000});
  await expect(card.getByText(/Development mixed-source/)).toHaveCount(0);
  await expect(card.locator('img')).not.toHaveCount(0);
  await expect(card.getByLabel('Selection details and limitations')).not.toHaveAttribute('open','');
  await expect(card.getByRole('region',{name:'Fashion compatibility v2',exact:true})).not.toBeVisible();
  await expect(card.getByRole('region',{name:'Why this outfit',exact:true})).toBeVisible();
  const image=await card.locator('img').first().boundingBox(),why=await card.getByRole('region',{name:'Why this outfit',exact:true}).boundingBox();
  expect(image&&why&&image.y<why.y).toBeTruthy();
  await expect(card.getByRole('link',{name:'Visualise outfit',exact:true})).toHaveAttribute('href',`/try-on?recommendation=${payload.recommendation.id}`);
  if(raw.includes('interview')){
   const assessment=payload.recommendation.registered_wardrobe_display.decision.evidence_assessment;
   expect(assessment.target).toBe('smart casual');expect(assessment.target_authority).toBe('prototype_convention');
   expect(assessment.actual_occasion_suitability).toBe('not_independently_established');
   await expect(card.getByText('This style target is a general starting point. Check any dress code for your event.')).toBeVisible();
  }
  if(raw==='I need black trousers.'){
   await card.getByRole('button',{name:'Like this outfit',exact:true}).click();
   await expect(card.getByText(/Liked outfit saved/)).toBeVisible();
   await page.reload();await expect(page.getByTestId('recommendation-result')).toBeVisible({timeout:60000});await expect(page.getByText('Your saved rating: liked.',{exact:true})).toBeVisible({timeout:30000});
   await expect(page.getByRole('button',{name:'Like this outfit',exact:true})).toHaveAttribute('aria-pressed','true');
   await expect(page.getByRole('button',{name:'Like this outfit',exact:true})).toHaveClass(/bg-emerald-100/);
   await page.getByRole('button',{name:'Dislike this outfit',exact:true}).click();
   await expect(page.getByText(/Disliked outfit saved/)).toBeVisible();
   await page.reload();await expect(page.getByTestId('recommendation-result')).toBeVisible({timeout:60000});await expect(page.getByText('Your saved rating: disliked.',{exact:true})).toBeVisible({timeout:30000});
   await expect(page.getByRole('button',{name:'Dislike this outfit',exact:true})).toHaveAttribute('aria-pressed','true');
   await expect(page.getByRole('button',{name:'Dislike this outfit',exact:true})).toHaveClass(/bg-rose-100/);
   await page.getByRole('button',{name:'New Chat',exact:true}).click();
   await page.getByLabel('What would you like to wear?',{exact:true}).fill(raw);
   const next=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
   await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();
   const fresh=await next;expect([200,201]).toContain(fresh.status());const changed=await fresh.json();
   if(fresh.status()===200){expect(changed.replayed).toBe(true);expect(changed.outcome).toBe('Selected');expect(changed.complete).toBe(true);}
   captured.push(changed);
   const prior=payload.recommendation.provenance.registered_wardrobe_selection.decision.selected.key;
   expect(changed.recommendation.provenance.registered_wardrobe_selection.personalization.feedback.some((v:{outfit:unknown;verdict:string})=>JSON.stringify(v.outfit)===JSON.stringify(prior)&&v.verdict==='dislike')).toBe(true);
   await expect(page.getByTestId('recommendation-result')).toBeVisible();
  }
  if(process.env.SMART_WARDROBE_PRACTICAL_EVIDENCE){
   await page.evaluate(()=>window.scrollTo(0,0));
   await page.screenshot({path:path.join(process.env.SMART_WARDROBE_PRACTICAL_EVIDENCE,`result-${captured.length}.private.png`),fullPage:true});
   if(raw.includes('shopping')){
    await page.setViewportSize({width:390,height:844});await card.scrollIntoViewIfNeeded();
    const layout=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));expect(layout.scroll).toBeLessThanOrEqual(layout.width);
    await page.screenshot({path:path.join(process.env.SMART_WARDROBE_PRACTICAL_EVIDENCE,'assistant-mobile.private.png'),fullPage:true});await page.setViewportSize({width:1440,height:1000});
   }
  }
  await page.getByRole('button',{name:'New Chat',exact:true}).click();
 }
 if(process.env.SMART_WARDROBE_PRACTICAL_EVIDENCE)writeFileSync(path.join(process.env.SMART_WARDROBE_PRACTICAL_EVIDENCE,process.env.SMART_WARDROBE_PRACTICAL_ACTUAL_NLP==='true'?'BROWSER_ACTUAL_NLP_RESULTS.private.json':'BROWSER_RESULTS.private.json'),JSON.stringify({scope:'private registered source copy, isolated bearer auth and database',shopping_syntax:process.env.SMART_WARDROBE_PRACTICAL_ACTUAL_NLP==='true'?'genuine authorized targeted CPU execution, replayed without another model call':'authored dependency control, not fresh parser evidence',other_language:'retained genuine model annotations',results:captured},null,2));
 expect(candidateReads).toBe(0);
 await expect(page.getByText('Try the candidate recommender (development)',{exact:true})).toHaveCount(0);
 expect(errors).toEqual([]);
 await page.unrouteAll({behavior:'wait'});
});

test('candidate testing uses authenticated registered facts without replacing the stable assistant',async({page})=>{
 test.skip(process.env.SMART_WARDROBE_CANDIDATE_BROWSER!=='true','Explicit isolated candidate test only');
 const backend=process.env.SMART_WARDROBE_RECOMMENDER_ROUTE_ORIGIN!;
 const auth=JSON.parse(readFileSync(process.env.SMART_WARDROBE_RECOMMENDER_BROWSER_AUTH!,'utf8'));
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
 await page.route('**/api/v1/**',async route=>{const u=new URL(route.request().url());const response=await route.fetch({url:backend+u.pathname+u.search});await route.fulfill({response});});
 await page.addInitScript(({token,profile_id})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile_id);},auth);
 await page.goto(process.env.SMART_WARDROBE_CANDIDATE_SITE??origin+'/?assistant');
 await page.getByText('Try the candidate recommender (development)',{exact:true}).click();
 const candidate=page.getByRole('region',{name:'Candidate recommender',exact:true});
 await candidate.getByLabel('Candidate outfit request',{exact:true}).fill('Choose a white shirt made of cotton with black trousers.');
 await candidate.getByRole('button',{name:'Test candidate request',exact:true}).click();
 await expect(candidate.getByRole('region',{name:'Candidate outfit result'})).toBeVisible();
 await expect(candidate.getByText(/Candidate language understanding is under test/)).toBeVisible();
 await expect(candidate.locator('img')).not.toHaveCount(0);
 if(process.env.SMART_WARDROBE_CANDIDATE_EVIDENCE)await page.screenshot({path:path.join(process.env.SMART_WARDROBE_CANDIDATE_EVIDENCE,'candidate-selected.png'),fullPage:true});
 await candidate.getByLabel('Refine or clarify this candidate request',{exact:true}).fill('The shirt must also have a round neckline.');
 await candidate.getByRole('button',{name:'Send candidate follow-up',exact:true}).click();
 await expect(candidate.getByRole('button',{name:'New candidate conversation',exact:true})).toBeEnabled();
 await expect(candidate.getByLabel('Refine or clarify this candidate request',{exact:true})).toHaveValue('');
 await candidate.getByText('Captured typed requirements',{exact:true}).click();
 await expect(candidate.getByText(/Neckline: round/)).toBeVisible();
 await expect(candidate.getByText(/Material label: cotton/)).toBeVisible();
 await candidate.getByRole('button',{name:'New candidate conversation',exact:true}).click();
 await candidate.getByLabel('Candidate outfit request',{exact:true}).fill('Please pick a shirt whose pattern is patchwork.');
 await candidate.getByRole('button',{name:'Test candidate request',exact:true}).click();
 await expect(candidate.getByRole('heading',{name:'This request needs a change',exact:true})).toBeVisible();
 await expect(candidate.getByRole('region',{name:'Candidate outfit result'})).toHaveCount(0);
 await expect(page.getByLabel('What would you like to wear?',{exact:true})).toHaveValue('');
 await candidate.getByRole('button',{name:'New candidate conversation',exact:true}).click();
 let failedDeliveries=0;
 await page.route('**/api/v1/recommendations/candidate',async route=>{
  if(route.request().method()==='POST'&&failedDeliveries++===0){await route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'Not enough available RAM for CPU language processing. Free optional memory and retry manually.'})});return;}
  const u=new URL(route.request().url());const response=await route.fetch({url:backend+u.pathname+u.search});await route.fulfill({response});
 });
 await candidate.getByLabel('Candidate outfit request',{exact:true}).fill('Choose a white shirt made of cotton with black trousers.');
 await candidate.getByRole('button',{name:'Test candidate request',exact:true}).click();
 await expect(candidate.getByRole('alert')).toContainText('Not enough available RAM');
 await expect(candidate.getByRole('button',{name:'Retry this candidate request',exact:true})).toBeVisible();
 expect(failedDeliveries).toBe(1);
 if(process.env.SMART_WARDROBE_CANDIDATE_EVIDENCE)await page.screenshot({path:path.join(process.env.SMART_WARDROBE_CANDIDATE_EVIDENCE,'candidate-resource-error.png'),fullPage:true});
 await candidate.getByRole('button',{name:'Retry this candidate request',exact:true}).click();
 await expect(candidate.getByRole('region',{name:'Candidate outfit result'})).toBeVisible();
 expect(failedDeliveries).toBe(2);
 expect(errors).toEqual([]);
});
test('retained neutral, required, optional and contextual selections remain readable',async({page})=>{
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
 await page.goto(origin);
 const black=page.getByRole('article',{name:'black_lower',exact:true});
 await expect(black.getByText(/Recorded colours:/)).toBeVisible();
 await expect(black.getByText('Shared colours or style labels alone do not establish attractiveness or occasion suitability.')).toBeVisible();
 await expect(black.getByText(/Recorded colour comparison:/)).not.toBeVisible();
 await black.getByText('How the compatibility ranking was calculated').click();
 await expect(black.getByText(/Recorded colour comparison:/)).toBeVisible();
 await expect(page.getByRole('article',{name:'shopping',exact:true}).getByText(/Context:/)).toBeVisible();
 await expect(page.getByRole('article',{name:'optional',exact:true})).toBeVisible();
 expect(await page.locator('article').count()).toBe(9);expect(errors).toEqual([]);
});

test('normal assistant submits corrected requests to real authenticated disposable routes',async({page})=>{
 const backend=process.env.SMART_WARDROBE_RECOMMENDER_ROUTE_ORIGIN,authFile=process.env.SMART_WARDROBE_RECOMMENDER_BROWSER_AUTH;
 test.skip(!backend||!authFile,'Requires the isolated authenticated route fixture, never a live account');
 const auth=JSON.parse(readFileSync(authFile!,'utf8'));const posts:string[]=[];
 const finalization=process.env.SMART_WARDROBE_FINALIZATION_BROWSER==='true';let availabilityReads=0;
 let releaseRating:()=>void=()=>{};const ratingGate=new Promise<void>(resolve=>{releaseRating=resolve;});let heldRating=false;
 page.on('pageerror',error=>{throw error;});
 await page.route('**/api/v1/**',async route=>{
  const url=new URL(route.request().url());
  if(finalization&&url.pathname==='/api/v1/recommendations/capabilities'&&availabilityReads++===0){await route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'Temporary service check failure.'})});return;}
  if(finalization&&route.request().method()==='GET'&&/\/recommendations\/[^/]+\/feedback$/.test(url.pathname)&&!heldRating){heldRating=true;await ratingGate;await route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'Temporary rating check failure.'})});return;}
  if(route.request().method()==='POST'&&url.pathname==='/api/v1/recommendations')posts.push(route.request().postDataJSON().request_text);
  const response=await route.fetch({url:backend+url.pathname+url.search});await route.fulfill({response});
 });
 await page.addInitScript(({token,profile_id})=>{sessionStorage.setItem('smart_wardrobe_access_token',token);sessionStorage.setItem('smart_wardrobe_profile_id',profile_id);},auth);
 await page.goto(process.env.SMART_WARDROBE_FINALIZATION_SITE??origin+'/?assistant');
 await expect(page.getByRole('heading',{name:'Outfit Assistant',exact:true})).toBeVisible({timeout:10000});
 if(finalization){
  await expect(page.getByRole('heading',{name:'Could not check recommendation availability',exact:true})).toBeVisible();
  await page.getByLabel('What would you like to wear?').fill('I need black trousers.');
  expect(availabilityReads).toBe(1);expect(posts).toHaveLength(0);
  await page.getByRole('button',{name:'Check availability again',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Could not check recommendation availability',exact:true})).toHaveCount(0);
  await expect(page.getByLabel('What would you like to wear?')).toHaveValue('I need black trousers.');
  expect(posts).toHaveLength(0);
 }
 const registered=process.env.SMART_WARDROBE_RECOMMENDER_REGISTERED==='true';
 for(const raw of [registered?'I need black trousers.':'I need a shirt that is black and plain.',"I don't want shorts, give me trousers instead."]){
  await page.getByLabel('What would you like to wear?').fill(raw);
  await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();
  await expect(page.getByTestId('recommendation-result')).toBeVisible({timeout:60000});
  await expect(page.getByTestId('recommendation-result').getByText(/Recorded colours:/)).toBeVisible();
  if(registered){
   await expect(page.getByRole('region',{name:'Recommendation evidence'})).toBeVisible();
   await expect(page.getByTestId('recommendation-result').getByText(/Selected from this account/)).toBeVisible();
   await expect(page.getByTestId('recommendation-result').getByText(/Development mixed-source recommendation/)).toHaveCount(0);
   if(finalization&&raw==='I need black trousers.'){
    await expect(page.getByText('Checking your current outfit rating…',{exact:true})).toBeVisible();
    await expect(page.getByRole('button',{name:'Like this outfit',exact:true})).toBeDisabled();
    releaseRating();
    await expect(page.getByText('Could not check your current rating. No preference was changed.',{exact:true})).toBeVisible();
    await expect(page.getByRole('button',{name:'Like this outfit',exact:true})).toBeDisabled();
    await page.getByRole('button',{name:'Check current rating again',exact:true}).click();
   }
   await page.getByRole('button',{name:'Like this outfit',exact:true}).click();
   await expect(page.getByText(/Explicit feedback saved.*exact complete outfit/)).toBeVisible();
   await expect(page.getByRole('button',{name:'Like this outfit',exact:true})).toHaveAttribute('aria-pressed','true');
   if(finalization&&raw==='I need black trousers.'){
    await page.getByRole('button',{name:'Save as outfit',exact:true}).click();
    await expect(page.getByRole('button',{name:'Saved as outfit',exact:true})).toBeDisabled();
    const alternative=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/v1/recommendations');
    await page.getByRole('button',{name:'Suggest another outfit',exact:true}).click();
    const response=await alternative;expect(response.status()).toBe(201);
    const data=await response.json();expect(data.recommendation.request_text).toBe(raw);
    expect(data.recommendation.registered_continuation.ordinal).toBe(1);
    await expect(page.getByTestId('recommendation-result')).toBeVisible();
   }
   await page.getByRole('button',{name:'Edit this request',exact:true}).click();
   await expect(page.getByLabel('What would you like to wear?')).toHaveValue(raw);
   await expect(page.getByTestId('recommendation-result')).toHaveCount(0);
  }
  await page.getByRole('button',{name:'New Chat',exact:true}).click();
  await expect(page.getByTestId('recommendation-result')).toHaveCount(0);
 }
 await page.getByLabel('What would you like to wear?').fill('Please buy me a black shirt.');
 await page.getByRole('button',{name:'Suggest an outfit',exact:true}).click();
 await expect(page.getByRole('heading',{name:'No outfit generated',exact:true})).toBeVisible();
 await expect(page.getByTestId('recommendation-result')).toHaveCount(0);
 if(registered){
  await page.getByRole('button',{name:'Edit this request',exact:true}).click();
  await expect(page.getByLabel('What would you like to wear?')).toHaveValue('Please buy me a black shirt.');
  await expect(page.getByRole('heading',{name:'No outfit generated',exact:true})).toHaveCount(0);
 }
 expect(posts).toHaveLength(finalization?4:3);
});

