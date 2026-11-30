"use client";
import {useEffect,useRef,useState} from "react";
import {ApiError,candidateCapabilities,submitCandidate,closeCandidate,type CandidatePreview,type CandidateCommand} from "@/lib/api";
import RecommendationClarification from "./RecommendationClarification";
import RecommendationEvidence from "./RecommendationEvidence";
import ProtectedImage from "./ProtectedImage";
import {CapturedAttributeRequirements} from "./AttributeRequirements";

/** Explicit, temporary testing mode. Stable Assistant drafts and history stay separate. */
export default function RecommenderCandidate({wearer}: {wearer:string}) {
 const [cap,setCap]=useState<{enabled:boolean;interpreter:string}>();
 const [text,setText]=useState("");const [value,setValue]=useState<CandidatePreview>();
 const [pending,setPending]=useState(false);const [error,setError]=useState("");
 const [retry,setRetry]=useState<CandidateCommand>();const busy=useRef(false);const generation=useRef(0);
 useEffect(()=>{let active=true;void candidateCapabilities(wearer).then(v=>{if(active)setCap(v);}).catch(()=>{});return()=>{active=false;generation.current+=1;};},[wearer]);
 async function send(command:CandidateCommand){
  if(busy.current)return;busy.current=true;setPending(true);setError("");setRetry(undefined);const current=generation.current;
  try{const next=await submitCandidate(wearer,command);if(generation.current===current){setValue(next);setText("");}}
  catch(cause){if(generation.current===current){setError(cause instanceof Error?cause.message:"The candidate request failed. No automatic retry will run.");if(!(cause instanceof ApiError)||cause.status>=500)setRetry(command);}}
  finally{busy.current=false;if(generation.current===current)setPending(false);}
 }
 const message=(raw:string)=>{
  if(!raw.trim()||raw.length>500)return;
  void send({action:value?"message":"start",request_text:raw,submission_key:crypto.randomUUID(),...(value?{session_id:value.session_id,revision:value.revision}:{})});
 };
 const newConversation=async()=>{
  if(busy.current)return;busy.current=true;setPending(true);setError("");
  try{
   if(value)await closeCandidate(wearer,value.session_id);
   generation.current+=1;setValue(undefined);setText("");setRetry(undefined);
  }catch(cause){setError(cause instanceof Error?cause.message:"Could not close the candidate conversation. No data was deleted.");}
  finally{busy.current=false;setPending(false);}
 };
 if(!cap?.enabled)return null;
 return <details className="space-y-4 rounded-xl border border-violet-200 bg-violet-50/40 p-4">
  <summary className="cursor-pointer font-semibold">Try the candidate recommender (development)</summary>
  <section aria-label="Candidate recommender" className="mt-4 space-y-4">
   <p>Test interpreter {cap.interpreter} with this wearer’s confirmed wardrobe. The stable recommender above remains the default.</p>
   <p className="text-sm">Candidate results are temporary and are not saved to Recommendation History. A backend restart or about 20 minutes without a request ends this conversation.</p>
   {value && <>
    <p className="rounded-lg border border-amber-300 p-3 text-sm">{value.interpretation_notice}</p>
    <details><summary className="cursor-pointer">Your candidate conversation</summary>{value.source_requests.map((raw,index)=><p key={index} className="my-2">{raw}</p>)}</details>
    <RecommendationClarification value={value.understanding} pending={pending} onAnswer={message} onContextChoice={context=>void send({action:"confirm_context",context,session_id:value.session_id,revision:value.revision,submission_key:crypto.randomUUID()})}/>
    <CapturedAttributeRequirements value={value.understanding.known.hard_conditions??undefined}/>
    {!!value.understanding.known.wishes.length&&<details><summary className="cursor-pointer">Understood optional preferences</summary>{value.understanding.known.wishes.map((wish,index)=><p key={index}>{wish.negative?"Prefer to avoid":"Prefer"} {wish.role.replaceAll("_"," ")}: {wish.predicates.map(p=>`${p.negative?"not ":""}${p.attribute.replaceAll("_"," ")} ${p.values.map(String).join(" or ")}`).join("; ")}.</p>)}</details>}
   </>}
   <label className="block space-y-1"><span className="font-semibold">{value?"Refine or clarify this candidate request":"Candidate outfit request"}</span>
    <textarea maxLength={500} rows={3} value={text} disabled={pending} onChange={event=>{setText(event.target.value);setRetry(undefined);}} className="w-full rounded-xl border p-3" placeholder="For example: choose a white shirt with black trousers."/>
   </label>
   <div className="flex flex-wrap gap-3">
    <button type="button" disabled={pending||!text.trim()} onClick={()=>message(text)} className="min-h-11 rounded-lg bg-[#6d335b] px-4 font-semibold text-white disabled:opacity-50">{value?"Send candidate follow-up":"Test candidate request"}</button>
    {value&&value.understanding.status==="ready"&&<button type="button" disabled={pending} onClick={()=>message("Suggest another outfit.")} className="rounded-lg border px-4">Try another candidate outfit</button>}
    <button type="button" disabled={pending} onClick={newConversation} className="rounded-lg border px-4">New candidate conversation</button>
   </div>
   {pending&&<p role="status">Checking your request and verified wardrobe combinations…</p>}
   {error&&<div role="alert" className="space-y-2 rounded-lg border border-amber-300 p-3"><h3 className="font-semibold">Candidate request could not finish</h3><p>{error}</p><p>The stable recommender and your wardrobe are unchanged. No automatic retry will run.</p>{retry&&<button type="button" disabled={pending} onClick={()=>void send(retry)} className="underline">Retry this candidate request</button>}</div>}
   {value?.recommendation&&<section aria-label="Candidate outfit result" className="space-y-3">
    <h3 className="font-semibold">{value.recommendation.status==="Selected"?"Candidate outfit":"No verified candidate outfit"}</h3>
    <RecommendationEvidence value={value.recommendation.assessment}/>
    <div className="grid gap-3 sm:grid-cols-3">{value.recommendation.items.map(item=><article key={item.garment_id} className="rounded-lg border bg-white p-3">
     <ProtectedImage mediaId={item.media_id} alt={item.name||"Registered garment"} className="h-40 w-full rounded object-contain"/>
     <p className="mt-2 font-semibold">{item.name||item.attributes.category.replaceAll("_"," ")}</p><p className="text-sm">{item.attributes.category.replaceAll("_"," ")}</p>
    </article>)}</div>
    {!!value.recommendation.wishes?.length&&<p className="text-sm">Optional preferences: {value.recommendation.wishes.map(w=>w.state==="Satisfied"?"met":w.state==="Unverifiable"?"not verifiable from saved facts":"not met").join("; ")}. Required conditions remain mandatory.</p>}
   </section>}
  </section>
 </details>;
}
