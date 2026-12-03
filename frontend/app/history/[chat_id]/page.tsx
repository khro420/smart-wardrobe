"use client";
import AssistantNavigation from "@/components/AssistantNavigation";
import { Suspense, useEffect, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import Layout from "@/components/Layout";
import RecommendationResult from "@/components/RecommendationResult";
import { getCompletedChat, type CompletedChat } from "@/lib/api";
import { historySelection } from "@/lib/wearer-selection";
import { errorMessage } from "@/lib/recommendation-messages";
import { sessionOwner } from "@/lib/recommendation-session";

function Detail(){
  const {chat_id:chatId}=useParams<{chat_id:string}>();
  const query=useSearchParams().toString();
  const scope=chatId+"?"+query;
  const [result,setResult]=useState<{scope:string;chat?:CompletedChat;error?:string}>();
  const chat=result?.scope===scope?result.chat:undefined,error=result?.scope===scope?result.error:undefined;
  useEffect(()=>{
    let active=true;const owner=sessionOwner();
    getCompletedChat(chatId,historySelection()).then(value=>{if(active)setResult(sessionOwner()===owner?{scope,chat:value}:{scope,error:"Your sign-in or selected wearer changed. Reopen history for the selected wearer."});})
      .catch(cause=>{if(active&&sessionOwner()===owner)setResult({scope,error:errorMessage(cause)});});
    return ()=>{active=false;};
  },[chatId,scope]);
  return <div className="aura-workflow space-y-6"><Link href={`/history${query?"?"+query:""}`} className="aura-button-quiet"><ArrowLeft size={16} aria-hidden="true"/>Back to history</Link>
    <header><p className="text-xs font-semibold tracking-wide text-[#6d335b]">AURA · Saved outfit</p><h1 className="mt-2 text-3xl font-semibold tracking-tight">Your past recommendation</h1><p className="mt-3 text-sm text-slate-500">The original result, kept for reference. Nothing is generated or changed when you open it.</p></header>
    {error?<p role="alert" className="rounded-2xl bg-rose-50 p-4 text-sm text-rose-800">{error}</p>:!chat?<p role="status">Loading saved outfit…</p>:<>
      <section className="rounded-2xl border border-slate-200 bg-white p-5"><h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Your question</h2><p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed">{chat.request_text}</p></section>
      <RecommendationResult key={chat.recommendation.id} recommendation={chat.recommendation} historical/>
      <details className="aura-disclosure rounded-2xl border border-slate-200 bg-white p-5"><summary className="cursor-pointer text-sm font-semibold">Saved request details</summary>{chat.structured_request?<dl className="mt-4 grid gap-3 sm:grid-cols-2">{["occasion","style","colours","garment_categories","formality"].map(field=><div key={field}><dt className="text-xs capitalize text-slate-500">{field.replaceAll("_"," ")}</dt><dd className="mt-1 text-sm">{chat.structured_request?.[field]==null?"Not specified":typeof chat.structured_request[field]==="string"?String(chat.structured_request[field]).replaceAll("_"," "):JSON.stringify(chat.structured_request[field])}</dd></div>)}</dl>:<p className="mt-3 text-sm text-slate-500">Detailed interpretation was not recorded in this older entry.</p>}</details>
      <Link href="/assistant" className="aura-button-primary">Ask a new outfit question</Link>
    </>}
  </div>;
}
export default function ChatPage(){return <Layout><AssistantNavigation/><Suspense fallback={<p role="status">Loading saved outfit…</p>}><Detail/></Suspense></Layout>;}
