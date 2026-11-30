/** Tab-local user input, never a trusted confirmation or a cache of AI output. */
import {getAccessToken} from "./api";
import type {ExtractionReference,OccasionChoice,PilotGarment,PilotLayer} from "./outfit-review-pilot";

export type ReviewDraft={photo:string;goal:string;occasion:string;requirements:string;palette:string;style:string;
  garments:PilotGarment[];layers:PilotLayer[];extractionSource:ExtractionReference|null;occasionChoice:OccasionChoice;
  colourDifference:boolean;occasionUse:string;footwearOutside:boolean};
const prefix="smart_wardrobe_review_draft_v1:";
export async function draftKey(){
  const token=getAccessToken();if(!token)return null;
  const hash=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(token));
  return prefix+Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,"0")).join("");
}
export function saveDraft(key:string,value:ReviewDraft){
  const raw=JSON.stringify({version:1,...value});
  if(raw.length>128000)throw new Error("Draft too large for tab recovery");
  sessionStorage.setItem(key,raw);
}
export function loadDraft(key:string):ReviewDraft|null {
  const raw=sessionStorage.getItem(key);if(!raw||raw.length>128000)return null;
  const value=JSON.parse(raw);
  const text=(v:unknown,max=1600):v is string=>typeof v==="string"&&v.length<=max;
  const fact=(v:any)=>v&&["observed","unknown","uncertain"].includes(v.state)&&Array.isArray(v.values)&&v.values.length<=32&&v.values.every((s:unknown)=>text(s,200));
  if(value.version!==1||!text(value.photo,80)||!/^[a-zA-Z0-9_-]+$/.test(value.photo)||![value.goal,value.occasion].every(s=>text(s))||!text(value.requirements,3000)||!text(value.palette,40)||!text(value.style,40)
    ||!Array.isArray(value.garments)||value.garments.length>24||!value.garments.every((g:any)=>g&&text(g.id,64)&&text(g.category,30)&&text(g.role,30)&&[g.colours,g.pattern,g.style].every(fact)&&[g.sleeve_length,g.sleeve_state].every(v=>v===undefined||fact(v)))
    ||!Array.isArray(value.layers)||value.layers.length>24||!value.layers.every((l:any)=>l&&text(l.over,64)&&text(l.under,64))
    ||!value.occasionChoice||!["none_known","code_only","unresolved"].includes(value.occasionChoice.requirements_state))return null;
  const selected=value.extractionSource;
  const source=selected&&/^[a-f0-9]{32}$/.test(selected.request_id)&&/^[a-f0-9]{64}$/.test(selected.capture_sha256)&&Array.isArray(selected.garment_reviews)&&selected.garment_reviews.length<=24
    &&selected.garment_reviews.every((r:any)=>text(r?.id,64)&&["keep","wrong_person","false_detection","duplicate","removed_by_user"].includes(r.decision))?{...selected,reviewed:false}:null;
  return {photo:value.photo,goal:value.goal,occasion:value.occasion,requirements:value.requirements,palette:value.palette,style:value.style,
    garments:value.garments,layers:value.layers.map((l:PilotLayer)=>({...l,wearer_confirmed:false})),extractionSource:source,
    occasionChoice:{...value.occasionChoice,confirmed:false},colourDifference:value.colourDifference===true,occasionUse:text(value.occasionUse,40)?value.occasionUse:"unspecified",footwearOutside:value.footwearOutside===true};
}
