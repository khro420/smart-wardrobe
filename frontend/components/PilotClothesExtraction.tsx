"use client";

import {useEffect,useRef,useState} from "react";
import {pilotJSON,useReviewTransport} from "@/lib/outfit-review-pilot";
import {ApiError} from "@/lib/api";
import {attributeSuggestions} from "@/lib/review-attribute-applicability";
import {extractionNotice,extractionProgress,type ExtractionNotice} from "@/lib/clothes-extraction-status";
import type {ClothesExtraction,ExtractionDecision,ExtractionReference,PilotGarment,PilotLayer} from "@/lib/outfit-review-pilot";

const button="aura-button-secondary";
export function Highlight({path,label}:{path:string;label:string}){
  const {media:pilotMedia}=useReviewTransport();
  const [url,setUrl]=useState("");
  useEffect(()=>{const controller=new AbortController();let object="";
    pilotMedia(path,controller.signal).then(blob=>{if(!controller.signal.aborted){object=URL.createObjectURL(blob);setUrl(object);}}).catch(()=>{});
    return()=>{controller.abort();if(object)URL.revokeObjectURL(object);};},[path]);
  // eslint-disable-next-line @next/next/no-img-element
  return url?<img src={url} alt={label} className="max-h-72 max-w-full"/>:<p>Highlight unavailable — use the original photo and keep uncertain details Unknown.</p>;
}

