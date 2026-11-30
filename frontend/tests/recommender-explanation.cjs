const fs=require('node:fs'),path=require('node:path'),ts=require('typescript'),assert=require('node:assert/strict');
require.extensions['.ts']=(mod,file)=>mod._compile(ts.transpileModule(fs.readFileSync(file,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020}}).outputText,file);
const {recommendationFacts,optionalSelectionExplanation}=require('../lib/recommendation-explanation.ts');
const fact=values=>({state:'Known',complete:true,applicability:'applicable',values});
const items=[{garment_id:'upper',name:'White shirt'},{garment_id:'lower',name:'Black trousers'}];
const value={sources:[{garment_id:'upper',facts:{colour:fact(['white']),style:fact(['classic'])}},{garment_id:'lower',facts:{colour:fact(['black']),style:fact(['classic'])}}]};
assert.deepEqual(recommendationFacts(value,items),['Recorded colours: White shirt: white; Black trousers: black.','White shirt and Black trousers share the saved classic style label.']);
assert.deepEqual(recommendationFacts({},items),[]); // historical payload without sources
let uncertain=structuredClone(value);uncertain.sources[1].facts.colour=fact(['blue','grey']);
assert.ok(!recommendationFacts(uncertain,items).join(' ').includes('blue'));
assert.ok(recommendationFacts(uncertain,items).join(' ').includes('no usable colour evidence'));
for(const patch of [{state:'Unknown'},{complete:false},{applicability:'not_applicable'}]){
 const v=structuredClone(value);Object.assign(v.sources[0].facts.style,patch);
 assert.ok(!recommendationFacts(v,items).join(' ').includes('share the saved'));
}
assert.deepEqual(recommendationFacts({sources:[...value.sources,value.sources[0]]},items),[]);
assert.ok(!recommendationFacts({sources:[{garment_id:'foreign',facts:{colour:fact(['purple'])}}]},items).join(' ').includes('purple'));
assert.match(optionalSelectionExplanation('qualified_bounded_promotion'),/All required conditions were kept/);
assert.match(optionalSelectionExplanation('exact_score_tie_diversity'),/unchanged/);
assert.match(optionalSelectionExplanation('optional_equivalent_tie_diversity'),/optional wish were unchanged/);
assert.match(optionalSelectionExplanation('original_baseline_retained'),/did not justify/);
assert.match(optionalSelectionExplanation('unrecognized_future_reason'),/unavailable/);
const mixed=structuredClone(value);mixed.sources[1].facts.style=fact(['sporty']);
assert.match(recommendationFacts(mixed,items).join(' '),/White shirt: classic; Black trousers: sporty/);
assert.match(recommendationFacts(mixed,items).join(' '),/do not establish a conflict/);
console.log('PASS: source-bound readable facts, uncertain alternatives, missing evidence, historical payloads and optional explanations.');
