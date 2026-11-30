"use client";
import { useEffect,useRef,useState } from "react";
import { ThumbsUp, ThumbsDown, LoaderCircle, Check, RotateCcw } from "lucide-react";
import { ApiError,getOutfitFeedback,saveOutfitFeedback,type PersonalizationDisplay,type OutfitFeedback } from "../lib/api";

function feedbackFailure(cause:unknown){
  if(cause instanceof ApiError&&cause.message==='SemanticResourceUnavailable')return 'There is not enough available RAM to verify the saved recommendation. Free optional memory and check again; your existing rating is preserved.';
  if(cause instanceof ApiError&&cause.status===401)return 'Your sign-in expired. Sign in again before changing an outfit rating.';
  return '';
}

function checkedRating(response:OutfitFeedback,profile:string|undefined,recommendationId:string,wearerId:string|undefined){
  if(response.verdict!==null&&response.verdict!=="like"&&response.verdict!=="dislike")throw new Error("Invalid saved rating");
  if(profile==="registered_wardrobe_quality_v1"&&(response.scope!=="exact_complete_outfit"||response.recommendation_id!==recommendationId||response.wearer_profile_id!==wearerId))throw new Error("Saved rating does not match this outfit and wearer");
  return response.verdict;
}

export default function PersonalizationControls({value,recommendationId,wearerId}:{value?:PersonalizationDisplay;recommendationId:string;wearerId?:string|null}) {
  return <RatingControls key={`${recommendationId}:${wearerId}:${value?.profile}`} value={value} recommendationId={recommendationId} wearerId={wearerId}/>;
}

