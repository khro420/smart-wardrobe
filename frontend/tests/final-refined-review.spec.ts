/** Real React in Chromium; payload captured from the genuine disposable browser/API flow.
 * This render regression adds no model calls, screenshots or traces.
 */
import {test,expect} from '@playwright/test';
import {readFileSync,mkdtempSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createRequire} from 'node:module';
import {friendlyOccasionCopy,structuredAppearance,supportedReviewVersions} from '../lib/occasion-feedback-copy';

const evidence=process.env.SMART_WARDROBE_REFINED_API_EVIDENCE;
test.skip(!evidence,'Requires the explicit disposable API payload; no live account or inference');

test('refined display remains compatible with the frozen consolidated reader',()=>{
  expect(supportedReviewVersions('outfit-review-request-1.5.0','active-review-request-feedback-1.7.0')).toBe(true);
  expect(supportedReviewVersions('outfit-review-request-1.5.0','active-review-request-feedback-1.7.1')).toBe(true);
  expect(supportedReviewVersions('outfit-review-request-1.4.0','active-review-request-feedback-1.7.1')).toBe(false);
});

test('refined review renders the actual mismatch, advice and collapsed limitations',async({page})=>{
  const result=JSON.parse(readFileSync(evidence!,'utf8')).occasion_feedback;
  expect(result.version).toBe('active-review-request-feedback-1.7.1');
  expect(structuredAppearance(result)?.version).toBe('review-consolidated-appearance-1.0.1');
  expect(friendlyOccasionCopy(result).verdict).toContain('not achieved');
  const root=path.resolve(__dirname,'..'),folder=mkdtempSync(path.join(tmpdir(),'wardrobe-consolidated-render-'));
  const loader=path.join(folder,'loader.cjs'),entry=path.join(folder,'entry.tsx');
  writeFileSync(loader,`const ts=require(${JSON.stringify(require.resolve('typescript'))});module.exports=s=>ts.transpileModule(s,{compilerOptions:{jsx:ts.JsxEmit.ReactJSX,module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2020}}).outputText;`);
  writeFileSync(entry,`import React from 'react';import {createRoot} from 'react-dom/client';import {OccasionAssessment} from ${JSON.stringify(path.join(root,'components/PilotOccasionReview'))};createRoot(document.getElementById('app')!).render(<OccasionAssessment result={${JSON.stringify(result)}}/>);`);
  const webpack=createRequire(path.join(root,'package.json'))('next/dist/compiled/webpack/webpack').webpack;
  await new Promise<void>((resolve,reject)=>webpack({mode:'development',devtool:false,entry,
    output:{path:folder,filename:'render.js'},resolve:{extensions:['.ts','.tsx','.js'],alias:{'@':root},modules:[path.join(root,'node_modules'),'node_modules']},
    module:{rules:[{test:/\.tsx?$/,exclude:/node_modules/,use:loader}]},
    plugins:[new webpack.DefinePlugin({'process.env.NEXT_PUBLIC_API_URL':'undefined'})],
  },(error:Error|null,stats:{hasErrors:()=>boolean;toString:()=>string})=>error||stats.hasErrors()?reject(error??new Error(stats.toString())):resolve()));
  const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
  await page.setContent('<div id="app"></div>');await page.addScriptTag({path:path.join(folder,'render.js')});
  await expect(page.getByRole('heading',{name:/not achieved/})).toBeVisible();
  await expect(page.getByText('What you could try',{exact:true})).toBeVisible();
  await expect(page.locator('details')).not.toHaveAttribute('open','');
  expect(errors).toEqual([]);
});
