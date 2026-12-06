"use client";

import { useEffect, useRef, useState } from "react";
import { pilotJSON, pilotMedia, pilotRequest } from "@/lib/outfit-review-pilot";
import type { OccasionChoice, OccasionDemo, OccasionFeedback } from "@/lib/outfit-review-pilot";
import { friendlyOccasionCopy,structuredAppearance,naturalOccasionWording } from "@/lib/occasion-feedback-copy";

const field="block w-full rounded border border-slate-300 p-2";
const button="rounded bg-slate-900 px-4 py-2 text-white disabled:opacity-40";
const pretty=(v:string)=>v.replaceAll("_"," ");
export const emptyOccasionChoice:OccasionChoice={intended_style:null,requirements_state:"none_known",dress_code:null,confirmed:false};

export function OccasionControls({value,onChange,active=false,languageAppearance=false}:{value:OccasionChoice;onChange:(v:OccasionChoice)=>void;active?:boolean;languageAppearance?:boolean}) {
  function change(changes:Partial<OccasionChoice>){onChange({...value,...changes,confirmed:false});}
  return <div className="space-y-3 rounded border border-slate-200 p-4">
    <h3 className="font-semibold">{active?"Appearance and requirements (optional)":"Confirm the occasion meaning"}</h3>
    <p>{active?"Leave appearance Unknown if you have no particular look in mind. The occasion is interpreted separately; an event name never establishes a dress code.":"Your event name does not establish a dress code. These choices record your meaning; no automatic interpretation is claimed."}</p>
    {!languageAppearance&&<label className="block">Appearance I want for this occasion<select aria-label="Appearance I want for this occasion" className={field} value={value.intended_style??""} onChange={e=>change({intended_style:e.target.value||null})}><option value="">Unknown / not specified</option>{["casual","sporty","smart_casual","formal","classic","minimal","streetwear","vintage"].map(s=><option key={s} value={s}>{pretty(s)}</option>)}</select></label>}
    <label className="block">What do I know about the requirements?<select aria-label="What do I know about the requirements?" className={field} value={value.requirements_state} onChange={e=>change({requirements_state:e.target.value as OccasionChoice["requirements_state"],dress_code:null})}><option value="none_known">No known requirements</option><option value="code_only">Only an explicit dress code</option><option value="unresolved">Additional, unclear or conflicting requirements</option></select></label>
    {value.requirements_state==="code_only"&&<><label className="block">Explicit dress code<select aria-label="Explicit dress code" className={field} value={value.dress_code??""} onChange={e=>change({dress_code:e.target.value as OccasionChoice["dress_code"]||null})}><option value="">Choose the stated code</option><option value="casual">Casual</option><option value="smart_casual">Smart casual</option><option value="formal">Formal</option></select></label><p>Enter only that exact code, such as “Smart casual”, in Known requirements above. Keep any additional or conflicting requirements unresolved.</p></>}
    {!active&&<label className="flex gap-2"><input type="checkbox" checked={value.confirmed} onChange={e=>onChange({...value,confirmed:e.target.checked})}/><span>I checked these choices against my current goal, occasion and all stated requirements.</span></label>}
  </div>;
}

export function OccasionAssessment({result}:{result:OccasionFeedback}) {
  const p=friendlyOccasionCopy(result);
  const evaluation=structuredAppearance(result);
  if(evaluation){
    const natural=['active-review-request-feedback-1.4.1','active-review-request-feedback-1.4.2','active-review-request-feedback-1.4.3','active-review-request-feedback-1.4.4','active-review-request-feedback-1.4.5','active-review-request-feedback-1.4.6','active-review-request-feedback-1.4.7','active-review-request-feedback-1.4.8','active-review-request-feedback-1.4.9','active-review-request-feedback-1.4.10','active-review-request-feedback-1.5.0','active-review-request-feedback-1.5.1','active-review-request-feedback-1.5.2','active-review-request-feedback-1.6.0','active-review-request-feedback-1.6.1','active-review-request-feedback-1.6.2','active-review-request-feedback-1.7.0','active-review-request-feedback-1.7.1'].includes(result.version);
    const titles:Record<string,string>=natural?{inventory:'Items you asked about',occasion:'For your occasion',category_preference:'Optional activity preference',colour:'Colours',colour_preference:'Your colour preference',pattern:'Patterns',style:'Style',requirements:'Your requirements',layering:'Layers'}:{occasion:'Occasion compatibility',colour:'Colour coordination',pattern:'Pattern compatibility',style:'Style compatibility',appearance_target:'The appearance you want',requirements:'Your clothing requirements'};
    return <section aria-label="Occasion suitability" className="space-y-5 rounded-2xl border border-[#ead7e2] bg-[#fdf9fb] p-5 sm:p-6">
      <div className="border-b border-[#ead7e2] pb-4"><p className="mb-2 text-xs font-semibold text-[#6d335b]">Outfit assessment</p><h3 className="text-xl font-semibold tracking-tight text-slate-900">{natural?p.verdict:'Overall appearance assessment'}</h3>{!natural&&<p className="mt-1 font-medium">{p.verdict}</p>}</div>
      {evaluation.dimensions.filter(d=>!natural||d.display!==false).map((d,n)=><div key={`${d.dimension}-${n}`} className="space-y-1.5"><h4 className="text-sm font-semibold text-slate-900">{d.optional?(natural?'Your preference':'Optional preference'):titles[d.dimension]??'About your outfit'}</h4><p className="text-sm leading-relaxed text-slate-600">{natural?naturalOccasionWording(d.text):d.text}</p></div>)}
      {!!evaluation.clarifications?.length&&evaluation.clarifications.some(c=>!natural||!evaluation.dimensions.some(d=>d.display!==false&&d.text===c.text))&&<div role="status" className="space-y-1 rounded border border-amber-300 bg-amber-50 p-3"><h4 className="font-semibold">Please clarify</h4>{evaluation.clarifications.filter(c=>!natural||!evaluation.dimensions.some(d=>d.display!==false&&d.text===c.text)).map((c,n)=><p key={n}>{c.text}</p>)}</div>}
      <div className="rounded-xl bg-white p-4"><h4 className="mb-1 font-semibold text-[#6d335b]">{natural?'What you could try':'What could be improved'}</h4><p className="text-sm leading-relaxed text-slate-600">{evaluation.clarifications?.some(c=>c.text===p.improvement)?'Check the clarification above before relying on this part of the review.':p.improvement}</p></div>
      <details className="aura-disclosure"><summary>{natural?'Things to keep in mind':'Important limitations'}</summary><ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-500">{p.thingsToKnow.map(t=><li key={t}>{t}</li>)}</ul></details>
    </section>;
  }
  const modern=result.version==='active-review-request-feedback-1.1.0';
  return <section aria-label="Occasion suitability" className="space-y-3 rounded border border-teal-200 bg-teal-50 p-4">
    <h3 className="text-lg font-semibold">{modern?'Outfit assessment':'Verdict'}</h3><p className="font-medium">{p.verdict}</p>
    {p.importantUncertainty&&<p role="status">{p.importantUncertainty}</p>}
    <h3 className="font-semibold">{modern?'What works well / what is recorded':'Why?'}</h3><p>{p.why}</p>
    {result.version==="active-review-partial-appearance-1.0.0"&&result.presentation.colour_note&&<p>{result.presentation.colour_note}</p>}
    <h3 className="font-semibold">What could be better?</h3><p>{p.improvement}</p>
    <details open={modern}><summary>{modern?'Important limits and missing details':'Things to know'}</summary><ul className="list-disc space-y-2 pl-5">{p.thingsToKnow.map(t=><li key={t}>{t}</li>)}</ul></details>
  </section>;
}