function RatingControls({value,recommendationId,wearerId}:{value?:PersonalizationDisplay;recommendationId:string;wearerId?:string|null}) {
  const [verdict,setVerdict]=useState<string|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState("");
  const [loading,setLoading]=useState(true),[loadError,setLoadError]=useState(false),[attempt,setAttempt]=useState(0);
  const generation=useRef(0),saving=useRef(false);
  const profile=value?.profile;
  useEffect(()=>{
    const identity=++generation.current;saving.current=false;
    void Promise.resolve().then(async()=>{
      if(generation.current!==identity)return;
      setBusy(false);setVerdict(null);setMessage("");setLoadError(false);setLoading(true);
      try {if(profile&&wearerId){const r=await getOutfitFeedback(recommendationId,wearerId);const verdict=checkedRating(r,profile,recommendationId,wearerId);if(generation.current===identity)setVerdict(verdict);}}
      catch(cause) {if(generation.current===identity){setLoadError(true);setMessage(feedbackFailure(cause)||"Could not check your current rating. No preference was changed.");}}
      finally {if(generation.current===identity)setLoading(false);}
    });
    return()=>{generation.current+=1;};
  },[recommendationId,wearerId,profile,attempt]);
  if(!value||!wearerId)return null;
  const registered=value.profile==="registered_wardrobe_quality_v1";
  async function save(choice:"like"|"dislike"|"clear") {
    if(saving.current||loading||loadError||!wearerId)return;saving.current=true;setBusy(true);setMessage("");const identity=generation.current;
    try {const r=await saveOutfitFeedback(recommendationId,wearerId,choice);const verdict=checkedRating(r,profile,recommendationId,wearerId);if(generation.current===identity){setVerdict(verdict);setMessage(verdict==="like"?"Liked outfit saved.":verdict==="dislike"?"Disliked outfit saved.":"Outfit rating cleared.");}}
    catch(cause) {if(generation.current===identity)setMessage(feedbackFailure(cause)||"Feedback could not be saved. No success is assumed; try again.");} finally {if(generation.current===identity){saving.current=false;setBusy(false);}}
  }
  return <section aria-label="Personalization and variety" className="space-y-3 rounded-2xl bg-[#faf7f9] p-4 text-sm sm:p-5">
    <div className="flex flex-wrap items-center justify-between gap-4"><div><h4 className="font-semibold text-slate-900">Would you wear this?</h4><p className="mt-1 text-slate-500">Your rating helps shape future suggestions.</p></div>
    <div className="flex flex-wrap gap-2">
      <button type="button" disabled={busy||loading||loadError} aria-label="Like this outfit" aria-pressed={verdict==="like"} onClick={()=>void save("like")} className={`inline-flex min-h-11 items-center gap-2 rounded-xl border px-4 font-semibold transition-colors disabled:opacity-50 ${verdict==="like"?"border-emerald-600 bg-emerald-100 text-emerald-800":"border-slate-200 bg-white text-slate-600 hover:border-emerald-400 hover:text-emerald-700"}`}><ThumbsUp size={18} aria-hidden="true" fill={verdict==="like"?"currentColor":"none"}/>{verdict==="like"?"Liked":"Like"}{verdict==="like"&&<Check size={14} aria-hidden="true"/>}</button>
      <button type="button" disabled={busy||loading||loadError} aria-label="Dislike this outfit" aria-pressed={verdict==="dislike"} onClick={()=>void save("dislike")} className={`inline-flex min-h-11 items-center gap-2 rounded-xl border px-4 font-semibold transition-colors disabled:opacity-50 ${verdict==="dislike"?"border-rose-600 bg-rose-100 text-rose-800":"border-slate-200 bg-white text-slate-600 hover:border-rose-400 hover:text-rose-700"}`}><ThumbsDown size={18} aria-hidden="true" fill={verdict==="dislike"?"currentColor":"none"}/>{verdict==="dislike"?"Disliked":"Dislike"}{verdict==="dislike"&&<Check size={14} aria-hidden="true"/>}</button>
      {verdict&&<button type="button" disabled={busy||loading||loadError} onClick={()=>void save("clear")} aria-label="Clear feedback" className="inline-flex min-h-11 items-center gap-1 rounded-xl px-2 text-xs text-slate-500 underline underline-offset-4 disabled:opacity-50"><RotateCcw size={13} aria-hidden="true"/>Clear</button>}
    </div></div>
    <div aria-live="polite" aria-atomic="true" className="text-xs text-slate-500">
      {loading&&<p className="flex items-center gap-2" role="status"><LoaderCircle size={14} className="animate-spin" aria-hidden="true"/>Checking your current outfit rating…</p>}
      {busy&&<p className="flex items-center gap-2" role="status"><LoaderCircle size={14} className="animate-spin" aria-hidden="true"/>Saving your outfit rating…</p>}
      {!loading&&!loadError&&!busy&&!message&&<p role="status">{verdict==="like"?"Your saved rating: liked.":verdict==="dislike"?"Your saved rating: disliked.":"No outfit rating saved."}</p>}
      {!loading&&!loadError&&verdict&&!message&&<p className="mt-1">You previously rated this same garment combination. A new recommendation doesn’t add a rating.</p>}
      {message&&<p role="status" className={["Liked outfit saved.","Disliked outfit saved.","Outfit rating cleared."].includes(message)?"font-medium text-emerald-800":"text-amber-800"}>{message}</p>}
    </div>
    {loadError&&<button type="button" onClick={()=>setAttempt(n=>n+1)} className="min-h-11 underline">Check current rating again</button>}
    <details className="text-xs text-slate-500"><summary className="cursor-pointer py-1">How ratings and variety work</summary><div className="space-y-2 pt-2">
    {registered ? <p>Your explicit rating takes precedence for this complete outfit. Otherwise recorded clothing preferences contribute to ranking; without either, a neutral reference applies. Variety chooses among equal highest-total scores; required conditions stay unchanged.</p> : <p>Recorded clothing preferences contribute to P. Variety and explicit feedback only reorder outfits with identical R, C, P and total scores. No hard requirement is relaxed.</p>}
    <p>{value.reason==="request_policy_unchanged"?"Request-local preferences and continuation ordering are unchanged.":`Compared ${value.eligible_ties} exact-score ties; ${value.applied?`a less repeated or explicitly preferred ${registered?"outfit":"base"} was selected`:"the existing winner was retained"}.`}</p>
    <p>Like or dislike applies only to this exact {registered ? "complete" : "base"} outfit, not every garment, colour or style. Viewing, saving and “Suggest another outfit” never imply dislike. Feedback affects future new chats, not this result or its continuation. A disliked outfit can still be selected when it remains the highest eligible result.</p>
    {registered && <p>Alternatives can share a base outfit with a different outer layer. Previous alternatives count as exposure only; they never imply dislike.</p>}
    <p>Variety uses the last 10 completed recommendations for this wearer. The newest 20 explicit {registered ? "complete" : "base"}-outfit feedback choices are retained; older choices fall outside this bounded profile.</p>
    <a href="/profile" className="underline">Edit clothing preferences for the selected wearer</a>
    </div></details>
  </section>;
}
