"use client";
import {useEffect,useState} from "react";
import {ApiError} from "@/lib/api";
import OutfitInventoryEditor from "./OutfitInventoryEditor";
import OutfitReviewResult from "./OutfitReviewResult";
import {reviewControls} from "@/lib/outfit-review-state";
import {feedbackSubmissionFor,feedbackErrorGuidance} from "@/lib/outfit-review-submission";
import {correctionChanges,jsonAction,reviewPhoto,reviewRequest,type Prediction,type ReviewView} from "@/lib/outfit-review";
const button="min-h-11 rounded-xl bg-[#6d335b] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#552646] disabled:opacity-40";
const secondary="min-h-11 rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-medium disabled:opacity-40";
const clone=<T,>(v:T):T=>JSON.parse(JSON.stringify(v));

export default function OutfitReviewExperience({recognitionEnabled=true,initialReviewId}:{recognitionEnabled?:boolean;initialReviewId?:string}={}){
  const [cap,setCap]=useState<{enabled:boolean;assets_present:boolean;ai_feedback?:boolean}|null>(null);
  const [view,setView]=useState<ReviewView|null>(null),[draft,setDraft]=useState<Prediction|null>(null),[target,setTarget]=useState<string|null>(null);
  const [photo,setPhoto]=useState<string|null>(null),[file,setFile]=useState<File|null>(null),[occasion,setOccasion]=useState("");
  const [error,setError]=useState(""),[busy,setBusy]=useState(false),[gpu,setGpu]=useState(false),[feedbackGpu,setFeedbackGpu]=useState(false),[reviewed,setReviewed]=useState(false);
  const [expiresAt,setExpiresAt]=useState(0),[now,setNow]=useState(0),[unavailable,setUnavailable]=useState(false),[pollVersion,setPollVersion]=useState(0),[pollPaused,setPollPaused]=useState(false);
  const remaining=Math.max(0,Math.ceil((expiresAt-now)/1000));
  const submission=feedbackSubmissionFor(setBusy),submissionPhase=submission.phase;
  const feedbackPending=submission.pending(view?.id);
  const active=view?.state==="analyzing"||view?.state==="reviewing"||feedbackPending;
  const dirty=!!draft&&!!view?.prediction&&(JSON.stringify(draft)!==JSON.stringify(view.prediction)||target!==null);
  const controls=view?reviewControls(view,dirty,reviewed,busy,!!active,unavailable,remaining):null;
  const update=(next:ReviewView)=>{submission.observe(next);if(next.confirmed&&["failed","completed"].includes(next.state)&&submission.phase==="idle")setFeedbackGpu(false);const stamp=Date.now();setExpiresAt(stamp+next.expires_in_seconds*1000);setNow(stamp);setUnavailable(false);setPollPaused(false);setView(next);setDraft(next.prediction?clone(next.prediction):null);setTarget(null);setReviewed(false);};
  const failure=(e:unknown)=>{if(e instanceof ApiError&&e.status===404){submission.finish();setUnavailable(true);setError("This temporary review is no longer available: it expired or the backend restarted. Upload the photo again. Your wardrobe is unchanged.");}else setError(e instanceof Error?e.message:"Please try again.");};
  const act=async(fn:()=>Promise<void>)=>{setError("");setBusy(true);try{await fn();}catch(e){failure(e);}finally{setBusy(false);}};
  useEffect(()=>{if(initialReviewId)reviewRequest<ReviewView>(`/${initialReviewId}`).then(update).catch(failure);},[initialReviewId]);
  useEffect(()=>{if(!view?.id)return;const timer=setInterval(()=>setNow(Date.now()),1000);return()=>clearInterval(timer);},[view?.id]);
  useEffect(()=>{let cancelled=false;reviewRequest<{enabled:boolean;assets_present:boolean;ai_feedback?:boolean}>("/capabilities").then(v=>{if(!cancelled)setCap(v);}).catch(e=>{if(!cancelled)setError(e.message);});return()=>{cancelled=true;};},[]);
  useEffect(()=>{
    if(!view?.id)return;const controller=new AbortController();let url:string|undefined;
    reviewPhoto(view.id,controller.signal).then(blob=>{url=URL.createObjectURL(blob);if(!controller.signal.aborted)setPhoto(url);}).catch(()=>{if(!controller.signal.aborted)setError("The temporary photo could not be loaded. It may have expired.");});
    return()=>{controller.abort();if(url)URL.revokeObjectURL(url);setPhoto(null);};
  },[view?.id]);
  useEffect(()=>{
    if(!view?.id||!active||unavailable||submissionPhase==="submitting")return;let cancelled=false,timer:ReturnType<typeof setTimeout>,failures=0,uncertain=0;
    const poll=async()=>{try{const next=await reviewRequest<ReviewView>(`/${view.id}`);if(!cancelled){failures=0;setError("");update(next);if(submission.phase==="checking"&&++uncertain>=3){setError("The submission outcome is still uncertain. Check review status; do not send another review request.");setPollPaused(true);}else if(["analyzing","reviewing"].includes(next.state)||submission.pending(next.id))timer=setTimeout(poll,1200);}}catch(e){if(!cancelled){failure(e);if(!(e instanceof ApiError&&[401,403,404].includes(e.status))&&++failures<3)timer=setTimeout(poll,2000);else setPollPaused(true);}}};
    timer=setTimeout(poll,1200);return()=>{cancelled=true;clearTimeout(timer);};
    // update/failure capture only stable setters and this stable submission.
    // Their render-time identities must not restart polling on countdown ticks.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  },[view?.id,active,unavailable,pollVersion,submissionPhase,submission]);
  const edit=(next:Prediction)=>{setDraft(next);setReviewed(false);};
  const upload=()=>act(async()=>{
    if(!file)throw new Error("Choose an outfit photograph first.");
    if(!["image/jpeg","image/png"].includes(file.type)||file.size>10*1024*1024)throw new Error("Use a JPEG or PNG no larger than 10 MiB.");
    const form=new FormData();form.append("file",file);update(await reviewRequest<ReviewView>("",{method:"POST",body:form}));setGpu(false);
  });
  const save=()=>act(async()=>{
    if(!view?.prediction||!draft||!view.revision)return;
    const reason="User explicitly reviewed and corrected the visible outfit inventory.";
    const changes=correctionChanges(view.prediction,draft,reason,target);
    if(!changes.length)return;
    update(await reviewRequest<ReviewView>(`/${view.id}/inventory`,jsonAction("PATCH",{revision:view.revision,prediction:draft,changes,...(target?{selected_target:target}:{})})));
  });
  const generate=(ai:boolean)=>{
    if(!view||busy||active||!submission.begin(view.id))return;
    return act(async()=>{
      try{
        const next=await reviewRequest<ReviewView>(`/${view.id}/review`,jsonAction("POST",{revision:view.revision,occasion,...(ai?{use_ai:true,gpu_available:feedbackGpu}:{})}));
        submission.acknowledge(next);update(next);
      }catch(e){submission.rejected(e instanceof ApiError?e.status:undefined);if(submission.phase==="idle")setFeedbackGpu(false);throw e;}
    });
  };
  if(!recognitionEnabled&&!view)return <p>Earlier review sessions remain available while valid. New garment extraction uses Student 1 above.</p>;
  const steps=["Photo","Analyze","Confirm clothing","Occasion","Review"];
  const step=!view?0:!view.prediction?1:!view.confirmed?2:view.state==="completed"?4:3;
  return <div className="mx-auto max-w-6xl space-y-6 pb-10">
    <header><p className="text-sm font-medium uppercase tracking-widest text-[#6d335b]">AURA · Outfit insights</p><h1 className="mt-2 text-3xl font-semibold">AI Outfit Review</h1><p className="mt-2 max-w-2xl text-slate-600">Review the clothing in your photo, confirm the details, then explore occasion-aware feedback.</p></header>
    <ol aria-label="Review steps" className="flex flex-wrap gap-2">{steps.map((label,n)=><li key={label} aria-current={n===step?"step":undefined} className={`rounded-full px-3 py-2 text-sm ${n===step?"bg-[#6d335b] text-white":"bg-white text-slate-500"}`}>{n+1}. {label}</li>)}</ol>
    {error&&!view?.confirmed&&<p role="alert" className="rounded-2xl bg-red-50 p-4 text-red-800">{error}</p>}
    {cap&&!cap.enabled&&<p role="status" className="rounded-2xl bg-amber-50 p-4">AI Outfit Review is disabled on this backend. Follow the local setup guide to enable it.</p>}
    {cap?.enabled&&!cap.assets_present&&<p role="status" className="rounded-2xl bg-amber-50 p-4">The approved local vision model is unavailable. Nothing will be downloaded automatically.</p>}
    <section className="space-y-4 rounded-3xl border border-slate-200 bg-white p-5 sm:p-7"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl font-semibold">Your photograph</h2>{view&&<button className={secondary} disabled={busy||(active&&!unavailable)} onClick={()=>act(async()=>{if(!unavailable&&remaining>0)await reviewRequest(`/${view.id}`,{method:"DELETE"});setView(null);setDraft(null);setPhoto(null);setFile(null);setOccasion("");setUnavailable(false);})}>Delete photo / start again</button>}</div>
      {!view?<><label className="block rounded-2xl border-2 border-dashed border-slate-200 p-6"><span className="block font-medium">Choose an outfit photo</span><span className="mt-1 block text-sm text-slate-500">JPEG or PNG · up to 10 MiB · use a clear photo you have permission to upload</span><input aria-label="Outfit photograph" className="mt-4 max-w-full text-sm" type="file" accept="image/jpeg,image/png" onChange={e=>setFile(e.target.files?.[0]??null)}/></label><button className={button} disabled={!file||busy||!cap?.enabled} onClick={upload}>{busy?"Uploading…":"Upload photo"}</button></>:<p className="text-sm text-slate-500">{unavailable?"Temporary review unavailable":remaining===0?"Temporary review time elapsed. Upload again if it has expired.":`Private temporary photo · approximately ${Math.ceil(remaining/60)} minutes remaining`} · not added to your wardrobe</p>}
      {view&&!draft&&photo&&<svg role="img" aria-label="Private outfit photograph" viewBox="0 0 1000 1000" preserveAspectRatio="none" className="max-w-lg rounded-2xl" style={{width:"100%",aspectRatio:`${view.image.width}/${view.image.height}`}}><image href={photo} width="1000" height="1000" preserveAspectRatio="none"/></svg>}
      {recognitionEnabled&&view&&(view.state==="uploaded"||view.state==="failed"&&!view.prediction)&&<div className="space-y-3"><label className="flex gap-2 text-sm"><input type="checkbox" checked={gpu} onChange={e=>setGpu(e.target.checked)}/>GPU-intensive games/work are idle and I am ready for local AI analysis.</label><button className={button} disabled={!gpu||busy||active||!cap?.assets_present} onClick={()=>act(async()=>{update(await reviewRequest<ReviewView>(`/${view.id}/analyze`,jsonAction("POST",{gpu_available:gpu})));setGpu(false);})}>Analyze Outfit</button><p className="text-xs text-slate-500">Resource checks run before the model starts. Analysis may take a few minutes.</p></div>}
      {busy&&!view?.confirmed&&<p role="status">Sending your request… Your confirmed details stay available if it cannot start.</p>}
      {active&&!unavailable&&!view?.confirmed&&<div role="status" className="rounded-2xl bg-purple-50 p-4"><p className="font-medium">{view?.state==="analyzing"?"Looking at the visible clothing…":"Checking the occasion and resources, then preparing your grounded outfit assessment…"}</p><p className="mt-1 text-sm text-slate-600">Keep this page open. Model loading and inference can take several minutes.</p></div>}
      {pollPaused&&!unavailable&&!view?.confirmed&&<button className={secondary} onClick={()=>{setError("");setPollPaused(false);setPollVersion(v=>v+1);}}>Check review status</button>}
      {view?.error&&!view.confirmed&&<p role="alert" className="rounded-2xl bg-amber-50 p-4">{view.error.message}</p>}
    </section>
    {view&&draft&&view.original_prediction&&<section className="space-y-5 rounded-3xl border border-slate-200 bg-white p-5 sm:p-7"><h2 className="text-xl font-semibold">Review detected clothing</h2><p className="text-sm text-slate-600">AI proposals can be wrong. Correct what is visible, remove false items, and leave uncertain details Unknown.</p><fieldset disabled={busy||active||unavailable||remaining===0} className="min-w-0 space-y-5 disabled:opacity-60">
      {!!view.normalization?.changes.length&&<p className="rounded-xl bg-slate-50 p-3 text-sm">Repeated identical attribute labels were recorded once. The original AI output is preserved; this does not verify its visual accuracy.</p>}<OutfitInventoryEditor prediction={draft} original={view.original_prediction} photo={photo} width={view.image.width} height={view.image.height} issues={view.issues} onChange={edit} onTarget={setTarget}/>
      <div className="flex flex-wrap items-center gap-3"><button className={secondary} disabled={controls?.saveDisabled} aria-describedby="review-save-reason" onClick={save}>Save my corrections</button><p id="review-save-reason" role="status" className="text-sm text-slate-600">{controls?.saveReason??"Save these corrections before confirming or reviewing."}</p></div>
      <label className="flex items-start gap-3 rounded-2xl bg-slate-50 p-4 text-sm"><input type="checkbox" className="mt-1" checked={reviewed} onChange={e=>setReviewed(e.target.checked)}/>I reviewed the person, visible garments, duplicates and layers. Uncertain details stay Unknown.</label>
      <button className={button} disabled={controls?.confirmDisabled} aria-describedby="review-confirm-reasons" onClick={()=>act(async()=>update(await reviewRequest<ReviewView>(`/${view.id}/confirm`,jsonAction("POST",{revision:view.revision,inventory_reviewed:reviewed}))))}>Confirm Outfit Details</button>
      {view.confirmed&&<p role="status" className="text-sm font-medium text-emerald-800">Outfit details confirmed. You can now describe the occasion.</p>}
    </fieldset>{!!controls?.confirmReasons.length&&<div id="review-confirm-reasons" role="status" className="rounded-xl bg-amber-50 p-4 text-sm"><p className="font-medium">Confirmation unavailable</p>{dirty&&!!view.issues.length&&<p>These checks refer to the last saved inventory. Save to check your latest corrections.</p>}<ul className="mt-2 list-disc space-y-1 pl-5">{controls.confirmReasons.map(reason=><li key={reason}>{reason}</li>)}</ul></div>}<details><summary className="cursor-pointer text-xs text-slate-500">Developer details and original AI record</summary><p className="mt-2 text-xs">User corrections are not model-verified accuracy. The original record remains unchanged.</p><pre className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap text-xs">{JSON.stringify({original:view.original_prediction,original_model_response:view.original_model_response,normalization:view.normalization,current:draft,issues:view.issues,raw_failed_proposal:view.raw_failed_proposal},null,2)}</pre></details></section>}
    {view?.raw_failed_proposal&&!draft&&<details><summary className="text-sm">Developer details: unvalidated model proposal</summary><pre className="max-h-80 overflow-auto whitespace-pre-wrap text-xs">{view.raw_failed_proposal}</pre></details>}
    {view?.confirmed&&<section aria-label="Occasion and feedback" aria-busy={busy||active} className="space-y-4 rounded-3xl border border-slate-200 bg-white p-5 sm:p-7"><h2 className="text-xl font-semibold">What is the occasion?</h2><label className="block text-sm font-medium">Occasion or purpose<textarea disabled={busy||active} className="mt-2 block min-h-28 w-full rounded-2xl border border-slate-300 bg-white p-3 font-normal" value={occasion} maxLength={1600} placeholder="I'm going to the library to study." onChange={e=>setOccasion(e.target.value)}/></label><p className="text-sm text-slate-500">Include your participant role for interviews and any actual dress code. Unstated rules are not assumed.</p>
      <div id="feedback-progress" aria-live="polite" aria-atomic="true">
        {busy&&<p role="status" className="rounded-xl bg-purple-50 p-3">Sending your request. Please wait; do not submit another review.</p>}
        {!busy&&active&&!unavailable&&<p role="status" className="rounded-xl bg-purple-50 p-3">{submissionPhase==="checking"?"Checking whether your request was accepted. Do not resubmit until its outcome is known.":"Checking the occasion and resources, then preparing your grounded outfit assessment. This can take several minutes."}</p>}
      </div>
      <label className="flex gap-2 text-sm"><input type="checkbox" disabled={busy||active} checked={feedbackGpu} onChange={e=>setFeedbackGpu(e.target.checked)}/>GPU availability is confirmed for the AI feedback step.</label>
      <p className="text-xs text-slate-500">This checkbox acknowledges GPU availability; it is not a success indicator. It resets when an attempt finishes or is explicitly rejected.</p>
      <div className="flex flex-wrap gap-3"><button className={button} aria-describedby="feedback-progress" disabled={!occasion.trim()||!feedbackGpu||busy||active||dirty||unavailable||remaining===0||!cap?.ai_feedback} onClick={()=>generate(true)}>Review My Outfit</button><button className={secondary} disabled={!occasion.trim()||busy||active||dirty||unavailable||remaining===0} onClick={()=>generate(false)}>Basic summary (CPU only)</button></div>
      {error&&<p role="alert" className="rounded-xl bg-red-50 p-4 text-red-800">{error}</p>}
      {view.error&&!feedbackPending&&!error&&<div role="alert" className="rounded-xl bg-amber-50 p-4"><p className="font-medium">The previous attempt did not produce an accepted review.</p><p>{view.error.message}</p><p className="mt-2">{feedbackErrorGuidance(view.error)}</p></div>}
      {pollPaused&&!unavailable&&<button className={secondary} onClick={()=>{setError("");setPollPaused(false);setPollVersion(v=>v+1);}}>Check review status</button>}
      <p className="text-xs text-slate-500">AI judgments use confirmed facts. Scores are experimental and withheld where evidence is insufficient.</p>
    </section>}
    {view?.state==="completed"&&view.result&&!dirty&&occasion===view.result.occasion.original_text&&<OutfitReviewResult value={view.result}/>}
    <details className="text-sm text-slate-500"><summary className="cursor-pointer">Privacy and limitations</summary><p className="mt-2">Photos and review data expire after 15 minutes without an accepted action, or backend restart. Accepted analysis, corrections, confirmation and feedback renew the same temporary session; status checks do not. No permanent review history is stored. The model may miss or misidentify clothing. Confirmation records your review, not verified AI accuracy. Fabric composition, hidden clothing and body attractiveness are not assessed.</p></details>
  </div>;
}
