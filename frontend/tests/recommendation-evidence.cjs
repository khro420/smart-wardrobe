const fs=require('node:fs'),ts=require('typescript'),assert=require('node:assert/strict');
const React=require('react'),{renderToStaticMarkup}=require('react-dom/server');
require.extensions['.tsx']=(mod,file)=>mod._compile(ts.transpileModule(fs.readFileSync(file,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX,target:ts.ScriptTarget.ES2020}}).outputText,file);
const Evidence=require('../components/RecommendationEvidence.tsx').default;
const render=value=>renderToStaticMarkup(React.createElement(Evidence,{value}));
assert.equal(render(undefined),'');assert.equal(render({version:'future'}),'');
for(const [kind,title] of [['available_style_compromise','Best available compromise for the recorded target'],['ranking_tradeoff','A ranking trade-off, not the closest style match'],['recorded_target_match','Matches the recorded appearance target'],['required_evidence_missing','Required clothing information is missing']]){
 const html=render({version:'recommendation-evidence-assessment-1.0.0',kind,title,explanation:'Evidence-bound explanation.',limits:['No verified occasion suitability.'],next_step:'Check the saved facts.',target_authority:'prototype_convention',pool:{exact_target_outfits:0,eligible_computable:2,selected_alignment:'0',maximum_alignment:'1'}});
 assert.ok(html.includes(title));assert.ok(html.includes('not a fashion-accuracy percentage'));assert.ok(html.includes('external dress code has not been verified'));assert.ok(html.includes('Check the saved facts.'));
}
console.log('PASS: compromise, trade-off, match, unknown, convention caveat and legacy presentation.');
