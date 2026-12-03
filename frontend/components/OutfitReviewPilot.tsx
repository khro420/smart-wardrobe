"use client";

import { useCallback,useEffect, useRef, useState } from "react";
import { CATEGORIES, FACTS, ROLES, pretty } from "@/lib/outfit-review";
import type { Fact } from "@/lib/outfit-review";
import { analysisProposals, garmentName, newGarment, pilotJSON, useReviewTransport } from "@/lib/outfit-review-pilot";
import type { Intake, PilotGarment, PilotLayer, PilotStatus, Preview } from "@/lib/outfit-review-pilot";
import type { OccasionChoice } from "@/lib/outfit-review-pilot";
import { emptyOccasionChoice, OccasionAssessment, OccasionControls, SyntheticOccasionDemo } from "@/components/PilotOccasionReview";
import PilotPhotoAnalysis from "@/components/PilotPhotoAnalysis";
import PilotClothesExtraction from "@/components/PilotClothesExtraction";
import ReviewGarmentCard from "@/components/ReviewGarmentCard";
import type {ClothesExtraction,ExtractionReference} from "@/lib/outfit-review-pilot";
import type { PilotAnalysis } from "@/lib/outfit-review-pilot";
import {applicableAttribute} from "@/lib/review-attribute-applicability";
import {reviewerCapabilitiesMatch} from "@/lib/occasion-feedback-copy";
import {draftKey,loadDraft,saveDraft} from "@/lib/outfit-review-draft";

const panel="rounded-3xl border border-slate-200 bg-white p-5 space-y-4 sm:p-7";
const input="w-full rounded-xl border border-slate-200 bg-[#fcfbfa] p-3 text-sm leading-relaxed text-slate-900";
const button="aura-button-primary";
const cases=["REAL-DEV-01","REAL-DEV-02","REAL-DEV-03","REAL-DEV-04"];
type Fields=Record<string,string>;
function Check({label,checked,onChange}:{label:string;checked:boolean;onChange:(v:boolean)=>void}) {return <label className="flex items-start gap-2"><input type="checkbox" checked={checked} onChange={e=>onChange(e.target.checked)}/><span>{label}</span></label>;}
function Select({label,value,options,onChange,optionLabels}:{label:string;value:string;options:string[];onChange:(v:string)=>void;optionLabels?:Record<string,string>}) {return <label className="block">{label}<select aria-label={label} className={input} value={value} onChange={e=>onChange(e.target.value)}><option value="">Choose…</option>{options.map(v=><option key={v} value={v}>{optionLabels?.[v]??pretty(v)}</option>)}</select></label>;}
function Text({label,value,onChange,max=1600}:{label:string;value:string;onChange:(v:string)=>void;max?:number}) {return <label className="block">{label}<textarea aria-label={label} className={input} rows={2} maxLength={max} value={value} onChange={e=>onChange(e.target.value)}/></label>;}
function Photo({id}:{id:string}) {
  const {photo:pilotPhoto}=useReviewTransport();
  const [loaded,setLoaded]=useState<{id:string;url:string;error:string}|null>(null);
  useEffect(()=>{const controller=new AbortController();let object="";
    pilotPhoto(id,controller.signal).then(blob=>{if(!controller.signal.aborted){object=URL.createObjectURL(blob);setLoaded({id,url:object,error:""});}}).catch(e=>{if(!controller.signal.aborted)setLoaded({id,url:"",error:e.message});});
    return ()=>{controller.abort();if(object)URL.revokeObjectURL(object);};},[id]);
  const url=loaded?.id===id?loaded.url:"",error=loaded?.id===id?loaded.error:"";
  // Private bearer-protected blob; never send a token in an image URL.
  // eslint-disable-next-line @next/next/no-img-element
  return url?<img src={url} alt="Your private outfit reference" className="max-h-96 max-w-full rounded"/>:<p>{error||"Loading private photograph…"}</p>;
}
function Attribute({field,fact,onChange,proposed=false}:{field:string;fact:Fact;onChange:(v:Fact)=>void;proposed?:boolean}) {
  const [draft,setDraft]=useState(fact.values.join(", "));
  return <div className="space-y-2"><Select label={`${pretty(field)} certainty`} value={fact.state} options={["unknown","observed","uncertain"]} onChange={state=>{if(state==="unknown")setDraft("");onChange({state:state as Fact["state"],values:state==="unknown"?[]:fact.values});}}/>
    {fact.state!=="unknown"&&<label className="block">{pretty(field)} values (comma-separated)<input className={input} value={draft} onChange={e=>{setDraft(e.target.value);onChange({...fact,values:e.target.value.split(",").map(s=>s.trim()).filter(Boolean)});}}/><small>Supported: {FACTS[field].join(", ")}. {proposed?"AI-proposed details still need your explicit review; observed is the proposed value state, not confirmation.":"Observed means manually confirmed; uncertain values are only possibilities."}</small></label>}</div>;
}

