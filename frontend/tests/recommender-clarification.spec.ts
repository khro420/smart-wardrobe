/** Chrome component verification using retained partial-state CPU fixtures.
 * No production endpoint, real wearer answer or fresh model output is implied. */
import { test, expect } from "@playwright/test";
import { mkdtempSync, writeFileSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { createServer, type Server } from "node:http";
import { createRequire } from "node:module";
let server: Server, origin: string;
test.beforeAll(async () => {
  const front = path.resolve(__dirname, ".."), folder = mkdtempSync(path.join(tmpdir(), "wardrobe-clarification-"));
  const input = process.env.SMART_WARDROBE_CLARIFICATION_PREVIEW;
  if (!input) throw new Error("Explicit retained CPU fixture required");
  const fixture = JSON.parse(readFileSync(input, "utf8"));
  const loader = path.join(folder, "loader.cjs"), entry = path.join(folder, "entry.tsx");
  writeFileSync(loader, `const ts=require(${JSON.stringify(require.resolve("typescript"))});module.exports=s=>ts.transpileModule(s,{compilerOptions:{jsx:ts.JsxEmit.ReactJSX,module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2020}}).outputText;`);
  writeFileSync(entry, `import React,{useState} from 'react';import{createRoot}from'react-dom/client';import View from ${JSON.stringify(path.join(front, "components/RecommendationClarification"))};const all=${JSON.stringify(fixture)};const params=new URLSearchParams(location.search);const name=params.get('case');const fixture=name?all[name]:all;function Preview(){const[value,setValue]=useState(fixture.pending);const select=fixture.confirmed&&params.get('unwired')!=='1'?(choice)=>{if(!fixture.confirmed[choice])throw Error('Unoffered choice');setValue(fixture.confirmed[choice]);}:undefined;return <View value={value} onContextChoice={select} onAnswer={()=>{if(fixture.confirmed)throw Error('Context choice must not execute NLP');setValue(fixture.ready);}}/>;}createRoot(document.getElementById('app')!).render(<Preview/>);`);
  const webpack = createRequire(path.join(front, "package.json"))("next/dist/compiled/webpack/webpack").webpack;
  await new Promise<void>((resolve, reject) => webpack({ mode: "development", devtool: false, entry, output: { path: folder, filename: "browser.js" }, resolve: { extensions: [".ts", ".tsx", ".js"], modules: [path.join(front, "node_modules"), "node_modules"] }, module: { rules: [{ test: /\.tsx?$/, exclude: /node_modules/, use: loader }] } }, (error: Error | null, stats: { hasErrors: () => boolean; toString: () => string }) => error || stats.hasErrors() ? reject(error ?? new Error(stats.toString())) : resolve()));
  server = createServer((req, res) => { res.setHeader("Content-Type", req.url === "/browser.js" ? "application/javascript; charset=utf-8" : "text/html; charset=utf-8"); res.end(req.url === "/browser.js" ? readFileSync(path.join(folder, "browser.js")) : '<meta charset="utf-8"><div id="app"></div><script src="/browser.js"></script>'); });
  await new Promise<void>(resolve => server.listen(0, "127.0.0.1", resolve));
  origin = `http://127.0.0.1:${(server.address() as { port: number }).port}`;
});

test("genuine retained batch presentation clarification keeps the clothing requirement", async ({ page }) => {
  await page.goto(origin + "?case=fresh");
  await expect(page.getByText("I understood your occasion as a university presentation.")).toBeVisible();
  await expect(page.getByText("Your understood clothing requirements have been kept.")).toBeVisible();
  await expect(page.getByText(/does not mean your wording was unclear/)).toHaveCount(0);
  await page.getByRole("button", { name: "I’m giving the presentation" }).click();
  await expect(page.getByRole("heading", { name: "Your request is ready" })).toBeVisible();
  await expect(page.getByText("Your understood clothing requirements have been kept.")).toBeVisible();
  await expect(page.locator("body")).not.toContainText("plan_sha256");
});

test("corrected interview replay asks only the missing role", async ({ page }) => {
  await page.goto(origin + "?case=interview_replay");
  await expect(page.getByText("I understood your occasion as a job interview.")).toBeVisible();
  await page.getByRole("button", { name: "I’m interviewing applicants" }).click();
  await expect(page.getByRole("heading", { name: "Your request is ready" })).toBeVisible();
  await expect(page.getByText("Your understood clothing requirements have been kept.")).toBeVisible();
});
test.afterAll(async () => { if (server) await new Promise<void>(resolve => server.close(() => resolve())); });
test("known occasion survives clarification and a readable answer reaches ready presentation", async ({ page }) => {
  const errors: string[] = []; page.on("pageerror", e => errors.push(e.message));
  await page.goto(origin);
  await expect(page.getByRole("heading", { name: "One detail to confirm" })).toBeVisible();
  await expect(page.getByText("I understood your occasion as a university presentation.")).toBeVisible();
  await expect(page.getByText(/does not mean your wording was unclear/)).toBeVisible();
  await expect(page.getByText(/No outfit will be selected/)).toBeVisible();
  await page.getByRole("button", { name: "I’m giving the presentation" }).click();
  await expect(page.getByRole("heading", { name: "Your request is ready" })).toBeVisible();
  await expect(page.getByText("I understood your occasion as a university presentation.")).toBeVisible();
  await expect(page.getByText(/No outfit will be selected/)).toHaveCount(0);
  expect(errors).toEqual([]);
  await expect(page.locator("body")).not.toContainText("plan_sha256");
  await expect(page.locator("body")).not.toContainText("academic.presentation");
});

test("corrected retained interview reply preserves clothing and optional facts", async ({ page }) => {
  const errors:string[]=[];page.on("pageerror",error=>errors.push(error.message));
  await page.goto(origin+"?case=corrected_interview");
  await expect(page.getByText("I understood your occasion as a job interview.")).toBeVisible();
  await expect(page.getByText("Your understood clothing requirements have been kept.")).toBeVisible();
  await page.getByRole("button",{name:/the applicant$/}).click();
  await expect(page.getByRole("heading",{name:"Your request is ready"})).toBeVisible();
  await expect(page.getByText("Your understood clothing requirements have been kept.")).toBeVisible();
  expect(errors).toEqual([]);
});

test("unsupported condition without choice metadata remains visible without a crash",async({page})=>{
  const errors:string[]=[];page.on("pageerror",error=>errors.push(error.message));
  await page.goto(origin+"?case=unsupported_without_choices");
  await expect(page.getByText(/This is a limitation in how I interpreted/)).toBeVisible();
  await expect(page.getByText("No outfit will be selected until this is resolved.")).toBeVisible();
  await expect(page.getByRole("button")).toHaveCount(0);
  await expect(page.locator("body")).not.toContainText("plan_sha256");
  expect(errors).toEqual([]);
});

test("corrected retained combined refinement is ready and does not expose internal evidence",async({page})=>{
  await page.goto(origin+"?case=corrected_refinement");
  await expect(page.getByRole("heading",{name:"Your request is ready"})).toBeVisible();
  await expect(page.getByText("Your understood clothing requirements have been kept.")).toBeVisible();
  await expect(page.locator("body")).not.toContainText("condition_id");
  await expect(page.getByText("No outfit will be selected until this is resolved.")).toHaveCount(0);
});

test("tentative context is explicitly confirmed and retains clothing edits",async({page})=>{
  const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(origin+'?case=semantic_office');
  await expect(page.getByText(/suggestions, not confirmed interpretations/)).toBeVisible();
  await expect(page.getByText('Your optional preferences remain optional.')).toBeVisible();
  await expect(page.getByRole('heading',{name:'Your request is ready'})).toHaveCount(0);
  await page.getByRole('button',{name:'Office day',exact:true}).click();
  await expect(page.getByText('Confirmed occasion: Office day.')).toBeVisible();
  await expect(page.getByRole('heading',{name:'Your request is ready'})).toBeVisible();
  await expect(page.getByText('Your understood clothing requirements have been kept.')).toBeVisible();
  await expect(page.getByText('Your optional preferences remain optional.')).toBeVisible();
  await expect(page.locator('body')).not.toContainText('professional.office_day');
  expect(errors).toEqual([]);
});

test("city paraphrase remains pending until a dedicated context selection",async({page})=>{
  await page.goto(origin+'?case=semantic_city');
  await expect(page.getByText('No outfit will be selected until this is resolved.')).toBeVisible();
  await page.getByRole('button',{name:'City sightseeing',exact:true}).click();
  await expect(page.getByText('Confirmed occasion: City sightseeing.')).toBeVisible();
  await expect(page.getByRole('heading',{name:'Your request is ready'})).toBeVisible();
  await expect(page.locator('body')).not.toContainText('leisure.city_sightseeing');
});

test("context selection stays disabled when its dedicated handler is unavailable",async({page})=>{
  await page.goto(origin+'?case=semantic_office&unwired=1');
  await expect(page.getByRole('button',{name:'Office day',exact:true})).toBeDisabled();
  await expect(page.getByRole('heading',{name:'Your request is ready'})).toHaveCount(0);
});

test("choosing an interview context preserves the separate role blocker",async({page})=>{
  await page.goto(origin+'?case=semantic_office');
  await page.getByRole('button',{name:'Job interview',exact:true}).click();
  await expect(page.getByText('Confirmed occasion: Job interview.')).toBeVisible();
  await expect(page.getByText('Which role will you have at this occasion?')).toBeVisible();
  await expect(page.getByRole('heading',{name:'Your request is ready'})).toHaveCount(0);
});

test("retained activity-purpose correction is ready without a forced clarification",async({page})=>{
  await page.goto(origin+'?case=activity_purpose');
  await expect(page.getByRole('heading',{name:'Your request is ready'})).toBeVisible();
  await expect(page.getByText(/Please confirm the intended occasion/)).toHaveCount(0);
  await expect(page.getByRole('button')).toHaveCount(0);
});

test("foreign-source request remains visibly blocked without an execution control",async({page})=>{
  await page.goto(origin+'?case=foreign_source');
  await expect(page.getByRole('heading',{name:'This request needs a change'})).toBeVisible();
  await expect(page.getByText('I can only use the authorized wardrobe.')).toBeVisible();
  await expect(page.getByText('No outfit will be selected until this is resolved.')).toBeVisible();
  await expect(page.getByRole('button')).toHaveCount(0);
});

test("unsupported purchase is a scope refusal rather than an occasion question",async({page})=>{
  await page.goto(origin+'?case=unsupported_purchase');
  await expect(page.getByRole('heading',{name:'This request needs a change'})).toBeVisible();
  await expect(page.getByText("This action is outside the recommender's supported scope.").first()).toBeVisible();
  await expect(page.getByText(/Please confirm the intended occasion/)).toHaveCount(0);
  await expect(page.getByRole('button')).toHaveCount(0);
});

test("corrected multiple-preference state keeps preferences visibly optional",async({page})=>{
  await page.goto(origin+'?case=multiple_preferences');
  await expect(page.getByRole('heading',{name:'Your request is ready'})).toBeVisible();
  await expect(page.getByText('Your understood clothing requirements have been kept.')).toBeVisible();
  await expect(page.getByText('Your optional preferences remain optional.')).toBeVisible();
  await expect(page.locator('body')).not.toContainText('condition_id');
});

test("unknown named attribute remains blocked and keeps understood conditions",async({page})=>{
  await page.goto(origin+'?case=named_unknown');
  await expect(page.getByRole('heading',{name:'This request needs a change'})).toBeVisible();
  await expect(page.getByText('Your understood clothing requirements have been kept.')).toBeVisible();
  await expect(page.getByText('No outfit will be selected until this is resolved.')).toBeVisible();
  await expect(page.getByRole('button')).toHaveCount(0);
  await expect(page.locator('body')).not.toContainText('unrepresented_named_');
});

test("retained neckline request reaches ready state through the aligned contract",async({page})=>{
  await page.goto(origin+'?case=named_neckline_ready');
  await expect(page.getByRole('heading',{name:'Your request is ready'})).toBeVisible();
  await expect(page.getByText('Your understood clothing requirements have been kept.')).toBeVisible();
  await expect(page.getByText(/limitation in how I interpreted/)).toHaveCount(0);
  await expect(page.getByText('No outfit will be selected until this is resolved.')).toHaveCount(0);
  await expect(page.getByRole('button')).toHaveCount(0);
});
