"use client";
import { useWearerCategoryEligibility } from "@/lib/wearer-category-eligibility";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, getCompletedChat, createRecommendation, getRecommendationCapabilities, type ContextSummary, type RecommendationCapabilities, type RecommendationEvidenceAssessment, type IntegratedRecommendation } from "@/lib/api";
import { readAssistantDraft, writeAssistantDraft, singleFlight, sessionOwner, type AssistantDraft } from "@/lib/recommendation-session";
import { contextEvidenceMessage, errorMessage, outcomeMessage } from "@/lib/recommendation-messages";
import { captureWearer } from "@/lib/wearer-selection";
import RecommendationEvidence from "./RecommendationEvidence";
import RecommenderCandidate from "./RecommenderCandidate";
import RecommendationResult from "./RecommendationResult";
import { CapturedAttributeRequirements } from "./AttributeRequirements";
import { attributeDraftVersion, storedTypedAttributes, codePointCount, stableAttributeText, type AttributeConditions } from "@/lib/attribute-request";
import { continuationDescriptor, eligibleContinuation, followUpChatId, historyFollowUpDraft } from "@/lib/assistant-follow-up";
import { conciseNotice } from "@/lib/recommendation-presentation";
import { Sparkles, ArrowUpRight } from "lucide-react";

const continuationRefusals = ["GarmentRefinementExhausted", "GarmentRefinementInsufficientEvidence", "RefinementExhausted", "RefinementInsufficientEvidence", "RefinementLimitReached", "RefinementScopeChanged", "RefinementUnavailable"];

async function restoreChat(chatId: string, wearerProfileId: string | undefined) {
  try { return await getCompletedChat(chatId, {}, wearerProfileId); }
  catch (cause) {
    if (!(cause instanceof ApiError) || cause.status !== 409 || !wearerProfileId) throw cause;
    return getCompletedChat(chatId, { view: "historical", wearer_profile_id: wearerProfileId }, wearerProfileId);
  }
}

function clearFollowUpLink() {
  const url=new URL(window.location.href);
  if (!url.searchParams.has("continue_chat")) return;
  url.searchParams.delete("continue_chat");
  window.history.replaceState(window.history.state,"",url.pathname+url.search+url.hash);
}

