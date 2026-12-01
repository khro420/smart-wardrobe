"use client";
import {useEffect,useState,type ReactNode} from "react";
import {usePathname} from "next/navigation";
import {ApiError,clearAccessToken,getAccessToken,getProfile} from "@/lib/api";

// This controls presentation only. Every backend request still authenticates
// its bearer, owner and wearer; local token presence never grants access.
export default function SessionGate({children}:{children:ReactNode}){
  const pathname=usePathname();
  const [state,setState]=useState<{path:string;token:string|null;ready:boolean;error?:string}>();
  const [retry,setRetry]=useState(0);
  useEffect(()=>{
    let active=true,checking=false,redirecting=false,timer:ReturnType<typeof setTimeout>|undefined;
    const redirect=(path:string)=>{
      if(redirecting)return;
      redirecting=true;
      // Auth boundaries must also work before Next's navigation queue is ready
      // and must discard any cached protected page. Never append user input.
      window.location.replace(path);
    };
    const expired=()=>{
      if(!active)return;
      setState({path:pathname,token:null,ready:pathname==="/auth"});
      if(pathname!=="/auth")redirect("/auth");
    };
    const verify=async()=>{
      if(checking||!active)return;
      const token=getAccessToken();
      if(!token){expired();return;}
      checking=true;
      try{
        await getProfile();
        if(!active||getAccessToken()!==token)return;
        if(pathname==="/auth"){redirect("/");return;}
        setState({path:pathname,token,ready:true});
        // Server verification is authoritative. This timer merely prompts a
        // fresh server check at the bearer expiry while an idle page is open.
        const parts=token.split('.'),seconds=Number(parts[0]==='v2'?parts[2]:parts[1]);
        if(Number.isFinite(seconds)&&seconds>0){
          clearTimeout(timer);timer=setTimeout(()=>void verify(),Math.min(2**31-1,Math.max(100,seconds*1000-Date.now()+100)));
        }
      }catch(error){
        if(!active||getAccessToken()!==token){if(active&&!getAccessToken())expired();return;}
        if(error instanceof ApiError&&error.status===401){clearAccessToken();expired();}
        else setState({path:pathname,token,ready:false,error:"Could not verify your session. Check the connection and try again."});
      }finally{checking=false;}
    };
    const resume=()=>{if(document.visibilityState==='visible')void verify();};
    window.addEventListener('smart-wardrobe-session-expired',expired);
    window.addEventListener('focus',resume);window.addEventListener('pageshow',resume);
    document.addEventListener('visibilitychange',resume);
    void verify();
    return ()=>{active=false;clearTimeout(timer);window.removeEventListener('smart-wardrobe-session-expired',expired);window.removeEventListener('focus',resume);window.removeEventListener('pageshow',resume);document.removeEventListener('visibilitychange',resume);};
  },[pathname,retry]);
  if(state?.path===pathname&&state.ready)return children;
  return <main className="flex min-h-screen items-center justify-center bg-[#f8f7f4] p-6 text-sm text-slate-600">{state?.path===pathname&&state.error?<div role="alert" className="rounded-2xl border border-slate-200 bg-white p-6"><p>{state.error}</p><button className="aura-button-primary mt-4" onClick={()=>setRetry(n=>n+1)}>Try again</button></div>:<p role="status">Checking your session…</p>}</main>;
}