export function SyntheticOccasionDemo() {
  const [demo,setDemo]=useState<OccasionDemo|null>(null),[photo,setPhoto]=useState(""),[selected,setSelected]=useState("A"),[result,setResult]=useState<OccasionFeedback|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState("");
  const pending=useRef(false),controller=useRef<AbortController|null>(null);
  useEffect(()=>{const abort=new AbortController();let object="";
    Promise.all([pilotRequest<OccasionDemo>("/occasion-demo",{signal:abort.signal}),pilotMedia("/occasion-demo/image",abort.signal)]).then(([catalog,blob])=>{if(!abort.signal.aborted){object=URL.createObjectURL(blob);setPhoto(object);setDemo(catalog);}}).catch(e=>{if(!abort.signal.aborted)setError(e.message);});
    return()=>{abort.abort();controller.current?.abort();if(object)URL.revokeObjectURL(object);};},[]);
  async function assess(){if(pending.current)return;pending.current=true;setBusy(true);setError("");setResult(null);controller.current=new AbortController();
    try{setResult(await pilotRequest<OccasionFeedback>("/occasion-demo/evaluate",{...pilotJSON({scenario_id:selected}),signal:controller.current.signal}));}catch(e){if(!controller.current.signal.aborted)setError(e instanceof Error?e.message:"Review unavailable. Your selection is preserved.");}finally{pending.current=false;setBusy(false);}}
  const scenario=demo?.scenarios.find(s=>s.id===selected);
  return <section aria-label="Synthetic occasion demonstration" className="space-y-4 rounded-xl border bg-white p-5">
    <h2 className="text-xl font-semibold">Synthetic development example — not a real wearer submission.</h2>
    <p>The same AI-generated outfit is used for both scenarios. No recognition, wardrobe upload or genuine E13 submission occurs.</p>
    {error&&<p role="alert">{error}</p>}{!demo&&!error&&<p role="status">Loading the verified demonstration…</p>}
    {demo&&<><div className="grid gap-4 md:grid-cols-2">{/* Protected bearer-fetched blob; no credential in the image URL. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      {photo&&<img src={photo} alt="AI-generated synthetic outfit demonstration" className="max-h-80 max-w-full rounded"/>}
      <div><h3 className="font-semibold">Same outfit in both scenarios</h3><ul>{demo.inventory.map(g=><li key={g.id}>{pretty(g.category)}: {g.primary_colour}; {g.style}</li>)}</ul></div></div>
      <label className="block">Demonstration scenario<select aria-label="Demonstration scenario" className={field} disabled={busy} value={selected} onChange={e=>{setSelected(e.target.value);setResult(null);setError("");}}>{demo.scenarios.map(s=><option key={s.id} value={s.id}>{s.id} — {s.occasion}</option>)}</select></label>
      <p><strong>Goal:</strong> {scenario?.goal}</p><p><strong>Requirements:</strong> {scenario?.known_requirements}</p>
      <button className={button} disabled={busy} onClick={assess}>{busy?"Reviewing occasion…":"Review this occasion"}</button>
      {busy&&<p role="status" aria-live="polite">Preparing the CPU-only review. Please wait; do not resubmit.</p>}
      {result&&<><OccasionAssessment result={result}/><details><summary>Compare existing E6 feedback</summary>{result.assessment.e6.sections.map(s=><article key={s.id}><h4 className="font-semibold">{s.title}</h4><p>{s.text}</p></article>)}</details><details><summary>Source declarations and limitations</summary><pre className="max-h-72 overflow-auto whitespace-pre-wrap text-xs">{JSON.stringify(result,null,2)}</pre></details></>}
    </>}
  </section>;
}
