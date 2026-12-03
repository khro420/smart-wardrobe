"use client";
import AssistantNavigation from "@/components/AssistantNavigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, ArrowRight, ChevronRight, Shirt, Search } from "lucide-react";
import Layout from "@/components/Layout";
import ProtectedImage from "@/components/ProtectedImage";
import { getChatHistory, type ChatPage } from "@/lib/api";
import { historySelection } from "@/lib/wearer-selection";
import { errorMessage } from "@/lib/recommendation-messages";
import { sessionOwner } from "@/lib/recommendation-session";

const PAGE_SIZE = 12;

function History() {
  const query = useSearchParams().toString();
  const [input,setInput] = useState("");
  const [term,setTerm] = useState("");
  const [refresh,setRefresh] = useState(0);
  const scope=JSON.stringify([term,query,refresh]);
  const [book,setBook] = useState<{scope:string;pages:ChatPage[];index:number}>();
  const [failure,setFailure] = useState<{scope:string;message:string}>();
  const [fetching,setFetching] = useState<string>();
  const pages=book?.scope===scope?book.pages:[],index=book?.scope===scope?book.index:0;
  const current=pages[index],error=failure?.scope===scope?failure.message:"";
  const loading=(!current&&!error)||fetching===scope;
  const generation = useRef(0), pending = useRef(false);
  useEffect(() => {
    let active = true;
    const version = ++generation.current, owner = sessionOwner();
    pending.current=false;
    getChatHistory(term,undefined,historySelection()).then(value => {
      if(active && version===generation.current && sessionOwner()===owner)setBook({scope,pages:[value],index:0});
      else if(active && version===generation.current)setFailure({scope,message:"Your sign-in or selected wearer changed. Choose the wearer and reload history."});
    }).catch(cause => {if(active && version===generation.current && sessionOwner()===owner)setFailure({scope,message:errorMessage(cause)});});
    return ()=>{active=false;};
  },[term,scope]);
  async function next() {
    if(pending.current||!current?.next_cursor)return;
    if(pages[index+1]){setBook({scope,pages,index:index+1});return;}
    const version=generation.current,owner=sessionOwner();
    pending.current=true;setFetching(scope);setFailure(undefined);
    try {
      const value=await getChatHistory(term,current.next_cursor,historySelection());
      if(version===generation.current && sessionOwner()===owner){
        if(!value.items.length){setRefresh(n=>n+1);return;}
        setBook({scope,pages:[...pages,value],index:index+1});
      }
    }catch(cause){if(version===generation.current && sessionOwner()===owner)setFailure({scope,message:errorMessage(cause)});}
    finally{if(version===generation.current){pending.current=false;setFetching(undefined);}}
  }
  const totalPages=current ? Math.max(1,Math.ceil(current.total/PAGE_SIZE)) : 1;
  return <div className="aura-workflow space-y-6">
    <header><p className="text-xs font-semibold tracking-wide text-[#6d335b]">AURA · Your outfits</p><h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">Recommendation history</h1><p className="mt-3 text-sm leading-relaxed text-slate-500">Revisit your outfits and the questions behind them. Saved results stay unchanged.</p></header>
    {current?.retention?.enabled&&<p className="text-sm text-slate-500">Your latest {current.retention.maximum} completed recommendation conversations are kept. Older history is automatically removed.</p>}
    <form onSubmit={event=>{event.preventDefault();if(input!==term)setTerm(input);else setRefresh(n=>n+1);}} className="flex flex-wrap items-end gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5">
      <label className="min-w-0 flex-1 text-sm font-semibold text-slate-700">Search your requests<input value={input} onChange={event=>setInput(event.target.value)} maxLength={500} placeholder="Find an occasion, colour or outfit…" className="mt-2 min-h-11 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 text-sm font-normal focus:border-[#6d335b] focus:outline-none"/></label>
      <button className="aura-button-primary" type="submit"><Search size={16} aria-hidden="true"/>Search</button>
    </form>
    {error && <div role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800"><p>{error}</p><button type="button" onClick={()=>setRefresh(n=>n+1)} className="mt-2 min-h-11 font-semibold underline">Reload history</button></div>}
    {!current&&loading&&<p role="status" className="text-sm text-slate-500">Loading your outfits…</p>}
    {current&&<>
      <div role="status" className="flex flex-wrap justify-between gap-2 text-sm text-slate-500"><span>{current.total} saved interaction{current.total===1?"":"s"}{term?` matching “${term}”`:""}</span>{current.items.length>0&&<span>{index*PAGE_SIZE+1}–{index*PAGE_SIZE+current.items.length} of {current.total}</span>}</div>
      {!current.items.length ? <div className="rounded-3xl border border-slate-200 bg-white p-8 text-center"><Shirt className="mx-auto text-[#6d335b]" size={30} aria-hidden="true"/><h2 className="mt-3 font-semibold">{term?"No matching requests":"No saved recommendations yet"}</h2><p className="mt-2 text-sm text-slate-500">{term?"Try a different search.":"Your completed Outfit Assistant recommendations will appear here."}</p></div> :
        <div className="grid gap-5 md:grid-cols-2" aria-label="Saved recommendations">{current.items.map(chat=><Link key={chat.chat_id} prefetch={false} href={`/history/${encodeURIComponent(chat.chat_id)}?${new URLSearchParams(historySelection())}`} className="group min-w-0 overflow-hidden rounded-3xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-[#6d335b]/40 hover:shadow-md focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#6d335b]">
          <div className="mb-4 grid grid-cols-3 gap-2" aria-label="Garment previews">{chat.previews?.some(p=>p.preferred_media_id) ? chat.previews.slice(0,3).map(p=><div key={p.garment_id} className="aspect-square overflow-hidden rounded-2xl bg-slate-50">{p.preferred_media_id?<ProtectedImage mediaId={p.preferred_media_id} alt={p.name||p.category?.replaceAll("_"," ")||"Saved garment"} retryable={false} className="h-full w-full object-contain p-2"/>:<div className="flex h-full items-center justify-center text-slate-300"><Shirt size={30} aria-hidden="true"/></div>}</div>):<div className="col-span-3 flex h-32 items-center justify-center gap-3 rounded-2xl bg-[#f8f4f7] text-sm text-slate-500"><Shirt size={28} aria-hidden="true"/>No preview available</div>}</div>
          <p className="text-xs text-slate-500">{new Date(chat.created_at).toLocaleString(undefined,{dateStyle:"medium",timeStyle:"short"})}</p><h2 className="mt-2 line-clamp-2 break-words text-base font-semibold leading-relaxed text-slate-800">{chat.request_text}</h2><p className="mt-4 flex items-center gap-1 text-sm font-semibold text-[#6d335b]">View outfit<ChevronRight size={16} className="transition group-hover:translate-x-1" aria-hidden="true"/></p>
        </Link>)}</div>}
      {current.total>PAGE_SIZE&&<nav aria-label="History pages" className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-5"><button className="aura-button-secondary" disabled={loading||index===0} onClick={()=>{setFailure(undefined);setBook({scope,pages,index:index-1});}}><ArrowLeft size={16} aria-hidden="true"/>Previous</button><p role="status" className="text-sm text-slate-500">Page {index+1} of {totalPages}{loading?" · Loading…":""}</p><button className="aura-button-secondary" disabled={loading||!current.next_cursor} onClick={()=>void next()}>Next<ArrowRight size={16} aria-hidden="true"/></button></nav>}
    </>}
  </div>;
}

export default function RecommendationHistoryPage(){return <Layout><AssistantNavigation/><Suspense fallback={<p role="status">Loading your outfits…</p>}><History/></Suspense></Layout>;}
