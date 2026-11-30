"use client";
import {createContext,useContext} from "react";
import { ApiError, getAccessToken } from "./api";
import type { Fact } from "./outfit-review";

export type PilotGarment = {id:string;category:string;role:string;colours:Fact;pattern:Fact;style:Fact;sleeve_length?:Fact;sleeve_state?:Fact};
export type PilotLayer = {over:string;under:string;wearer_confirmed:boolean};
export type ExtractionDecision = "keep"|"wrong_person"|"false_detection"|"duplicate"|"removed_by_user";
export type ExtractionReference = {request_id:string;capture_sha256:string;reviewed:boolean;garment_reviews:{id:string;decision:ExtractionDecision}[]};
export type ClothesExtraction = {version:string;state:"checking_resources"|"extracting"|"review_needed"|"failed";
  editable_suggestions?:{version:string;policy_sha256:string;rows:{garment_id:string;palette:{hex:string;percentage:number;suggested_family:string|null;alternatives?:string[];reason?:string;confirmed:false;mapping_version:string}[]}[]};
  binding:{photo_id:string;request_id:string};capture_sha256?:string;error?:{message:string;reason?:string};
  proposals?:{garments:PilotGarment[];overlaps:{first:string;second:string;pixels:number}[];
    supporting:{source_item_id:string;detector_class:string;mask_sha256?:string;source_pixel_palette:{palette:{hex:string;percentage:number}[]}|null;extracted_palette?:{palette:{hex:string;percentage:number}[]};unmapped_attributes?:Record<string,unknown>}[]}};
export type PilotProposals = {version?:string;usable:boolean;garments:(PilotGarment&{source_item_id:string;person_id:string;region:unknown;category_alternatives:string[];category_candidates?:string[];category_review_required?:boolean;visibility:string;unit:string})[];layers:(PilotLayer&{ai_state:string})[];issues:string[];footwear_visibility:string;confirmed:false;note:string};
export type PilotAnalysis = {version:string;state:"analyzing"|"completed"|"failed";binding:{photo_id:string;request_id:string;original_sha256:string;pixels_sha256:string;stored_png_sha256:string};observation_sha256?:string;
  proposals?:PilotProposals;proposal_view?:PilotProposals;
  observation?:unknown;error?:{code:string;message:string;reason?:string}};