export default function OutfitAssistant({developmentCandidate=false}:{developmentCandidate?:boolean}) {
  const categoryPolicy = useWearerCategoryEligibility();
  const [draft,setDraft] = useState<AssistantDraft>();
  const current = useRef<AssistantDraft | undefined>(undefined);
  const busy = useRef(false);
  const alive = useRef(false);
  const [pending,setPending] = useState(false);
  const [result,setResult] = useState<IntegratedRecommendation>();
  const [continuationEnded,setContinuationEnded] = useState(false);
  const [historical,setHistorical] = useState(false);
  const [message,setMessage] = useState("");
  const [responseOutcome,setResponseOutcome] = useState<string>();
  const [retryable,setRetryable] = useState(false);
  const [capabilities, setCapabilities] = useState<RecommendationCapabilities>();
  const [capabilityError,setCapabilityError] = useState("");
  const [capabilityBusy,setCapabilityBusy] = useState(false);
  const capabilityFlight=useRef(false);
  const [contextSummary, setContextSummary] = useState<ContextSummary>();
  const [failedAssessment, setFailedAssessment] = useState<RecommendationEvidenceAssessment>();
  const outcomeRegion = useRef<HTMLDivElement>(null);
  const focusOutcomeKey = useRef<string | undefined>(undefined);
  const remember = (value: AssistantDraft) => { current.current = value; writeAssistantDraft(value); setDraft(value); };
  const refreshCapabilities=useCallback(async(wearerId:string)=>{
    if(capabilityFlight.current)return;
    capabilityFlight.current=true;setCapabilityBusy(true);setCapabilityError("");
    const owner=sessionOwner(wearerId);
    try {
      const value=await getRecommendationCapabilities(wearerId);
      if(!alive.current||sessionOwner()!==owner)return;
      setCapabilities(value);
      const fresh=current.current;
      if(fresh&&!fresh.submitted&&!fresh.chatId&&!value.mixed_wardrobe?.enabled&&!value.registered_wardrobe?.enabled&&fresh.syntheticFixture!==true&&value.attribute_preferences?.enabled){
        const captured={...fresh,preferenceProfile:value.attribute_preferences.profile};
        current.current=captured;writeAssistantDraft(captured);setDraft(captured);
      }
    }catch(cause){if(alive.current&&sessionOwner()===owner)setCapabilityError(errorMessage(cause));}
    finally{capabilityFlight.current=false;if(alive.current&&sessionOwner()===owner)setCapabilityBusy(false);}
  },[]);
  const send = useCallback(async (value: AssistantDraft, focusOutcome = false, recovery = false) => {
    if (busy.current || !value.submitted || !value.wearerProfileId) return;
    const owner = sessionOwner();
    if (focusOutcome) focusOutcomeKey.current = value.key;
    busy.current = true; setPending(true); setMessage(""); setResponseOutcome(undefined); setRetryable(false); setContextSummary(undefined); setFailedAssessment(undefined);
    try {
      const actionKey = stableAttributeText({ text: value.submitted, refinement: value.refinement ?? null, attributes: value.attributeConditions ?? null, preferenceProfile: value.preferenceProfile ?? null, compatibilityProfile: value.compatibilityProfile ?? null, syntheticFixture: value.syntheticFixture === true });
      const response = await singleFlight(`assistant:${value.key}:${actionKey}`, () => createRecommendation(value.submitted!, value.key, value.refinement, value.wearerProfileId, recovery, value.attributeConditions, value.preferenceProfile, value.compatibilityProfile), value.wearerProfileId);
      if (sessionOwner() === owner && readAssistantDraft(value.wearerProfileId).key === value.key
          && response.outcome === "Selected" && response.complete && response.recommendation?.chat_id) {
        writeAssistantDraft({ ...value, chatId: response.recommendation.chat_id });
      }
      if (!alive.current || current.current?.key !== value.key || sessionOwner() !== owner) return;
      setResponseOutcome(response.outcome);
      if (response.outcome === "Selected" && response.complete && response.recommendation?.chat_id) {
        const completed = { ...value, chatId: response.recommendation.chat_id };
        current.current = completed; writeAssistantDraft(completed); setDraft(completed);
        setContinuationEnded(false); setResult(response.recommendation); setHistorical(response.replayed === true);
        if (response.replayed && value.refinement?.kind === "alternative") setMessage("This alternative was already generated; continue from it.");
      } else { if (continuationRefusals.includes(response.outcome ?? "")) setContinuationEnded(true); setContextSummary(response.context_summary); setFailedAssessment(response.evidence_assessment); setMessage(response.outcome?.startsWith("GarmentRefinement") ? outcomeMessage(response.outcome, response.contextual_message, response.context_reason) : contextEvidenceMessage(response.context_summary?.version, response.outcome, response.context_reason) ?? (response.outcome ? outcomeMessage(response.outcome, response.contextual_message, response.context_reason) : "The integrated Assistant is unavailable. No legacy result is displayed.")); }
    } catch (cause) {
      if (alive.current && current.current?.key === value.key && sessionOwner() === owner) {
        if (cause instanceof ApiError && continuationRefusals.includes(cause.outcome ?? "")) setContinuationEnded(true);
        if (cause instanceof ApiError && cause.payload && typeof cause.payload === "object" && "context_summary" in cause.payload) setContextSummary(cause.payload.context_summary as ContextSummary);
        setResponseOutcome(cause instanceof ApiError ? cause.outcome : undefined); setMessage(errorMessage(cause)); setRetryable(!(cause instanceof ApiError) || cause.status >= 500);
      }
    } finally { busy.current = false; if (alive.current) setPending(false); }
  },[]);
  useEffect(() => {
    if (!pending && (message || result) && focusOutcomeKey.current === current.current?.key) {
      focusOutcomeKey.current = undefined;
      outcomeRegion.current?.focus({ preventScroll: true });
      outcomeRegion.current?.scrollIntoView({ block: "start" });
    }
  }, [pending, message, result]);
  useEffect(() => {
    alive.current = true;
    let owner = "";
    Promise.resolve().then(async () => {
      if (!alive.current) return;
      const wearer = await captureWearer();
      if (!alive.current) return;
      owner = sessionOwner(wearer.id);
      void refreshCapabilities(wearer.id);
      let chosenChat: string | undefined;
      try { chosenChat=followUpChatId(window.location.search); }
      catch (cause) {
        const blank={key:crypto.randomUUID(),text:"",wearerProfileId:wearer.id,wearerName:wearer.name};
        current.current=blank; setDraft(blank); setMessage(errorMessage(cause)); return;
      }
      if (chosenChat) {
        try {
          const chat=await getCompletedChat(chosenChat,{},wearer.id);
          if (!alive.current || sessionOwner()!==owner) return;
          const value=historyFollowUpDraft(chat.recommendation,wearer.id,crypto.randomUUID());
          current.current=value; writeAssistantDraft(value); setDraft(value);
          setResult(chat.recommendation); setHistorical(true); clearFollowUpLink();
        } catch (cause) {
          if (alive.current && sessionOwner()===owner) {
            const blank={key:crypto.randomUUID(),text:"",wearerProfileId:wearer.id,wearerName:wearer.name};
            current.current=blank; setDraft(blank); setMessage(errorMessage(cause));
          }
        }
        return;
      }
      const value = readAssistantDraft(wearer.id, wearer.name);
      current.current = value; setDraft(value);
      if (value.chatId) {
        try { const chat = await restoreChat(value.chatId, value.wearerProfileId); if (alive.current && current.current?.key === value.key && sessionOwner() === owner) { setResult(chat.recommendation); setHistorical(true); } }
        catch (cause) { if (alive.current && current.current?.key === value.key) setMessage(errorMessage(cause)); }
      } else if (value.submitted) {
        if (value.previousChatId) {
          setPending(true);
          try { const prior = await restoreChat(value.previousChatId, value.wearerProfileId); if (alive.current && current.current?.key === value.key && sessionOwner() === owner) setResult(prior.recommendation); }
          catch { /* Retry remains authoritative even if the prior card cannot be restored. */ }
        }
        if (!alive.current || current.current?.key !== value.key || sessionOwner() !== owner) return;
        setPending(false);
        setRetryable(true);
        setMessage("This request has not been confirmed as completed. Use Retry same request to resume it with its saved conditions.");
      }
    }).catch(cause => { if (alive.current) { setMessage(errorMessage(cause)); setDraft({ key: crypto.randomUUID(), text: "" }); } });
    return () => { alive.current = false; };
  },[send,refreshCapabilities]);
  const submit = () => {
    if (!draft || !draft.wearerProfileId || draft.submitted || busy.current || !draft.text.trim() || codePointCount(draft.text) > 500) return;
    const value = { ...draft, submitted: draft.text };
    remember(value); void send(value, true);
  };
  const newChat = () => {
    if (busy.current) return;
    clearFollowUpLink();
    focusOutcomeKey.current = undefined;
    remember({ preferenceProfile: !capabilities?.mixed_wardrobe?.enabled && !capabilities?.registered_wardrobe?.enabled && capabilities?.attribute_preferences?.enabled ? capabilities.attribute_preferences.profile : undefined, key: crypto.randomUUID(), text: "", wearerProfileId: draft?.wearerProfileId, wearerName: draft?.wearerName }); setPending(false); setResult(undefined); setMessage(""); setResponseOutcome(undefined); setHistorical(false); setRetryable(false); setContextSummary(undefined); setFailedAssessment(undefined);
    setContinuationEnded(false);
  };
  const editRequest = () => {
    if (!draft || pending || !(result?.request_text ?? draft.submitted)) return;
    const text = result?.request_text ?? draft.submitted!;
    let attributes: AttributeConditions | undefined;
    try { attributes = (result ? storedTypedAttributes(result) : undefined) ?? draft.attributeConditions; }
    catch (cause) { setMessage(errorMessage(cause)); return; }
    const excluded = continuationDescriptor(result)?.excluded_categories ?? (draft.refinement?.kind === "initial" ? draft.refinement.excluded_categories : []);
    newChat();
    remember({key:crypto.randomUUID(),text,wearerProfileId:draft.wearerProfileId,wearerName:draft.wearerName,
      preferenceProfile:draft.preferenceProfile,compatibilityProfile:draft.compatibilityProfile,
      attributeConditions:attributes,attributeDraftVersion:attributes ? attributeDraftVersion : undefined,
      refinement:excluded.length ? {version:"assistant-refinement-request-1.0.0",kind:"initial",excluded_categories:excluded} : undefined});
  };
  const descriptor = continuationDescriptor(result);
  const canContinue = !categoryPolicy.blocked && eligibleContinuation(result,capabilities,draft?.wearerProfileId,continuationEnded);
  const another = () => {
    if (!canContinue || !descriptor?.next_action || !result?.request_text || busy.current) return;
    let attributes: AttributeConditions | undefined;
    try { attributes = storedTypedAttributes(result); } catch (cause) { setMessage(errorMessage(cause)); return; }
    const next: AssistantDraft = { wearerProfileId: draft?.wearerProfileId, wearerName: draft?.wearerName, compatibilityProfile: descriptor.next_action.compatibility_profile ?? draft?.compatibilityProfile, preferenceProfile: descriptor.next_action.preference_profile ?? draft?.preferenceProfile, key: descriptor.next_action.submission_key, text: result.request_text, submitted: result.request_text, refinement: descriptor.next_action.refinement, previousChatId: result.chat_id ?? undefined, attributeDraftVersion: attributes ? attributeDraftVersion : undefined, attributeConditions: attributes };
    remember(next); void send(next, true);
  };
  return <section className="aura-workflow mx-auto max-w-5xl space-y-6">
    <div className="flex items-center justify-between gap-4"><div><p className="mb-2 text-xs font-semibold tracking-wide text-[#6d335b]">AURA · Made for your wardrobe</p><h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Outfit Assistant</h1><p className="mt-3 text-sm leading-relaxed text-slate-500">Find an outfit for your day, from the clothes you already own.</p></div><button onClick={newChat} disabled={!draft || pending || !capabilities} className="aura-button-secondary shrink-0">New Chat</button></div>
    {draft?.wearerProfileId && <p className="text-sm font-semibold">For {draft.wearerName ?? "selected wearer"}</p>}
    {capabilityBusy&&!capabilities&&<p role="status">Checking recommendation availability…</p>}
    {capabilityError&&<div role="alert" className="space-y-2 rounded-xl border border-amber-300 p-3 text-sm"><h2 className="font-semibold">Could not check recommendation availability</h2><p>{capabilityError}</p><p>Your request has been kept. Checking availability does not generate an outfit.</p><button type="button" disabled={capabilityBusy||!draft?.wearerProfileId} onClick={()=>{if(draft?.wearerProfileId)void refreshCapabilities(draft.wearerProfileId);}} className="min-h-11 underline">Check availability again</button></div>}
    {capabilities?.registered_wardrobe?.enabled && <p className="text-sm">Tell me your occasion, the look you want, or any clothes you need to include.</p>}
    {capabilities?.mixed_wardrobe?.enabled && <p role="status" className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm">Development mixed wardrobe: original confirmed garments and declared synthetic fixtures are considered together. Wearer restrictions and normal evidence requirements still apply. Synthetic items are labelled in results and history.</p>}
    {!draft ? <p role="status">Loading your interaction…</p> : draft.submitted ? <div className="rounded-2xl border border-[#ead7e2] bg-[#faf5f8] px-5 py-4"><h2 className="text-sm font-semibold text-slate-500">Your request</h2><p className="mt-2 whitespace-pre-wrap">{draft.submitted}</p></div> : <form onSubmit={event => { event.preventDefault(); submit(); }} className="space-y-3 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
      <label htmlFor="outfit-request" className="block text-sm font-semibold">What would you like to wear?</label><textarea id="outfit-request" value={draft.text} onChange={event => { if (codePointCount(event.target.value) <= 500) remember({ ...draft, text: event.target.value }); else setMessage("Requests can contain up to 500 characters. Shorten the text before submitting."); }} className="min-h-32 w-full resize-y rounded-2xl border border-slate-200 bg-[#fcfbfa] p-4 text-sm leading-relaxed" placeholder="I’m going shopping with friends and want a casual look…" /><p className="text-right text-xs text-slate-500">{codePointCount(draft.text)}/500</p><button disabled={pending || categoryPolicy.blocked || !draft.wearerProfileId || !draft.text.trim() || codePointCount(draft.text) > 500 || capabilities?.wearer_identity?.version !== "assistant-wearer-intent-1.0.0"} className="aura-button-primary"><Sparkles size={17} aria-hidden="true"/>Suggest an outfit</button>
    </form>}
    {draft&&!draft.submitted&&<div aria-label="Request ideas" className="space-y-2"><p className="text-xs font-medium text-slate-500">Or start with an idea</p><div className="flex flex-wrap gap-2">{[
      ["Shopping", "I'm going shopping."],
      ["Black cotton shorts", "I need black cotton shorts."],
      ["Smart casual", "I want to look smart casual."],
      ["Badminton with a white top", "I'm playing badminton and would prefer a white top."]
    ].map(([label,text])=><button key={label} type="button" disabled={pending} onClick={()=>{remember({...draft,text});document.getElementById("outfit-request")?.focus();}} className="min-h-9 rounded-full border border-[#ead7e2] bg-[#faf5f8] px-3 py-2 text-xs font-medium text-[#6d335b] transition-colors hover:bg-[#f3e5ee] disabled:opacity-50">{label}</button>)}</div></div>}
    {categoryPolicy.blocked&&<p role="status" className="rounded-xl bg-amber-50 p-4 text-sm text-amber-900">{categoryPolicy.text} <Link href="/profile" className="underline">Wearer information</Link></p>}
    <CapturedAttributeRequirements value={draft?.attributeConditions} />
    {draft?.refinement?.kind === "initial" && draft.refinement.excluded_categories.length > 0 && <p className="text-sm text-slate-600">Saved exclusions for this request: {draft.refinement.excluded_categories.map(value => value.replaceAll("_", " ")).join(", ")}. These remain part of your request.</p>}
    {draft?.submitted && !result && message && <button type="button" disabled={pending} onClick={editRequest} className="min-h-11 rounded-xl border px-4">Edit this request</button>}
    {pending && <p role="status">Interpreting your request and checking complete outfits…</p>}
    {(message || result) && <div ref={outcomeRegion} tabIndex={-1} role="region" aria-label="Recommendation outcome" className="min-w-0 scroll-mt-24 space-y-3 focus:outline-none">
      {message && <div role="alert" className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"><h2 className="mb-2 text-lg font-semibold">{retryable ? "Request could not be completed" : result ? "Recommendation update" : responseOutcome?.includes("Clarification") || responseOutcome === "ContextSelectionRequired" ? "One detail to confirm" : responseOutcome?.startsWith("Unsupported") ? "Request not supported" : "No outfit generated"}</h2><p>{conciseNotice(message)}</p><details className="mt-3"><summary className="cursor-pointer text-xs">More about this request</summary><p className="mt-2">{message}</p></details><Link href="/wardrobe" className="mt-2 inline-flex min-h-11 items-center font-semibold underline">Open wardrobe <ArrowUpRight className="ml-1" size={15} aria-hidden="true"/></Link>{retryable && !pending && draft?.submitted && !draft.chatId && <button onClick={() => void send(draft, true, true)} className="ml-3 min-h-11 font-semibold underline">Retry same request</button>}</div>}
      {!result && <RecommendationEvidence value={failedAssessment} />}
      {result && <RecommendationResult key={result.id} recommendation={result} onAnother={canContinue?another:undefined} onEdit={editRequest} pending={pending} historical={historical || categoryPolicy.blocked || result.items.some(item => !categoryPolicy.permitsItem(item.garment_id, item.category))} />}
    </div>}
    {developmentCandidate&&draft?.wearerProfileId && <RecommenderCandidate key={sessionOwner(draft.wearerProfileId)} wearer={draft.wearerProfileId}/>}
    {contextSummary && ["general-context-explanation-1.0.0", "general-context-explanation-1.1.0", "general-context-explanation-1.2.0", "general-context-explanation-1.3.0", "general-context-explanation-1.4.0", "general-context-explanation-2.0.0"].includes(contextSummary.version) && <section aria-label="Understood situation" className="min-w-0 [overflow-wrap:anywhere] text-sm"><details className="aura-disclosure space-y-2">
      <summary className="cursor-pointer font-semibold">Situation and assumptions</summary>
      <p>Understood situation: {contextSummary.label}.</p>
      {contextSummary.scope_note && <p>{contextSummary.scope_note}</p>}
      {contextSummary.facets && contextSummary.facets.length > 0 && <p>Also understood: {contextSummary.facets.map(f => f.replaceAll(":", " — ")).join(", ")}. Every applicable requirement is retained.</p>}
      {contextSummary.negative_scope && <p>Applicable broad restriction: {contextSummary.negative_scope}. Broad Allow does not establish missing child-context evidence.</p>}
      {contextSummary.role && <p>Stated role: {contextSummary.role}.</p>}
      {contextSummary.missing_context && contextSummary.missing_context.length > 0 && <p>Missing context: {contextSummary.missing_context.join(", ")}. Edit your request in a new chat.</p>}
      {contextSummary.unavailable_conditions.length > 0 && <p>Unavailable conditions: {contextSummary.unavailable_conditions.join("; ")}.</p>}
      {contextSummary.assumptions.map(text => <p key={text}>{text}</p>)}
      {contextSummary.venue && <p>Stated venue: {contextSummary.venue}. No venue dress code has been established.</p>}
      {contextSummary.companions && contextSummary.companions.length > 0 && <p>Stated companions: {contextSummary.companions.join(", ")}.</p>}
      {contextSummary.limits_note && <p>{contextSummary.limits_note}</p>}
      {contextSummary.temporal.length > 0 && <p>Stated time: {contextSummary.temporal.join(", ")}. Current wardrobe used; weather and future availability are not inferred.</p>}
    </details></section>}

  </section>;
}