export default function OutfitReviewPilot({active=false,showHeading=true}:{active?:boolean;showHeading?:boolean}={}) {
  const {request:pilotRequest,expired}=useReviewTransport();
  const [requestReady,setRequestReady]=useState(false);
  const [requestVersion,setRequestVersion]=useState("outfit-review-request-1.0.0");
  const [modern,setModern]=useState(false),[extractionResult,setExtractionResult]=useState<ClothesExtraction|null>(null);
  const extractionLoaded=useCallback((value:ClothesExtraction)=>setExtractionResult(value),[]);
  const [occasionReady,setOccasionReady]=useState(false),[inputSource,setInputSource]=useState("real"),[withOccasion,setWithOccasion]=useState(active);
  const [occasionChoice,setOccasionChoice]=useState<OccasionChoice>({...emptyOccasionChoice});
  const [enabled,setEnabled]=useState<boolean|null>(null),[busy,setBusy]=useState(""),[error,setError]=useState(""),[notice,setNotice]=useState("");
  const [errorTarget,setErrorTarget]=useState<"global"|"review">("global");
  const submissionFeedback=useRef<HTMLDivElement>(null);
  useEffect(()=>{if(active&&errorTarget==="review"&&(busy||error))submissionFeedback.current?.scrollIntoView({block:"nearest"});},[active,errorTarget,busy,error]);
  const [quickVersion,setQuickVersion]=useState(""),[colourDifference,setColourDifference]=useState(false),[occasionUse,setOccasionUse]=useState("unspecified"),[footwearOutside,setFootwearOutside]=useState(false);
  const e5Ready=["quick-outfit-relationships-e5-0.1.0","quick-outfit-relationships-e6-0.1.0"].includes(quickVersion);
  const pending=useRef(false),nextId=useRef(2);
  const [permission,setPermission]=useState(false),[file,setFile]=useState<File|null>(null),[photo,setPhoto]=useState("");
  const [analysisReady,setAnalysisReady]=useState(false),[analysisEnabled,setAnalysisEnabled]=useState(false),[analysisResult,setAnalysisResult]=useState<PilotAnalysis|null>(null),[draftEdited,setDraftEdited]=useState(false);
  const [categoryReviews,setCategoryReviews]=useState<Record<string,string>>({});
  const [extractionEnabled,setExtractionEnabled]=useState(false),[extractionReady,setExtractionReady]=useState(false);
  const [desktopAdmission,setDesktopAdmission]=useState(false);
  const [cancelExtraction,setCancelExtraction]=useState<(()=>Promise<void>)|null>(null);
  const cancelReady=useCallback((fn:(()=>Promise<void>)|null)=>setCancelExtraction(()=>fn),[]);
  const [extractionSource,setExtractionSource]=useState<ExtractionReference|null>(null);
  const [goal,setGoal]=useState(""),[occasion,setOccasion]=useState(""),[requirements,setRequirements]=useState("");
  const [palette,setPalette]=useState("not_requested"),[style,setStyle]=useState("not_requested");
  const [garments,setGarments]=useState<PilotGarment[]>([newGarment("g1")]),[layers,setLayers]=useState<PilotLayer[]>([]);
  const [manual,setManual]=useState(false),[annotated,setAnnotated]=useState(false),[real,setReal]=useState(false),[unexposed,setUnexposed]=useState(false);
  const [mode,setMode]=useState("quick"),[caseId,setCaseId]=useState(cases[0]);
  const [preview,setPreview]=useState<Preview|null>(null),[status,setStatus]=useState<PilotStatus|null>(null);
  const [reviewerId,setReviewerId]=useState(""),[person,setPerson]=useState(""),[source,setSource]=useState(""),[consent,setConsent]=useState(false);
  const [wearerReviewer,setWearerReviewer]=useState(false);
  const [selectedReviewer,setSelectedReviewer]=useState(""),[phase,setPhase]=useState("A"),[fields,setFields]=useState<Fields>({});
  const [authorship,setAuthorship]=useState(""),[actual,setActual]=useState(false),[exposureDeclaration,setExposureDeclaration]=useState(false);
  const [packet,setPacket]=useState(""),[intake,setIntake]=useState<Intake|null>(null);
  const [cacheReady,setCacheReady]=useState(!active),[recoveryNote,setRecoveryNote]=useState("");
  const cacheKey=useRef<string|null>(null);
  useEffect(()=>{if(!active)return;let live=true;
    (async()=>{try{const key=await draftKey();if(!live)return;cacheKey.current=key;const value=key?loadDraft(key):null;
      if(value){setPhoto(value.photo);setGoal(value.goal);setOccasion(value.occasion);setRequirements(value.requirements);setPalette(value.palette);setStyle(value.style);
        setGarments(value.garments);setLayers(value.layers);setExtractionSource(value.extractionSource);setOccasionChoice(value.occasionChoice);
        setColourDifference(value.colourDifference);setOccasionUse(value.occasionUse);setFootwearOutside(value.footwearOutside);setDraftEdited(true);
        nextId.current=1+Math.max(1,...value.garments.map(g=>/^g\d+$/.test(g.id)?Number(g.id.slice(1)):0));
        setRecoveryNote("Recovered this tab's photo reference and garment draft. Saved extraction status is checked without inference. Confirm the inventory, layers and occasion again before evaluation.");}
    }catch{if(live)setRecoveryNote("Tab recovery is unavailable in this browser. Keep this page open to preserve your draft.");}
    finally{if(live)setCacheReady(true);}})();return()=>{live=false;};},[active]);
  useEffect(()=>{if(!active||!cacheReady||!cacheKey.current||!photo)return;
    try{saveDraft(cacheKey.current,{photo,goal,occasion,requirements,palette,style,garments,layers,extractionSource,occasionChoice,colourDifference,occasionUse,footwearOutside});}
    catch{setRecoveryNote("The draft could not be saved for tab recovery. Keep this page open; current edits are still here.");}
  },[active,cacheReady,photo,goal,occasion,requirements,palette,style,garments,layers,extractionSource,occasionChoice,colourDifference,occasionUse,footwearOutside]);
  useEffect(()=>{let live=true;pilotRequest<{enabled:boolean;request_interpretation_version?:string;request_feedback_version?:string;quick_feedback_version?:string;occasion_feedback_version?:string;analysis_version?:string;analysis_enabled?:boolean;student1_extraction_version?:string;student1_extraction_enabled?:boolean;extraction_admission_profile?:string}>("/capabilities").then(v=>{if(live){setEnabled(v.enabled);setModern(active&&["active-review-request-feedback-1.1.0","active-review-request-feedback-1.2.0","active-review-request-feedback-1.3.0","active-review-request-feedback-1.4.0","active-review-request-feedback-1.4.1","active-review-request-feedback-1.4.2","active-review-request-feedback-1.4.3","active-review-request-feedback-1.4.4","active-review-request-feedback-1.4.5","active-review-request-feedback-1.4.6","active-review-request-feedback-1.4.7","active-review-request-feedback-1.4.8","active-review-request-feedback-1.4.9","active-review-request-feedback-1.4.10","active-review-request-feedback-1.5.0","active-review-request-feedback-1.5.1","active-review-request-feedback-1.5.2","active-review-request-feedback-1.6.0","active-review-request-feedback-1.6.1","active-review-request-feedback-1.6.2"].includes(v.request_feedback_version??""));const current=(v.request_interpretation_version==="outfit-review-request-1.1.0"&&v.request_feedback_version==="active-review-request-feedback-1.3.0")||(v.request_interpretation_version==="outfit-review-request-1.2.0"&&v.request_feedback_version==="active-review-request-feedback-1.4.0")||(v.request_interpretation_version==="outfit-review-request-1.2.1"&&v.request_feedback_version==="active-review-request-feedback-1.4.1")||(v.request_interpretation_version==="outfit-review-request-1.2.2"&&v.request_feedback_version==="active-review-request-feedback-1.4.2")||(v.request_interpretation_version==="outfit-review-request-1.2.3"&&v.request_feedback_version==="active-review-request-feedback-1.4.3")||(v.request_interpretation_version==="outfit-review-request-1.2.4"&&v.request_feedback_version==="active-review-request-feedback-1.4.4")||(v.request_interpretation_version==="outfit-review-request-1.2.5"&&v.request_feedback_version==="active-review-request-feedback-1.4.5")||(v.request_interpretation_version==="outfit-review-request-1.2.6"&&v.request_feedback_version==="active-review-request-feedback-1.4.6")||(v.request_interpretation_version==="outfit-review-request-1.2.7"&&v.request_feedback_version==="active-review-request-feedback-1.4.7")||(v.request_interpretation_version==="outfit-review-request-1.2.8"&&v.request_feedback_version==="active-review-request-feedback-1.4.8")||(v.request_interpretation_version==="outfit-review-request-1.2.9"&&v.request_feedback_version==="active-review-request-feedback-1.4.9")||(v.request_interpretation_version==="outfit-review-request-1.2.10"&&v.request_feedback_version==="active-review-request-feedback-1.4.10")||(v.request_interpretation_version==="outfit-review-request-1.3.0"&&v.request_feedback_version==="active-review-request-feedback-1.5.0")||(v.request_interpretation_version==="outfit-review-request-1.3.1"&&v.request_feedback_version==="active-review-request-feedback-1.5.1")||(v.request_interpretation_version==="outfit-review-request-1.3.2"&&v.request_feedback_version==="active-review-request-feedback-1.5.2")||(v.request_interpretation_version==="outfit-review-request-1.4.0"&&["active-review-request-feedback-1.6.0","active-review-request-feedback-1.6.1","active-review-request-feedback-1.6.2"].includes(v.request_feedback_version??""));const legacy=v.request_interpretation_version==="outfit-review-request-1.0.0";setRequestReady(active&&(current||legacy));if(current||legacy)setRequestVersion(v.request_interpretation_version!);if(active&&v.request_interpretation_version&&!current&&!legacy){setEnabled(false);setError("The reviewer request and assessment versions do not match this frontend. Refresh or restore the verified backend profile before submitting.");}setQuickVersion(v.quick_feedback_version??"");setOccasionReady(v.occasion_feedback_version==="interactive-occasion-pilot-e14b-0.1.0");setAnalysisReady(v.analysis_version==="quick-photo-analysis-e16a-0.1.0");setAnalysisEnabled(v.analysis_enabled===true);setExtractionReady(v.student1_extraction_version==="quick-student1-extraction-e17b-0.1.0");setExtractionEnabled(v.student1_extraction_enabled===true);setDesktopAdmission(v.extraction_admission_profile==="monitored_desktop_v1");}}).catch(e=>{if(live){setEnabled(false);setError(e.message);}});return()=>{live=false;};},[]);
  async function action(label:string,fn:()=>Promise<void>,review=false){if(pending.current)return;pending.current=true;setErrorTarget(review?"review":"global");setBusy(label);setError("");setNotice("");try{await fn();}catch(e){setError(e instanceof Error?e.message:"The action failed. Your input is preserved.");}finally{pending.current=false;setBusy("");}}
  function edit(){setManual(false);setAnnotated(false);setPreview(null);setOccasionChoice(old=>({...old,confirmed:false}));}
  function updateGarment(index:number,value:PilotGarment){edit();setDraftEdited(true);if(garments[index]?.category!==value.category)setCategoryReviews(old=>{const next={...old};delete next[value.id];return next;});setGarments(old=>old.map((g,i)=>i===index?value:g));}
  function resetPhoto(){if(active&&cacheKey.current){try{sessionStorage.removeItem(cacheKey.current);}catch{}}setPhoto("");setExtractionResult(null);setExtractionSource(null);setAnalysisResult(null);setCategoryReviews({});setGarments([newGarment("g1")]);setLayers([]);setDraftEdited(false);setReal(false);nextId.current=2;edit();}
  function useAnalysis(value:PilotAnalysis,importDraft:boolean){
    if(value.binding.photo_id!==photo)return;
    if(extractionSource&&!importDraft)return; // Refreshing another source never replaces the selected source.
    if(importDraft)setExtractionSource(null);
    setAnalysisResult(value);setCategoryReviews({});edit();
    const proposed=analysisProposals(value);
    if(importDraft&&proposed?.usable){setGarments(proposed.garments.map(g=>({id:g.id,category:g.category,role:g.role,colours:g.colours,pattern:g.pattern,style:g.style})));setLayers(proposed.layers.map(l=>({over:l.over,under:l.under,wearer_confirmed:false})));setDraftEdited(false);}
  }
  function useExtraction(value:ClothesExtraction,reference:ExtractionReference){
    if(value.binding.photo_id!==photo||value.state!=="review_needed"||!value.proposals)return;
    const kept=new Set(reference.garment_reviews.filter(r=>r.decision==="keep").map(r=>r.id));
    const selected=value.proposals.garments.filter(g=>kept.has(g.id));
    setGarments(selected.length?selected.map(g=>({id:g.id,category:g.category,role:g.role,colours:modern&&value.editable_suggestions?(()=>{const names=[...new Set(value.editable_suggestions!.rows.find(r=>r.garment_id===g.id)?.palette.map(p=>p.suggested_family).filter((v):v is string=>!!v)??[])];return names.length&&names.length<=4?{state:"observed" as const,values:names}:g.colours;})():g.colours,pattern:g.pattern,style:g.style,...(g.sleeve_length?{sleeve_length:g.sleeve_length}:{}),...(g.sleeve_state?{sleeve_state:g.sleeve_state}:{})})): [newGarment("g"+nextId.current++)]);
    setLayers([]);setExtractionResult(value);setAnalysisResult(null);setCategoryReviews({});setExtractionSource(reference);setDraftEdited(true);edit();
  }
  function reviewField(key:string){return fields[key]??"";}
  function chooseField(key:string,value:string){setFields(old=>({...old,[key]:value}));}
  const judged=(key:string)=>({judgment:reviewField(key),reason:reviewField(key+"_reason")});
  function answers(){return phase==="A"?{
    facts:{source_binding:reviewField("source_binding"),visual_facts:reviewField("visual_facts"),reason:reviewField("facts_reason")},
    palette:judged("palette"),style:judged("style"),context:judged("context"),preference:judged("preference"),change:judged("change"),missing_evidence:reviewField("missing"),factual_issues:issues()
  }:{more_useful:reviewField("more_useful"),...Object.fromEntries(["support","clarity","specificity","repetition"].map(k=>[k,{X:reviewField(k+"_X"),Y:reviewField(k+"_Y")} ])),suggestion_assessment:reviewField("suggestion_assessment"),reason:reviewField("b_reason"),factual_issues:issues()};}
  function issues(){return reviewField("issue_reason").trim()?[{kind:reviewField("issue_kind"),garment_id:reviewField("issue_garment")||null,reason:reviewField("issue_reason")}]:[];}
  const selectReview=(key:string,label:string,options:string[])=><Select key={key} label={label} value={reviewField(key)} options={options} onChange={v=>chooseField(key,v)}/>;
  const textReview=(key:string,label:string)=><Text key={key} label={label} value={reviewField(key)} onChange={v=>chooseField(key,v)}/>;
  function resetSubmission(){setFields({});setActual(false);setAuthorship("");setExposureDeclaration(false);setPacket("");}
  const proposed=analysisProposals(analysisResult);
  const uncertainTypes=garments.filter(g=>proposed?.usable&&proposed.garments.some(p=>p.id===g.id&&p.category_review_required));
  const typesReviewed=uncertainTypes.every(g=>categoryReviews[g.id]===g.category);
  const sourceReference=analysisResult?.state==="completed"?{request_id:analysisResult.binding.request_id,observation_sha256:analysisResult.observation_sha256,reviewed:manual,
    ...(proposed?.version?{projection_version:proposed.version,category_reviews:uncertainTypes.map(g=>({id:g.id,category:g.category}))}:{})}:null;
  const inapplicable=active&&requestReady&&garments.some(g=>(["sleeve_length","sleeve_state"] as const).some(field=>applicableAttribute(field,g.role)===false&&g[field]&&g[field]!.state!=="unknown"));
  const retainedMasks=(extractionResult?.proposals?.supporting??[]).filter(row=>garments.some(g=>g.id===row.source_item_id)).map(row=>row.mask_sha256).filter(Boolean);
  const duplicatedMask=new Set(retainedMasks).size!==retainedMasks.length;
  const questionOnly=active&&requestVersion==="outfit-review-request-1.4.0";
  // Hidden annotations from an older tab draft cannot influence a new question.
  const assessmentOccasion=questionOnly?"":occasion;
  const assessmentRequirements=questionOnly?"":requirements;
  const assessmentChoice=questionOnly?{...emptyOccasionChoice,confirmed:occasionChoice.confirmed}:occasionChoice;
  const canEvaluate=!duplicatedMask&&!inapplicable&&!expired&&photo&&goal.trim()&&garments.length&&manual&&annotated&&real&&(mode==="quick"||unexposed)&&(mode!=="quick"||typesReviewed)&&(mode!=="quick"||!withOccasion||(occasionChoice.confirmed&&(occasion.trim()||requestReady)));
  const extractionReference=extractionSource?{...extractionSource,reviewed:manual,garment_reviews:extractionSource.garment_reviews.map(r=>
    r.decision==="keep"&&!garments.some(g=>g.id===r.id)?{...r,decision:"removed_by_user" as const}:r)}:null;
  const advancedInputs=(
        <details open={!modern}><summary>Optional occasion and requirements</summary><div className="mt-3 space-y-3"><Text label="Intended occasion (Unknown if not known)" value={occasion} onChange={v=>{edit();setOccasion(v);setOccasionUse("unspecified");}}/>
        <Text label="Known requirements (one per line; leave blank if unknown)" value={requirements} max={3000} onChange={v=>{edit();setRequirements(v);if(requestReady)setOccasionChoice(old=>({...old,requirements_state:v.trim()?old.requirements_state==="code_only"?"code_only":"unresolved":"none_known",dress_code:v.trim()?old.dress_code:null,confirmed:false}));}}/>
        <p>{active?"Keep all requirements in your request. Unknown attributes and no particular appearance target are valid; a partial appearance observation does not establish compliance.":"No automatic goal interpretation. Select only the whole-outfit goals you actually expressed. Specific garment goals and other requirements remain unassessed; keep them in your full request."}</p>
        {requestReady&&<p>You can name the activity, desired look, colour/style question and clothing requirements in your full request. Leave the separate occasion blank if it is already included. Unsupported details will be shown for clarification.</p>}
        <details open={!requestReady}><summary>Optional colour and style goal choices</summary><Select label="My colour goal" value={palette} options={["not_requested","coordination","ambiguous","out_of_scope"]} onChange={v=>{edit();setPalette(v);if(v!=="coordination")setColourDifference(false);}}/>
        <Select label="My saved-style goal" value={style} options={["not_requested","continuity","intentional_contrast","ambiguous","out_of_scope"]} onChange={v=>{edit();setStyle(v);}}/></details>
        </div></details>
  );
  const requestControls=(
      <section className={panel}><h2 className="text-lg font-semibold">{modern?"3. What would you like to know?":"2. Your actual goal and occasion"}</h2>
        <Text label={modern?"What would you like to know about your outfit?":"My full outfit goal"} value={goal} max={600} onChange={v=>{edit();setGoal(v);}}/>
        {modern&&<p className="text-sm text-slate-500">For example: Does this outfit look suitable for playing volleyball? Include any look you want or clothing rule you were given.</p>}
        {active?(!questionOnly&&<details className="aura-disclosure"><summary>Advanced settings</summary><div className="mt-3 space-y-3">{advancedInputs}
          {mode==="quick"&&occasionReady&&withOccasion&&<details><summary>Optional appearance settings</summary><OccasionControls active languageAppearance={requestVersion==="outfit-review-request-1.4.0"} value={occasionChoice} onChange={v=>{if(!v.confirmed)edit();else setPreview(null);setOccasionChoice(v);}}/></details>}
        </div></details>):advancedInputs}
      </section>
  );
  return <div className={`mx-auto max-w-5xl space-y-6 text-sm leading-relaxed text-slate-700 ${active?"":"p-4 sm:p-6"}`}>
    <header hidden={active}><h1 className="text-2xl font-semibold">Experimental — Not Production Feedback</h1><p>Local Outfit Evaluation Pilot · Manually confirmed facts · CPU feedback · Optional GPU proposals · No fashion scores</p></header>
    {active&&showHeading&&<header><h1 className="text-2xl font-semibold">Outfit Review</h1><p>Upload a photo, check the suggested clothes, and ask your outfit question. You choose which visible details to accept.</p></header>}
    {expired&&<p role="alert">The temporary photo expired. Upload a new photo; your current text and saved feedback are preserved.</p>}
    {busy&&!(active&&errorTarget==="review")&&<p role="status" aria-live="polite" className="rounded-xl bg-[#f5eaf1] p-4 text-[#6d335b]">{busy}… Please wait. Do not resubmit.</p>}
    {cancelExtraction&&<button className={button} onClick={()=>void cancelExtraction()}>Cancel extraction</button>}
    {error&&!(active&&errorTarget==="review")&&<p role="alert" className="rounded bg-red-50 p-3">{error}</p>}{notice&&<p role="status">{notice}</p>}
    {recoveryNote&&<p role="status">{recoveryNote}</p>}
    {enabled===null?<p>Checking local access…</p>:!enabled?<section className={panel}><h2>{active?"Outfit review unavailable":"Local pilot unavailable"}</h2><p>{active?"Sign in, enable the existing Outfit Review feature, and load the updated backend. Your wardrobe is unchanged.":"Enable the separate local development pilot opt-in. See docs/AI_OUTFIT_REVIEW_LOCAL_PILOT.md."}</p></section>:<fieldset disabled={!!busy||!cacheReady} className="space-y-6 disabled:opacity-70">
      <section hidden={active} className={panel}><label className="block">Review source<select aria-label="Review source" className={input} value={inputSource} onChange={e=>{setInputSource(e.target.value);setError("");setNotice("");}}><option value="real">My real outfit</option><option value="demo" disabled={!occasionReady}>Synthetic occasion demonstration</option></select></label>{!occasionReady&&<p>The occasion-aware view needs the updated backend loaded. Original Quick Preview remains available; no service is restarted automatically.</p>}</section>
      {!active&&inputSource==="demo"?<SyntheticOccasionDemo/>:<>
      <section className={panel}><h2 className="text-lg font-semibold">1. Upload your real outfit photo</h2><p>Enter details manually or explicitly request clothes extraction after upload. Keep other people out of the photo unless they also gave permission.</p>
        <Check label={active?"I have permission to use this real photo for outfit review.":"I have permission to use this real photo for the experiment and show it to my chosen reviewers."} checked={permission} onChange={setPermission}/>
        <label className="block">JPEG or PNG (up to 10 MiB)<input className={input} type="file" accept="image/jpeg,image/png" onChange={e=>{resetPhoto();setFile(e.target.files?.[0]??null);}}/></label>
        <button className={button} disabled={!permission||!file} onClick={()=>action("Uploading private reference",async()=>{const body=new FormData();body.set("file",file!);body.set("permission","true");const result=await pilotRequest<{id:string}>("/photos",{method:"POST",body});resetPhoto();setPhoto(result.id);setNotice("Photo saved privately outside the wardrobe. Confirm the facts below.");})}>Upload reference photo</button>
        {photo&&<Photo id={photo}/>}</section>
      {!active&&photo&&mode==="quick"&&analysisReady&&<PilotPhotoAnalysis key={photo} photo={photo} available={analysisEnabled} real={real} draft={garments} layers={layers} edited={draftEdited||layers.length>0} onResult={useAnalysis} run={action}/>}
      {photo&&mode==="quick"&&extractionReady&&<PilotClothesExtraction key={photo} automaticReadiness={active} photo={photo} available={extractionEnabled} desktopAdmission={desktopAdmission} onCancelReady={cancelReady} real={active?permission:real} draft={garments} layers={layers} edited={draftEdited||layers.length>0} selection={extractionSource} unified={modern} onResult={extractionLoaded} onUse={useExtraction} run={action}/>}
      {photo&&mode==="quick"&&!extractionReady&&<p>Clothes extraction needs the updated local development backend loaded. Manual entry and the existing AI observation remain available; no service is restarted automatically.</p>}
      {photo&&mode==="quick"&&(extractionSource||analysisResult?.state==="completed")&&<details className="aura-disclosure"><summary>Clothing source</summary><p className="mt-3">Current draft source: {extractionSource?"checked clothes extraction":"AI observation"}. Sources are kept separately. Switching sources replaces the draft only with your explicit permission; predictions are never merged automatically.</p></details>}
      {!modern&&requestControls}

      <section className={panel}><h2 className="text-lg font-semibold">{modern?"2. Review your clothes":"3. Manually confirm garment information"}</h2><p>{modern?"Check each item against the photo. Correct suggestions, remove false items, or add anything that was missed. Leave details Unknown when you cannot tell.":"Use one record per physical garment. Saved style labels describe your declaration; they do not establish attractiveness or occasion suitability. Unknown is valid."}</p>
        {garments.map((g,index)=>modern?<ReviewGarmentCard key={`${photo}:${g.id}`} garment={g} index={index} photo={photo} extraction={extractionResult} support={extractionResult?.proposals?.supporting.find(row=>row.source_item_id===g.id)} onChange={value=>updateGarment(index,value)} onRemove={()=>{edit();setDraftEdited(true);setGarments(old=>old.filter(item=>item.id!==g.id));setLayers(old=>old.filter(layer=>layer.over!==g.id&&layer.under!==g.id));}}/>:<article key={`${photo}:${g.id}`} className="space-y-3 rounded border p-4"><h3 className="font-semibold">{garmentName(g)}</h3>
          {proposed?.garments.some(p=>p.id===g.id)&&<p>Originally AI-proposed — check every retained detail before confirming.</p>}
          {proposed?.garments.filter(p=>p.id===g.id&&p.category_review_required).map(p=><div key={p.id}><p>AI proposed {pretty(p.category)}; alternatives: {p.category_alternatives.map(pretty).join(" / ")}. Choose the type you can confirm, or keep Unknown.</p>
            <Check label={`I reviewed the clothing type for ${g.id}, including the AI alternatives.`} checked={categoryReviews[g.id]===g.category} onChange={checked=>{edit();setCategoryReviews(old=>{const next={...old};if(checked)next[g.id]=g.category;else delete next[g.id];return next;});}}/></div>)}
          <Select label={`Garment ${g.id} category`} value={g.category} options={CATEGORIES} onChange={category=>updateGarment(index,{...g,category,role:ROLES[category]??"unknown"})}/>
          {g.category==="unknown"&&<Select label={`Garment ${g.id} wearing role`} value={g.role} options={["unknown","upper","lower","outerwear","one_piece","footwear","hosiery"]} onChange={role=>updateGarment(index,{...g,role})}/>}
          {requestReady?<>
            <Attribute field="colours" fact={g.colours} proposed={!!extractionSource} onChange={fact=>updateGarment(index,{...g,colours:fact})}/>
            <p>Retained optional details: {(["pattern","style","sleeve_length","sleeve_state"] as const).filter(field=>applicableAttribute(field,g.role)!==false&&g[field]?.state!==undefined&&g[field]?.state!=="unknown").map(field=>`${pretty(field)}: ${g[field]?.values.join(" / ")}`).join("; ")||"Unknown"}. Check any retained suggestions before final confirmation.</p>
            <button className={button} onClick={()=>updateGarment(index,{...g,pattern:{state:"unknown",values:[]},style:{state:"unknown",values:[]},sleeve_length:{state:"unknown",values:[]},sleeve_state:{state:"unknown",values:[]}})}>Keep optional details Unknown</button>
            <details><summary>Optional pattern, style and sleeve details</summary><p>Only confirm details you can check. Unknown is valid; model suggestions are not verified facts.</p><div className="grid gap-4 md:grid-cols-3">{(["pattern","style","sleeve_length","sleeve_state"] as const).filter(field=>applicableAttribute(field,g.role)!==false).map(field=><Attribute key={field} field={field} fact={g[field]??{state:"unknown",values:[]}} proposed={!!extractionSource} onChange={fact=>updateGarment(index,{...g,[field]:fact})}/>)}</div></details>
            {(["sleeve_length","sleeve_state"] as const).some(field=>applicableAttribute(field,g.role)===false&&g[field]?.state!==undefined&&g[field]?.state!=="unknown")&&<p role="alert">Sleeve details do not apply to this garment. <button className={button} onClick={()=>updateGarment(index,{...g,sleeve_length:{state:"unknown",values:[]},sleeve_state:{state:"unknown",values:[]}})}>Clear inapplicable sleeve details</button></p>}
          </>:<div className="grid gap-4 md:grid-cols-3">{(["colours","pattern","style",...(active?["sleeve_length","sleeve_state"] as const:[])] as const).map(field=><Attribute key={field} field={field} fact={g[field]??{state:"unknown",values:[]}} proposed={!!extractionSource||proposed?.garments.some(p=>p.id===g.id)} onChange={fact=>updateGarment(index,{...g,[field]:fact})}/>)}</div>}
          <button className={button} onClick={()=>{edit();setDraftEdited(true);setGarments(old=>old.filter(x=>x.id!==g.id));setLayers(old=>old.filter(l=>l.over!==g.id&&l.under!==g.id));}}>Remove {g.id}</button>
        </article>)}
        <button className={button} disabled={garments.length>=24} onClick={()=>{edit();setDraftEdited(true);const garmentId="g"+nextId.current++;setGarments(old=>[...old,newGarment(garmentId)]);}}>Add garment</button>
        <details open={!modern}><summary>Optional layering</summary><h3 className="font-semibold">Explicit layering (optional)</h3><p>Record only a known worn-over relationship. An upper and a lower garment alone do not establish layering. No recorded layers means unassessed, not proof that none exist.</p>
        {layers.map((l,i)=><div key={i} className="space-y-2 rounded border p-3"><Select label={`Layer ${i+1} worn over`} value={l.over} options={garments.map(g=>g.id)} optionLabels={Object.fromEntries(garments.map((g,n)=>[g.id,`${n+1}. ${pretty(g.category)}${g.colours.state==="observed"?` (${g.colours.values.join(" / ")})`:""}`]))} onChange={over=>{edit();setLayers(old=>old.map((v,n)=>n===i?{...v,over}:v));}}/><Select label={`Layer ${i+1} worn under`} value={l.under} options={garments.map(g=>g.id)} optionLabels={Object.fromEntries(garments.map((g,n)=>[g.id,`${n+1}. ${pretty(g.category)}${g.colours.state==="observed"?` (${g.colours.values.join(" / ")})`:""}`]))} onChange={under=>{edit();setLayers(old=>old.map((v,n)=>n===i?{...v,under}:v));}}/>
          <Check label={`I confirm layer ${i+1} is actually worn in this order.`} checked={l.wearer_confirmed} onChange={v=>{edit();setLayers(old=>old.map((x,n)=>n===i?{...x,wearer_confirmed:v}:x));}}/><button className={button} onClick={()=>{edit();setLayers(old=>old.filter((_,n)=>n!==i));}}>Remove layer {i+1}</button></div>)}
        <button className={button} disabled={garments.length<2||layers.length>=24} onClick={()=>{edit();setLayers(old=>[...old,{over:"",under:"",wearer_confirmed:false}]);}}>Add known layer</button></details>
      </section>
      {modern&&requestControls}
      <section className={panel}><h2 className="text-lg font-semibold">{modern?"4. Your outfit feedback":"4. Confirm and review"}</h2><div hidden={active}><Select label="Evaluation mode" value={mode} options={["quick","formal"]} onChange={v=>{setMode(v);setPreview(null);}}/></div>
        {mode==="quick"?<p hidden={active}>Quick Personal Preview: informal and unblinded. Once exposed, this photograph cannot enter the blind formal pilot, including after re-upload. It earns no human-validation credit.</p>:<><p>Formal E4 Pilot: use a fresh example that has never been shown system outputs. Two genuine reviewers submit independent Part A before any output release.</p><Select label="Formal example slot" value={caseId} options={cases} onChange={v=>{setCaseId(v);setIntake(null);resetSubmission();}}/><Check label="This example has not previously been exposed to system feedback or a quick preview." checked={unexposed} onChange={setUnexposed}/></>}
        {mode==="quick"&&(e5Ready?<div hidden={active} className="space-y-3 rounded border p-3"><h3 className="font-semibold">Optional preview clarifications</h3><p>Leave these unconfirmed if unknown. No information is inferred from the photo.</p>
          {palette==="coordination"&&<Check label="My stated colour goal intentionally includes different colours." checked={colourDifference} onChange={v=>{edit();setColourDifference(v);}}/>}
          <Select label="I confirm the intended occasion use" value={occasionUse} options={["unspecified","informal_physical_activity"]} onChange={v=>{edit();setOccasionUse(v);}}/>
          <small>Use the activity confirmation only if it accurately describes the use you intend to assess. It applies to the current occasion text and clears when you edit that text; it does not establish suitability for the whole event.</small>
          <Check label="Footwear is intentionally outside this review." checked={footwearOutside} onChange={v=>{edit();setFootwearOutside(v);}}/>
        </div>:<p>The backend is running the earlier pilot. Its preview remains available; the latest explanations will become available after your next manual backend restart.</p>)}
        {mode==="quick"&&occasionReady&&<><span hidden={active}><Check label="Include occasion-aware styling feedback" checked={withOccasion} onChange={v=>{edit();setWithOccasion(v);}}/></span>{!active&&withOccasion&&<details open={!modern}><summary>Optional appearance settings</summary><OccasionControls active={active} value={occasionChoice} onChange={v=>{if(!v.confirmed)edit();else setPreview(null);setOccasionChoice(v);}}/></details>}</>}
        {mode==="quick"&&withOccasion&&!occasion.trim()&&!requestReady&&<p role="status">Enter your occasion before requesting occasion-aware feedback.</p>}
        {active?<Check label={modern?"I checked the clothes for the intended person and accept the editable values I kept. Read-only model notes are not confirmed. Uncertain details remain Unknown, and my question includes all requirements I know.":"I reviewed the listed garments for the intended person, kept uncertain details Unknown, and confirmed my goal, occasion and all requirements above."} checked={manual&&annotated&&real&&occasionChoice.confirmed} onChange={value=>{setManual(value);setAnnotated(value);setReal(value);setOccasionChoice(old=>({...old,confirmed:value}));}}/>:<>
          <Check label="I confirmed every listed garment and attribute, preserving all Unknown or uncertain values." checked={manual} onChange={setManual}/>
          <Check label="The full actual goal is preserved; my colour/style selections reflect my meaning. Other requirements are not automatically judged." checked={annotated} onChange={setAnnotated}/>
          <Check label="This is my real example, not synthetic practice data, and I personally checked its source." checked={real} onChange={setReal}/>
        </>}
        {inapplicable&&<p role="alert">Clear the inapplicable sleeve details or correct the garment type before confirming.</p>}
        {duplicatedMask&&<p role="alert">Two cards refer to the same detected garment. Remove the duplicate before confirming; add genuinely missing clothes separately.</p>}
        {!canEvaluate&&<p>{modern?"Add a photo and clothing, enter your question, then confirm the details you kept.":"Before submitting: upload a photo, enter your actual goal, add at least one garment and check the confirmations. Formal intake also requires an unexposed example."}</p>}
        {mode==="quick"&&!typesReviewed&&<p role="status">Check each uncertain clothing type and its AI alternatives before confirming. Keep Unknown if you cannot decide.</p>}
        <button className={button} disabled={!canEvaluate} onClick={()=>action(mode==="quick"?(requestReady?"Preparing your outfit review":"Preparing unblinded preview"):"Registering formal intake",async()=>{
          if(active&&requestReady){
            const current=await pilotRequest<{request_interpretation_version?:string;request_feedback_version?:string}>("/capabilities");
            if(!reviewerCapabilitiesMatch(current.request_interpretation_version,current.request_feedback_version))throw new Error("The reviewer versions do not match this page. Refresh before submitting; your outfit edits are kept.");
            if(current.request_interpretation_version!==requestVersion){setRequestVersion(current.request_interpretation_version!);edit();throw new Error("The reviewer was updated. Your outfit and question are kept. Check the details again, then submit using the updated reviewer.");}
          }
          const result=await pilotRequest<Preview|{mode:"formal";status:PilotStatus}>(`/photos/${photo}/evaluate`,pilotJSON({...(active&&requestReady?{review_request_version:requestVersion}:{}),mode,case_id:caseId,goal,occasion:assessmentOccasion,requirements:assessmentRequirements,palette_goal:questionOnly?"not_requested":palette,style_goal:questionOnly?"not_requested":style,garments,layers,manual_confirmed:manual,goal_confirmed:annotated,real_photo_confirmed:real,not_previously_exposed:unexposed,...(mode==="quick"&&sourceReference?{analysis_source:sourceReference}:{}),...(mode==="quick"&&extractionReference?{student1_source:extractionReference}:{}),...(mode==="quick"&&withOccasion?{occasion_review:{...assessmentChoice,goal_text:goal,occasion_text:assessmentOccasion,requirements_text:assessmentRequirements}}:{}),...(mode==="quick"&&e5Ready?{preview_options:{intentional_colour_difference:questionOnly?false:colourDifference,occasion_use:questionOnly?"unspecified":occasionUse,footwear_outside_review:questionOnly?false:footwearOutside,...(quickVersion==="quick-outfit-relationships-e6-0.1.0"?{occasion_use_source:questionOnly||occasionUse==="unspecified"?null:occasion}:{})}}:{})}));
          if(result.mode==="quick")setPreview(result);else{setStatus(result.status);setNotice("Formal intake saved. No feedback is released until both independent Part A submissions are locked.");}
        },true)}>{mode==="quick"?(modern?"Review my outfit":withOccasion?"Review occasion suitability":"Show quick preview"):"Register formal example"}</button>
        <div ref={submissionFeedback}>
        {active&&errorTarget==="review"&&busy&&<p role="status" aria-live="polite" className="rounded-xl bg-[#f5eaf1] p-4 text-[#6d335b]">{busy}... Please wait for feedback or an error before submitting again.</p>}
        {active&&errorTarget==="review"&&error&&<div role="alert" className="rounded bg-red-50 p-3"><h3 className="font-semibold">Review unavailable</h3><p>{error}</p><p>Your clothing edits and question are kept. No automatic retry was made.</p></div>}
        {active&&expired&&<p role="status">The photo expired. Upload a new photo to continue; your clothing edits and question are preserved.</p>}
        </div>
      </section>
      {preview&&<section className={panel} aria-label="Quick preview results"><h2 className="text-lg font-semibold">{modern?"Your outfit review":"Informal unblinded preview — zero human-validation credit"}</h2>
        {preview.occasion_feedback&&<OccasionAssessment result={preview.occasion_feedback}/>}
        {!active&&<details hidden={modern} open={!preview.occasion_feedback}><summary>Compare existing feedback</summary>
        {preview.feedback?<><p>Experimental, goal-dependent interpretations of your confirmed facts. These have not been independently human-validated.</p>
          {preview.feedback.sections.map(s=><article key={s.id}><h3 className="font-semibold">{s.title}</h3><p>{s.text}</p></article>)}
          <details><summary>Evidence and limitations</summary><h3 className="font-semibold">D2-style factual feedback</h3><p className="whitespace-pre-wrap">{preview.baseline.text}</p><small>{preview.baseline.renderer}</small>
            <h3>Missing or uncertain facts</h3>{Object.entries(preview.candidate.unconfirmed_details).map(([key,fact])=><p key={key}>{fact.garment_ids.join(", ")} · {key.split(".").pop()}: {fact.state}{fact.value.length?` (possibilities only: ${fact.value.join(" / ")})`:""}</p>)}
            {preview.candidate.wearer_declared_layers.map((l,i)=><p key={i}>Confirmed layer: {l.over} worn over {l.under}.</p>)}
            {preview.candidate.known_requirements.map((r,i)=><p key={i}>Recorded, unverified requirement: {r}</p>)}
            {preview.feedback.limitations.map((text,i)=><p key={i}>{text}</p>)}
            <details><summary>Inspect exact source references and preserved E3 result</summary><pre className="max-h-72 overflow-auto whitespace-pre-wrap text-xs">{JSON.stringify(preview,null,2)}</pre></details>
          </details></>:<><h3 className="font-semibold">D2-style factual feedback</h3><p className="whitespace-pre-wrap">{preview.baseline.text}</p><small>{preview.baseline.renderer}</small>
        <h3 className="font-semibold">Recorded colour, pattern and style facts</h3>{Object.entries(preview.candidate.confirmed_facts).filter(([key])=>/\.(colours|pattern|style)$/.test(key)).map(([key,fact])=><p key={key}>{fact.garment_ids.join(", ")} · {key.split(".").pop()}: {fact.value.join(", ")}</p>)}
        <h3 className="font-semibold">Experimental E3 interpretations</h3>{preview.candidate.interpretations.map(j=><div key={j.criterion_id}><h4>{pretty(j.criterion_id)}: {pretty(j.status)}</h4><p>{j.explanation}</p>{j.missing_information.length>0&&<p>Missing: {j.missing_information.map(v=>typeof v==="string"?v:JSON.stringify(v)).join("; ")}</p>}</div>)}
        <h3 className="font-semibold">Recorded layering</h3>{preview.candidate.wearer_declared_layers.length?preview.candidate.wearer_declared_layers.map((l,i)=><p key={i}>{l.over} is worn over {l.under} (manually confirmed).</p>):<p>No layering conclusion is available.</p>}
        <h3 className="font-semibold">Requirement outcomes</h3><p>{preview.candidate.policy_verification}. No independently verified requirement verdict was supplied by this intake.</p>{preview.candidate.known_requirements.map((r,i)=><p key={i}>Recorded, unverified requirement: {r}</p>)}
        <h3 className="font-semibold">Missing information</h3>{Object.entries(preview.candidate.unconfirmed_details).map(([key,fact])=><p key={key}>{fact.garment_ids.join(", ")} · {key.split(".").pop()}: {fact.state}{fact.value.length?` (possibilities only: ${fact.value.join(" / ")})`:""}</p>)}
        <p>No proven colour harmony, venue suitability, replacements, scores or procedural suggestion is inferred.</p><details><summary>Inspect source-bound research result</summary><pre className="max-h-72 overflow-auto whitespace-pre-wrap text-xs">{JSON.stringify(preview,null,2)}</pre></details></>}</details>}</section>}
      {mode==="formal"&&<section className={panel}><h2 className="text-lg font-semibold">Formal pilot: independent reviewer workflow</h2><p>Operator-assisted transcription: record only actual independently provided responses. Do not let either person see the other person&apos;s answers. This UI records declarations; it cannot prove identity or independence. Collection completion never establishes human validation.</p>
        <button className={button} onClick={()=>action("Loading pilot status",async()=>setStatus(await pilotRequest<PilotStatus>("/formal")))}>Refresh formal status</button>
        {status&&<div><p>{status.examples}/4 examples; {status.enrolled_reviewer_declarations}/2 reviewers; {status.part_a_submissions}/8 Part A; {status.part_b_submissions}/8 Part B; {status.released_outputs}/4 released comparisons.</p><p>Human validation: not established. Collection {status.data_collection_complete?"complete":"incomplete"}.</p><p>Missing: {Object.entries(status.missing_inputs).map(([k,v])=>`${pretty(k)}: ${v}`).join("; ")}</p></div>}
        <details><summary>Register an actual consenting reviewer (maximum two)</summary><div className="space-y-3 py-3"><Text label="Reviewer ID (letters, digits, underscores or hyphens)" value={reviewerId} max={64} onChange={setReviewerId}/><Check label="This reviewer is me, the wearer. Record that relationship explicitly." checked={wearerReviewer} onChange={setWearerReviewer}/>{wearerReviewer?<p>Person reference: LOCAL_WEARER. Your participation is recorded as the wearer&apos;s judgment, not a second outside reviewer.</p>:<Text label="Actual person pseudonym (distinct for each person)" value={person} max={64} onChange={setPerson}/>}<Text label="Consent and source reference (where their real agreement is recorded)" value={source} max={500} onChange={setSource}/><Check label="This is an actual person who consented to review independently, not a simulation or invented submission." checked={consent} onChange={setConsent}/>
          <button className={button} disabled={!reviewerId.trim()||(!person.trim()&&!wearerReviewer)||!source.trim()||!consent} onClick={()=>action("Registering reviewer declaration",async()=>{setStatus(await pilotRequest<PilotStatus>("/formal/reviewers",pilotJSON({reviewer_id:reviewerId,person_ref:wearerReviewer?"LOCAL_WEARER":person,actual_human:true,consent_to_review:consent,source_reference:source})));setConsent(false);setWearerReviewer(false);setReviewerId("");setPerson("");setSource("");setNotice("Reviewer declaration recorded; no judgment has been invented or submitted.");})}>Register genuine reviewer</button></div></details>
        <Select label="Review example" value={caseId} options={status?.cases??[]} onChange={v=>{setCaseId(v);setIntake(null);resetSubmission();}}/>
        <button className={button} disabled={!status?.cases.includes(caseId)} onClick={()=>action("Loading original intake",async()=>setIntake(await pilotRequest<Intake>(`/formal/${caseId}/intake`)))}>View original photo and confirmed intake</button>
        {intake&&<div className="space-y-2"><Photo id={intake.photo_id}/><p>Actual goal: {intake.actual_goal_text}</p><p>Occasion: {intake.occasion_text??"Unknown"}</p><p>Known requirements: {intake.known_requirements.join("; ")||"Unknown"}</p>{intake.garments.map(g=><p key={g.id}>{garmentName(g)}; {(["colours","pattern","style"] as const).map(k=>`${k}: ${g[k].state} ${g[k].values.join(" / ")}`).join("; ")}</p>)}{intake.layers.map((l,i)=><p key={i}>Confirmed layer: {l.over} over {l.under}</p>)}</div>}
        <Select label="Submitting reviewer" value={selectedReviewer} options={status?.reviewers.map(r=>r.reviewer_id)??[]} onChange={v=>{setSelectedReviewer(v);resetSubmission();}}/>
        <Select label="Review phase" value={phase} options={["A","B"]} onChange={v=>{setPhase(v);resetSubmission();}}/>
        {phase==="A"?<><p>Part A: inspect the original intake only. All ratings start blank. Give independent judgments before viewing X/Y.</p>{selectReview("source_binding","Original source binding",["correct","mismatch","unclear"])}{selectReview("visual_facts","Confirmed visual facts",["supported","contradicted","unassessable"])}{textReview("facts_reason","Factual audit explanation")}
          {(["palette","style","context","preference","change"] as const).map(k=><div key={k}>{selectReview(k,`${pretty(k)} judgment`,k==="preference"?["like","mixed","dislike","no_opinion"]:k==="change"?["no_change_needed","possible_change","insufficient_evidence"]:["supports","possible_tension","unresolved","not_requested"])}{textReview(k+"_reason",`${pretty(k)} explanation`)}</div>)}{textReview("missing","Missing evidence or uncertainty")}</>:<><p>Part B: only after both Part As are locked and this reviewer has seen their released X/Y packet.</p><button className={button} disabled={!selectedReviewer} onClick={()=>action("Loading this reviewer's comparison",async()=>setPacket((await pilotRequest<{text:string}>(`/formal/${caseId}/packets/${selectedReviewer}`)).text))}>View this reviewer&apos;s released X/Y</button>{packet&&<pre className="whitespace-pre-wrap rounded bg-slate-50 p-3">{packet}</pre>}
          {selectReview("more_useful","More useful output",["X","Y","tie","neither","unclear"])}{["X","Y"].map(label=><div key={label}><h3>Output {label}</h3>{selectReview("support_"+label,`${label} factual support`,["supported","unsupported","unclear"])}{selectReview("clarity_"+label,`${label} clarity`,["clear","unclear"])}{selectReview("specificity_"+label,`${label} specificity`,["specific","generic"])}{selectReview("repetition_"+label,`${label} repetition`,["concise","repetitive"])}</div>)}{selectReview("suggestion_assessment","Suggestion assessment",["justified","no_change_needed","unsupported","unclear"])}{textReview("b_reason","Comparison explanation")}</>}
        <details><summary>Report a factual issue or opinion (optional)</summary>{selectReview("issue_kind","Issue kind",["source_binding","visual_fact","opinion","missing_evidence"])}{selectReview("issue_garment","Affected garment (leave blank for whole outfit)",intake?.garments.map(g=>g.id)??[])}{textReview("issue_reason","Specific issue and explanation")}</details>
        <Text label="Reviewer authorship statement or original submission reference" value={authorship} max={1000} onChange={setAuthorship}/>
        <Check label="These answers were actually provided independently by the selected person; I am only recording them." checked={actual} onChange={setActual}/>
        <Check label={phase==="A"?"This reviewer has not seen any system outputs for this example.":"This reviewer has now seen their released X/Y outputs."} checked={exposureDeclaration} onChange={setExposureDeclaration}/>
        <button className={button} disabled={!selectedReviewer||!actual||!exposureDeclaration||!authorship.trim()||!status?.cases.includes(caseId)} onClick={()=>action(`Locking independent Part ${phase}`,async()=>{setStatus(await pilotRequest<PilotStatus>(`/formal/${caseId}/submissions`,pilotJSON({phase,reviewer_id:selectedReviewer,actual_independent_response:actual,seen_system_outputs:phase==="B",authorship_statement:authorship,answers:answers()})));resetSubmission();setNotice(`Part ${phase} locked immutably. This does not establish validation.`);})}>Lock independent Part {phase}</button>
        <button className={button} disabled={!status?.cases.includes(caseId)} onClick={()=>action("Checking both locked Part As before release",async()=>{setStatus(await pilotRequest<PilotStatus>(`/formal/${caseId}/release`,pilotJSON({})));setNotice("Comparison released. Each reviewer must use their own X/Y packet before submitting Part B.");})}>Release comparison after both Part As</button>
      </section>}
    </>}
    </fieldset>}
  </div>;
}
