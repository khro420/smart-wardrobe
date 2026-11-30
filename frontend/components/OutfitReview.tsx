"use client";
import {useCallback,useEffect,useMemo,useState} from "react";
import OutfitReviewPilot from "./OutfitReviewPilot";
import {ReviewTransport} from "@/lib/outfit-review-pilot";
import OutfitReadiness from "./OutfitReadiness";

const namespace="/outfit-reviews/clothes";
export default function OutfitReview(){
  const [expires,setExpires]=useState(0),[now,setNow]=useState(0);
  const lease=useCallback((seconds:number)=>{setExpires(Date.now()+seconds*1000);setNow(Date.now());},[]);
  const expired=expires>0&&now>=expires;
  const transport=useMemo(()=>({namespace,onLease:lease,expired}),[lease,expired]);
  useEffect(()=>{const timer=setInterval(()=>setNow(Date.now()),1000);return()=>clearInterval(timer);},[]);
  return <div className="aura-workflow mx-auto max-w-5xl space-y-6">
    <header><p className="mb-2 text-xs font-semibold tracking-wide text-[#6d335b]">AURA · Outfit insights</p><h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Outfit Review</h1><p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-500">See your outfit in a new light. Check the clothes in your photo, then ask about your look or occasion.</p></header>
    {!!expires&&<p role="status" className={`rounded-xl px-4 py-3 text-sm ${expired?"bg-amber-50 text-amber-900":"bg-[#f3edf1] text-[#6d335b]"}`}>{expired?"Temporary photo expired; upload a new photo to continue.":`Private photo: approximately ${Math.ceil((expires-now)/60000)} minutes remaining.`}</p>}
    <ReviewTransport.Provider value={transport}><OutfitReadiness/><OutfitReviewPilot active showHeading={false}/></ReviewTransport.Provider>
  </div>;
}