export function analysisProposals(value:PilotAnalysis|null){return value?.proposal_view?.version==="quick-photo-partial-proposals-e16b-0.1.0"?value.proposal_view:value?.proposals;}
export type PilotStatus = {examples:number;enrolled_reviewer_declarations:number;part_a_submissions:number;part_b_submissions:number;released_outputs:number;human_validation_passed:false;data_collection_complete:boolean;missing_inputs:Record<string,number>;reviewers:{reviewer_id:string;person_ref:string}[];cases:string[]};
export type QuickFeedback = {version:string;human_validated:false;sections:{id:string;title:string;status:string;text:string;evidence_ids:string[];garment_ids:string[]}[];limitations:string[];source_references:Record<string,unknown>};
export type OccasionChoice = {intended_style:string|null;requirements_state:"none_known"|"code_only"|"unresolved";dress_code:"casual"|"smart_casual"|"formal"|null;confirmed:boolean};
export type AppearanceDimension = {dimension:string;state:"positive"|"mixed"|"tension"|"unresolved";text:string;optional?:boolean;display?:boolean;evidence_refs:string[];garment_ids:string[]};
export type OccasionFeedback = {version:string;presentation:{summary:string;explanation:string;improvement:string;uncertainties:string[];colour_note:string|null;appearance_only:true;synthetic:boolean};assessment:{synthetic:boolean;inventory:PilotGarment[];inventory_sha256:string;e6:QuickFeedback;[key:string]:unknown};review_assessment?:{appearance_evaluation?:{version:string;dimensions:AppearanceDimension[];clarifications?:{text:string}[]}}};
export type OccasionDemo = {label:string;inventory:{id:string;category:string;primary_colour:string;style:string}[];scenarios:{id:string;goal:string;occasion:string;known_requirements:string}[]};
export type Preview = {mode:"quick";exposure:string;human_validation_credit:0;feedback?:QuickFeedback;occasion_feedback?:OccasionFeedback;baseline:{text:string;renderer:string};candidate:{text:string;confirmed_facts:Record<string,{garment_ids:string[];value:string[]}>;unconfirmed_details:Record<string,{garment_ids:string[];state:string;value:string[]}>;wearer_declared_layers:PilotLayer[];interpretations:{criterion_id:string;status:string;explanation:string;missing_information:unknown[]}[];policy_verification:string;known_requirements:string[]}};
export type Intake = {example_id:string;photo_id:string;actual_goal_text:string;occasion_text:string|null;known_requirements:string[];garments:PilotGarment[];layers:PilotLayer[]};
const base = process.env.NEXT_PUBLIC_API_URL ?? "/api/v1";
export async function pilotRequest<T>(path:string,init:RequestInit={},namespace="/outfit-review-pilot"):Promise<T> {
  const token=getAccessToken();if(!token)throw new ApiError("Sign in to use this private local pilot.",401);
  const headers=new Headers(init.headers);headers.set("Authorization",`Bearer ${token}`);
  let response:Response;
  try{response=await fetch(`${base}${namespace}${path}`,{...init,headers,cache:"no-store"});}
  catch(error){if(init.signal?.aborted)throw error;throw new ApiError("Could not connect to the wardrobe service.",0);}
  if(!response.ok){const body=await response.json().catch(()=>null);throw new ApiError(typeof body?.detail==="string"?body.detail:typeof body?.detail?.message==="string"?body.detail.message:response.status>=500?"The wardrobe service is unavailable.":"Input could not be saved. Check all required fields and use supported attribute values.",response.status);}
  try{return await response.json();}catch{throw new ApiError("The backend returned an unreadable response.",502);}
}
export async function pilotPhoto(id:string,signal:AbortSignal) {
  return pilotMedia(`/photos/${encodeURIComponent(id)}`,signal);
}
export async function pilotMedia(path:string,signal:AbortSignal,namespace="/outfit-review-pilot") {
  const token=getAccessToken();if(!token)throw new Error("Sign in to view the private photo.");
  const response=await fetch(`${base}${namespace}${path}`,{headers:{Authorization:`Bearer ${token}`},cache:"no-store",signal});
  if(!response.ok)throw new Error("Private photograph unavailable.");return response.blob();
}
export const pilotJSON=(body:unknown):RequestInit=>({method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
export const ReviewTransport=createContext<{namespace:string;onLease?:(seconds:number)=>void;expired?:boolean}>({namespace:"/outfit-review-pilot"});
export function useReviewTransport(){
  const context=useContext(ReviewTransport);
  return {expired:context.expired??false,
    request:async<T,>(path:string,init:RequestInit={})=>{
      let value:T;
      try{value=await pilotRequest<T>(path,init,context.namespace);}catch(error){if(error instanceof ApiError&&error.status===410)context.onLease?.(0);throw error;}
      const seconds=(value as {expires_in_seconds?:number}).expires_in_seconds;
      if(typeof seconds==="number")context.onLease?.(seconds);
      return value;
    },media:(path:string,signal:AbortSignal)=>pilotMedia(path,signal,context.namespace),
    photo:(id:string,signal:AbortSignal)=>pilotMedia(`/photos/${encodeURIComponent(id)}`,signal,context.namespace)};
}
export function newGarment(id:string):PilotGarment {return {id,category:"unknown",role:"unknown",colours:{state:"unknown",values:[]},pattern:{state:"unknown",values:[]},style:{state:"unknown",values:[]}};}
export function garmentName(g:PilotGarment) {return `${g.colours.state==="observed"?g.colours.values.join(" / ")+" ":""}${g.category==="unknown"?"garment (type unknown)":g.category.replaceAll("_"," ")} [${g.id}]`;}
