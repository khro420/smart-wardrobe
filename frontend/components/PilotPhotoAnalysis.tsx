"use client";

import {useEffect,useRef,useState} from "react";
import {analysisProposals,pilotJSON,pilotRequest} from "@/lib/outfit-review-pilot";
import type {PilotAnalysis,PilotGarment,PilotLayer} from "@/lib/outfit-review-pilot";

const button="rounded bg-slate-900 px-4 py-2 text-white disabled:opacity-40";

export default function PilotPhotoAnalysis({photo,available,real,draft,layers,edited,onResult,run}:{photo:string;available:boolean;real:boolean;draft:PilotGarment[];layers:PilotLayer[];edited:boolean;onResult:(value:PilotAnalysis,importDraft:boolean)=>void;run:(label:string,fn:()=>Promise<void>)=>Promise<void>}){
  const [gpu,setGpu]=useState(false),[replace,setReplace]=useState(false),[attempt,setAttempt]=useState("");
  const [stage,setStage]=useState("Ready to analyze"),[error,setError]=useState(""),[result,setResult]=useState<PilotAnalysis|null>(null);
  const [keptDraft,setKeptDraft]=useState(false);
  const [importedProjection,setImportedProjection]=useState("");
  const active=useRef(true),applied=useRef(false),pending=useRef(false),initialDraft=useRef(""),latestDraft=useRef("");
  latestDraft.current=JSON.stringify({draft,layers});
  const proposed=analysisProposals(result);
  const canImportSaved=result?.state==="completed"&&proposed?.usable&&importedProjection!==(proposed.version??"legacy");
  useEffect(()=>{active.current=true;return()=>{active.current=false;};},[]);
  function receive(value:PilotAnalysis,request:string){
    if(value.binding.photo_id!==photo||value.binding.request_id!==request)throw new Error("The analysis belongs to another photo or request. Your current details were kept.");
    if(!active.current)return;
    setResult(value);
    if(value.state==="completed"){
      if(!value.observation_sha256||!value.proposals)throw new Error("The AI source is incomplete. Your manual details were kept.");
      setStage("Analysis completed");
      if(!applied.current){const unchanged=initialDraft.current===latestDraft.current;applied.current=true;setKeptDraft(!unchanged);onResult(value,unchanged);if(unchanged&&analysisProposals(value)?.usable)setImportedProjection(analysisProposals(value)?.version??"legacy");}
      else if(analysisProposals(value)?.version!==analysisProposals(result)?.version)onResult(value,false); // Never overwrite edits on refresh.
    }else if(value.state==="failed"){
      setStage("Analysis failed — manual entry is available");
      setError((value.error?.message??"AI analysis failed. You can enter the clothing details manually.")+(value.error?.reason?" "+value.error.reason:""));
    }else setStage("Analyzing — keep this page open; do not resubmit");
  }
  async function analyze(){
    if(pending.current||attempt)return;
    pending.current=true;
    initialDraft.current=latestDraft.current;
    const request=crypto.randomUUID().replaceAll("-","");setAttempt(request);setError("");setStage("Analyzing — checking resources before model loading");
    try{
      receive(await pilotRequest<PilotAnalysis>(`/photos/${photo}/analyze`,pilotJSON({mode:"quick",request_id:request,gpu_available:gpu,games_closed:gpu,real_photo_confirmed:real,initial_draft:draft,initial_layers:layers})),request);
    }catch(e){if(active.current){setStage("Analysis unavailable — manual entry is available");setError((e instanceof Error?e.message:"No analysis response was received.")+" If the request may still be running, check its status. No retry will start automatically.");}}
    finally{pending.current=false;if(active.current)setGpu(false);}
  }
  return <section aria-label="Automatic garment proposals" className="space-y-3 rounded border border-slate-200 p-4">
    <h3 className="font-semibold">Optional AI garment entry</h3>
    <p>AI proposes visible clothing; you decide what is correct. Analysis uses the local GPU. Manual entry and feedback remain available without it.</p>
    <p role="status" aria-live="polite">{!available?"Resource unavailable — AI analysis isn't enabled here. You can enter the clothing details manually.":stage}</p>
    {error&&<p role="alert">{error}</p>}
    {!real&&<p>Check “This is my real example” below before requesting analysis.</p>}
    {edited&&(!attempt||canImportSaved)&&<label className="flex gap-2"><input type="checkbox" checked={replace} onChange={e=>setReplace(e.target.checked)}/>{canImportSaved?"Replace my current draft with these saved AI proposals. This deliberately replaces my edits.":"Replace my current draft with AI proposals if analysis succeeds. My current draft will be retained in the analysis record."}</label>}
    <label className="flex gap-2"><input type="checkbox" checked={gpu} onChange={e=>setGpu(e.target.checked)}/>My games are closed, wardrobe processing/VTON are idle, and I permit this single GPU analysis now.</label>
    <button className={button} disabled={!available||!real||!gpu||!!attempt||(edited&&!replace)} onClick={()=>run("Analyzing outfit — safety checks and model inference",analyze)}>Analyze outfit</button>
    {attempt&&result?.state!=="completed"&&result?.state!=="failed"&&<button className={button} onClick={()=>run("Checking the existing analysis — no new inference",async()=>{
      setError("");try{receive(await pilotRequest<PilotAnalysis>(`/photos/${photo}/analysis/${attempt}`),attempt);}catch(e){setError(e instanceof Error?e.message:"Status unavailable. Your manual details are kept.");}
    })}>Check analysis status</button>}
    {attempt&&result?.state==="completed"&&<button className={button} onClick={()=>run("Refreshing saved proposals — no inference",async()=>{
      setError("");try{receive(await pilotRequest<PilotAnalysis>(`/photos/${photo}/analysis/${attempt}`),attempt);}catch(e){setError(e instanceof Error?e.message:"Saved proposals unavailable. Your edits were kept.");}
    })}>Refresh saved proposals (no inference)</button>}
    {canImportSaved&&result&&<button className={button} disabled={edited&&!replace} onClick={()=>{onResult(result,true);setImportedProjection(proposed!.version??"legacy");setKeptDraft(false);setReplace(false);}}>Use saved AI proposals as draft (no inference)</button>}
    {result?.state==="completed"&&<>
      <p className="font-semibold">AI found these clothes. Please check the details.</p>
      {keptDraft&&<p>Your manual edits were kept. The recovered AI proposals did not replace your current draft.</p>}
      {!proposed?.usable&&<p>The people or garment identities were not clear enough to prefill safely. Enter your checked clothing details manually; the original AI output is retained separately.</p>}
      {proposed?.usable&&proposed.garments.some(g=>g.category_review_required)&&<p>Some clothing types are uncertain. Check the proposed type and alternatives for each affected garment before confirming.</p>}
      <p>AI-proposed values are not confirmed facts. Remove false items, correct wrong details, add missing garments and keep uncertain values Unknown. Confirm every retained attribute and layer before feedback.</p>
      {!!proposed?.issues.length&&<p>Some AI details need extra review. Check missing items, categories and relationships against the photo before confirming.</p>}
      {(keptDraft||!proposed?.usable)&&<ul>{proposed?.garments.map(g=><li key={g.id}>AI proposed {g.category.replaceAll("_"," ")}: {g.colours.state==="unknown"?"colour Unknown":(g.colours.state==="uncertain"?"possible colours: ":"")+g.colours.values.join(" / ")}; {g.style.state==="unknown"?"style Unknown":(g.style.state==="uncertain"?"possible styles: ":"")+g.style.values.join(" / ")}. These details remain unconfirmed.</li>)}</ul>}
      {proposed?.footwear_visibility==="not_visible"&&<p>The AI did not report visible shoes. Socks do not establish that shoes are visible.</p>}
      <details><summary>Original AI source and uncertainties</summary><pre className="max-h-72 overflow-auto whitespace-pre-wrap text-xs">{JSON.stringify(result,null,2)}</pre></details>
    </>}
    {attempt&&<p>No second analysis will start for this uploaded photo. Manual corrections remain available.</p>}
  </section>;
}