export default function PilotClothesExtraction({photo,available,automaticReadiness=false,desktopAdmission=false,onCancelReady,real,draft,layers,edited,selection=null,onUse,run,unified=false,onResult}:{
  photo:string;available:boolean;real:boolean;draft:PilotGarment[];layers:PilotLayer[];edited:boolean;
  desktopAdmission?:boolean;automaticReadiness?:boolean;
  onCancelReady?:(fn:(()=>Promise<void>)|null)=>void;
  selection?:ExtractionReference|null;
  onUse:(value:ClothesExtraction,reference:ExtractionReference)=>void;
  run:(label:string,fn:()=>Promise<void>)=>Promise<void>;
  unified?:boolean;onResult?:(value:ClothesExtraction)=>void;
}){
  const {request:pilotRequest,expired}=useReviewTransport();
  const [replace,setReplace]=useState(false),[attempt,setAttempt]=useState("");
  const [result,setResult]=useState<ClothesExtraction|null>(null),[message,setMessage]=useState("Checking saved extraction status"),[notice,setNotice]=useState<ExtractionNotice|null>(null);
  const [checkedSaved,setCheckedSaved]=useState(false),[inFlight,setInFlight]=useState(false),[recoveryError,setRecoveryError]=useState("");
  const [decisions,setDecisions]=useState<Record<string,ExtractionDecision>>({}),[imported,setImported]=useState(false);
  const [readinessError,setReadinessError]=useState("");
  const [recoverPending,setRecoverPending]=useState(false);
  const pending=useRef(false),active=useRef(true);
  const cancellationRequested=useRef(false);const [cancelBusy,setCancelBusy]=useState(false);
  const terminal=useRef<ClothesExtraction["state"]|null>(null);
  useEffect(()=>{active.current=true;
    recover(true).finally(()=>{if(active.current)setCheckedSaved(true);});
    return()=>{active.current=false;};},[photo]);
  function receive(value:ClothesExtraction,request:string){
    if(!active.current)return;
    if(!value?.binding||value.binding.photo_id!==photo||value.binding.request_id!==request)throw new ApiError("Extraction belongs to another photograph. Your edits were kept.",409);
    if(!["checking_resources","extracting","review_needed","failed"].includes(value.state))throw new Error("Unknown extraction status");
    if(terminal.current){if(value.state==="checking_resources"||value.state==="extracting")return;
      if(value.state!==terminal.current)throw new ApiError("The saved extraction source changed.",409);}
    if(value.state==="failed"||value.state==="review_needed")terminal.current=value.state;
    setAttempt(request);setRecoveryError("");setRecoverPending(false);
    setResult(value);
    onResult?.(value);
    setMessage(extractionProgress(value.state));
    setNotice(value.state==="failed"?extractionNotice(value.error?.reason??value.error?.message,true):null);
    if(unified&&value.state==='review_needed'&&!imported&&!edited&&!selection){
      const reference:ExtractionReference={request_id:request,capture_sha256:value.capture_sha256!,reviewed:false,
        garment_reviews:(value.proposals?.garments??[]).map(g=>({id:g.id,decision:'keep'}))};
      setDecisions(Object.fromEntries(reference.garment_reviews.map(r=>[r.id,r.decision])));
      onUse(value,reference);setImported(true);
    }
    if(value.state==="review_needed"&&selection?.request_id===request&&selection.capture_sha256===value.capture_sha256){
      setDecisions(Object.fromEntries(selection.garment_reviews.map(r=>[r.id,r.decision])));setImported(true);}
  }
  function fail(error:unknown){
    if(!active.current)return;
    if(terminal.current==="failed"){setRecoveryError(error instanceof ApiError&&error.status===410?"The photo session has now expired. Your recorded failure and draft are kept; upload a new photo to continue.":"Saved status could not be refreshed. The last recorded failure is still shown.");return;}
    setNotice(extractionNotice(error));setMessage("Extraction status unavailable");
  }
  async function recover(initial=false){
    try{const value=await pilotRequest<ClothesExtraction>(`/photos/${photo}/extraction`);receive(value,value?.binding?.request_id);}
    catch(error){if(initial&&error instanceof ApiError&&error.status===404&&/no saved extraction|extraction not found/i.test(error.message)){if(active.current){setMessage("Ready");setNotice(null);setRecoverPending(false);}return;}fail(error);if(initial&&(!(error instanceof ApiError)||error.status===0||error.status>=500))setRecoverPending(true);}
  }
  useEffect(()=>{
    if(!recoverPending||attempt||expired)return;
    const timer=setTimeout(()=>{setRecoverPending(false);void recover(true);},5000);
    return()=>clearTimeout(timer);
  },[recoverPending,attempt,expired]);
  async function extract(){
    if(pending.current||attempt)return;
    // The disclosed action records this click's execution permission.
    const permit=true;
    pending.current=true;setInFlight(true);
    setNotice(null);setReadinessError("");
    try{
      if(automaticReadiness){
        setMessage("Checking system resources");
        let readiness:{version:string;status:string;ready:boolean;resources_reserved:boolean;attempt_consumed:boolean;extraction_rechecks:boolean};
        try{readiness=await pilotRequest("/readiness");}
        catch{setMessage("Ready");setReadinessError("Could not check system readiness. Check that the backend is available, then try again. No extraction attempt was used.");return;}
        if(!active.current)return;
        const reasons:Record<string,string>={insufficient_ram:"Insufficient system resources. Please close unnecessary applications and try again.",insufficient_vram:"Insufficient GPU memory. Close unnecessary GPU applications or wait for other work to finish, then try again.",gpu_activity:"GPU activity could not be safely accommodated. Wait for other GPU work to finish, then try again.",conflicting_processing:"Other processing or try-on work is active. Wait for it to finish, then try again.",unable_to_verify:"The system could not verify that extraction is safe. Check the backend and try again."};
        if(!["student1-readiness-e18-3-0.1.0","student1-review-readiness-1.0.0"].includes(readiness?.version)||readiness.resources_reserved!==false||readiness.attempt_consumed!==false||readiness.extraction_rechecks!==true||readiness.status!=="ready"||readiness.ready!==true){
          setMessage(["insufficient_ram","insufficient_vram"].includes(readiness?.status)?"Insufficient system resources":"Extraction unavailable");setReadinessError((reasons[readiness?.status]??reasons.unable_to_verify)+" No extraction attempt was used.");return;
        }
      }
      if(!active.current)return;
      const request=crypto.randomUUID().replaceAll("-","");setAttempt(request);setMessage("Submitting extraction request");
      try{receive(await pilotRequest<ClothesExtraction>(`/photos/${photo}/extract`,pilotJSON({mode:"quick",request_id:request,
        execution_permitted:permit,games_closed:permit,jobs_idle:permit,real_photo_confirmed:real,desktop_activity_permitted:desktopAdmission&&permit,initial_draft:draft,initial_layers:layers})),request);}
      catch(error){fail(error);}

    } finally{pending.current=false;if(active.current){setInFlight(false);}}
  }
  useEffect(()=>{
    if(!onCancelReady)return;
    if(!desktopAdmission||!attempt||terminal.current||cancelBusy||cancellationRequested.current||(!inFlight&&result?.state!=="checking_resources"&&result?.state!=="extracting")){
      onCancelReady(null);return;
    }
    onCancelReady(async()=>{
      if(cancellationRequested.current)return;
      cancellationRequested.current=true;setCancelBusy(true);setMessage("Requesting cancellation; waiting for the saved outcome.");
      try{
        const value=await pilotRequest<{state:string}>(`/photos/${photo}/extraction/${attempt}/cancel`,{method:"POST"});
        setMessage(value.state==="finished"?"Extraction finished before cancellation; checking the saved result.":"Cancellation requested; waiting for worker cleanup.");
      }catch(error){cancellationRequested.current=false;fail(error);}
      finally{if(active.current)setCancelBusy(false);}
    });
    return()=>onCancelReady(null);
  },[onCancelReady,desktopAdmission,attempt,inFlight,result?.state,cancelBusy,photo]);
  useEffect(()=>{
    if(!attempt||expired||terminal.current)return;
    let cancelled=false;
    let timer:ReturnType<typeof setTimeout>;
    async function poll(){
      // The extraction POST can finish after a poll timer was scheduled.
      // A terminal receipt from either path cancels further status requests.
      if(cancelled||terminal.current)return;
      try{
        const value=await pilotRequest<ClothesExtraction>(`/photos/${photo}/extraction/${attempt}`);
        if(cancelled)return;
        receive(value,attempt);
        if(value.state==="failed"||value.state==="review_needed")return;
      }catch(error){
        if(cancelled)return;
        if(error instanceof ApiError&&[401,403,404,409,410].includes(error.status)){
          fail(error);return;
        }
        fail(error);
      }
      if(!cancelled&&!terminal.current)timer=setTimeout(poll,1500);
    }
    timer=setTimeout(poll,1500);
    return()=>{cancelled=true;clearTimeout(timer);};
  },[attempt,expired,photo]);
  const rows=result?.proposals?.garments??[];
  const keptMasks=(result?.proposals?.supporting??[]).filter(g=>decisions[g.source_item_id]==="keep").map(g=>g.mask_sha256).filter((m):m is string=>!!m);
  const duplicateKept=new Set(keptMasks).size!==keptMasks.length;
  const ready=result?.state==="review_needed"&&!!result.capture_sha256&&rows.every(g=>!!decisions[g.id])&&!duplicateKept;
  return <section aria-label="Clothes extraction" className="space-y-3 rounded-3xl border border-slate-200 bg-white p-5 text-sm leading-relaxed text-slate-600 sm:p-7">
    <h3 className="font-semibold">Extract clothes</h3>
    <p>By clicking Extract clothes, you confirm games are closed and processing/try-on are idle, and permit this extraction{desktopAdmission?" with monitored desktop activity":""}. Safety checks run automatically. You can also enter clothes manually.</p>
    <p role="status" aria-live="polite">{result||notice||available?message:"Clothes extraction unavailable — use manual entry."}</p>
    {notice&&<div role="alert" aria-label={notice.heading} className="space-y-2 rounded border border-red-300 bg-red-50 p-4 text-red-950">
      <h4 className="font-semibold">{notice.heading}</h4><p>{notice.reason}</p><p>{notice.explanation}</p><p>{notice.next}</p>
      {process.env.NODE_ENV!=="production"&&<details><summary>Technical details</summary><pre className="whitespace-pre-wrap text-xs">{JSON.stringify(notice.technical,null,2)}</pre><p>Private paths, credentials and raw guard logs are not displayed.</p></details>}
    </div>}
    {readinessError&&<p role="alert">{readinessError}</p>}
    {recoveryError&&<p role="status">{recoveryError}</p>}
    {!real&&<p>Check “This is my real example” below before extraction.</p>}
    <div className="flex flex-wrap gap-2"><button className={button} disabled={!checkedSaved||!available||!real||!!attempt||expired||!!notice||inFlight} onClick={()=>run("Extraction request in progress",extract)}>Extract clothes</button>
    </div>
    {attempt&&<p>This photo has one extraction attempt. Manual entry remains available.</p>}
    {result?.state==="review_needed"&&!unified&&<>
      <h4 className="font-semibold">Detected clothes</h4>
      <p>Check the highlighted mask against the original photograph. Keep only distinct garments worn by the person you are reviewing. Reject false items, another person’s clothes and duplicate fragments. These selections are your assertions, not detector-verified identity.</p>
      {!rows.length&&<p>No supported clothes were detected. You can still enter the outfit manually.</p>}
      {!!result.proposals?.overlaps.length&&<p>Some masks overlap. Check whether they represent separate garments or duplicate fragments; no items have been merged automatically.</p>}
      {duplicateKept&&<p role="alert">The same mask was selected twice. Keep only one copy and reject the duplicate. Add any genuinely missing garment manually.</p>}
      {rows.map((g,i)=>{const support=result.proposals?.supporting.find(s=>s.source_item_id===g.id);return <div key={g.id} className="space-y-2 rounded border p-3">
        <h5>Detected item {i+1}: {(support?.detector_class??g.category).replaceAll("_"," ")}</h5>
        <Highlight path={`/photos/${photo}/extraction/${attempt}/items/${g.id}/overlay`} label={`Mask highlight for detected item ${i+1}`}/>
        <Highlight path={`/photos/${photo}/extraction/${attempt}/items/${g.id}/crop`} label={`Original garment crop for detected item ${i+1}`}/>
        <div className="flex flex-wrap gap-2" aria-label={`Colour swatches for item ${i+1}`}>{(support?.extracted_palette??support?.source_pixel_palette)?.palette.map((p,j)=><span key={j} className="rounded border px-2 py-1"><span aria-hidden="true" className="mr-2 inline-block h-4 w-4 border" style={{backgroundColor:p.hex}}/>{p.hex} ({Math.round(p.percentage*100)}%)</span>)}</div>
        <label>Check detected item {i+1}<select aria-label={`Check detected item ${i+1}`} disabled={imported} value={decisions[g.id]??""} onChange={e=>setDecisions(old=>({...old,[g.id]:e.target.value as ExtractionDecision}))}>
          <option value="">Choose…</option><option value="keep">Keep — intended person, distinct physical garment</option>
          <option value="wrong_person">Reject — another person</option><option value="false_detection">Reject — not a garment</option><option value="duplicate">Reject — duplicate fragment</option>
        </select></label>
        {support?.unmapped_attributes&&<details><summary>Optional clothing suggestions — not confirmed</summary>
          <ul>{attributeSuggestions(draft.find(item=>item.id===g.id)?.role??g.role,support.unmapped_attributes).filter(v=>v.applicable===true).map(v=><li key={v.field}>{v.field.replaceAll("_"," ")}: {String((v.prediction as {value?:unknown})?.value??"Unknown")} (model suggestion)</li>)}</ul>
          {attributeSuggestions(draft.find(item=>item.id===g.id)?.role??g.role,support.unmapped_attributes).some(v=>v.applicable===false)&&<p>Neckline and sleeve predictions do not apply to this garment type and are excluded from the review.</p>}
          <p>Keep Unknown if you cannot check a suggestion. Model labels do not establish physical fit or suitability.</p>
          {process.env.NODE_ENV!=="production"&&<details><summary>Technical source details (development)</summary><pre className="max-h-48 overflow-auto whitespace-pre-wrap text-xs">{JSON.stringify(support.unmapped_attributes,null,2)}</pre><p>Original predictions are preserved, including inapplicable values; they are not confirmed facts.</p></details>}
        </details>}
      </div>;})}
      <p>Swatches measure masked pixels; they are not confirmed colour names. Name colours only after checking them. Pattern and style stay Unknown until reviewed. Generic tops can be corrected to Jersey; socks and shoes must be added manually if visible.</p>
      {edited&&<label className="flex gap-2"><input type="checkbox" checked={replace} onChange={e=>setReplace(e.target.checked)}/>Replace my current garment draft with these checked clothes. My earlier draft stays in the source record.</label>}
      <button className={button} disabled={!ready||(edited&&!replace)} onClick={()=>{
        onUse(result!,{request_id:attempt,capture_sha256:result!.capture_sha256!,reviewed:false,garment_reviews:rows.map(g=>({id:g.id,decision:decisions[g.id]}))});
        setImported(true);setReplace(false);setMessage("Extraction completed");
      }}>Use checked clothes</button>
      {imported&&<p>Checked clothes are in the garment form below. Correct categories and attributes, remove unwanted items, add missed clothing, then confirm the complete outfit. No outfit details were confirmed automatically.</p>}
      {process.env.NODE_ENV!=="production"&&<details><summary>Extraction source details</summary><pre className="max-h-64 overflow-auto whitespace-pre-wrap text-xs">{JSON.stringify({version:result.version,state:result.state,source:"Student 1",garment_count:rows.length,confirmed:false},null,2)}</pre></details>}
    </>}
    {unified&&result?.state==='review_needed'&&edited&&!imported&&!selection&&<><p>A saved result is available. Your current edits have been kept.</p><label><input type="checkbox" checked={replace} onChange={e=>setReplace(e.target.checked)}/> Replace my current draft with these saved clothing suggestions.</label><button className={button} disabled={!replace} onClick={()=>{onUse(result,{request_id:attempt,capture_sha256:result.capture_sha256!,reviewed:false,garment_reviews:rows.map(g=>({id:g.id,decision:'keep'}))});setImported(true);}}>Use saved clothing suggestions</button></>}
  </section>;
}
