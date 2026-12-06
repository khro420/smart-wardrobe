"use client";
import SelectionDetails from "./SelectionDetails";
import RecommendationOverview from "./RecommendationOverview";
import { Bookmark, Check, LoaderCircle, Shuffle, PencilLine, WandSparkles } from "lucide-react";
import { optionalSelectionExplanation, ordinaryInterviewNote } from "../lib/recommendation-explanation";
import PersonalizationControls from "./PersonalizationControls";
import { useWearerCategoryEligibility } from "@/lib/wearer-category-eligibility";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import ProtectedImage from "@/components/ProtectedImage";
import { getRecommendationSavedOutfit, saveRecommendationAsOutfit, type IntegratedRecommendation } from "@/lib/api";

type Props = { recommendation: IntegratedRecommendation; historical?: boolean; historicalActions?: boolean; onSaved?: () => Promise<void>; onAnother?: () => void; onEdit?: () => void; pending?: boolean };

export default function RecommendationResult(props: Props) {
  return <RecommendationResultContent key={`${props.recommendation.id}:${props.historicalActions === true}`} {...props} />;
}

function RecommendationResultContent({ recommendation, historical = false, historicalActions = false, onSaved, onAnother, onEdit, pending = false }: Props) {
  const categoryPolicy = useWearerCategoryEligibility();
  const evidence = recommendation.registered_wardrobe_display ?? recommendation.mixed_wardrobe_display;
  const actionsEnabled = !recommendation.synthetic_fixture_display && !recommendation.mixed_wardrobe_display && !categoryPolicy.blocked && recommendation.items.every(item => categoryPolicy.permitsItem(item.garment_id,item.category)) && !recommendation.wearer_archived && (!historical || historicalActions);
  const [saved, setSaved] = useState(!historicalActions && recommendation.status === "saved");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [savedStatus, setSavedStatus] = useState<"loading" | "ready" | "error">("loading");
  const [checkAttempt, setCheckAttempt] = useState(0);
  const [feedback, setFeedback] = useState("");
  const mounted = useRef(false);
  const saveLock = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; };
  }, []);
  useEffect(() => {
    if (!actionsEnabled) return;
    let active = true;
    void getRecommendationSavedOutfit(recommendation.id).then(result => {
      if (active) {
        setSaved(result.saved || (!historicalActions && recommendation.status === "saved"));
        setSavedStatus("ready");
        if (result.saved) setFeedback("Already saved in your wardrobe.");
      }
    }).catch(cause => {
      if (active) {
        setSavedStatus("error");
        setError(cause instanceof Error ? cause.message : "Could not check saved outfit status.");
      }
    });
    return () => { active = false; };
  }, [actionsEnabled, historicalActions, recommendation.id, recommendation.status, checkAttempt]);
  const eligible = recommendation.items.length > 0 && recommendation.items.every(item => item.currently_eligible === true);
  const save = async () => {
    if (saveLock.current || saved || !actionsEnabled || !eligible || savedStatus !== "ready") return;
    saveLock.current = true;
    setError("");
    setSaving(true);
    try {
      await saveRecommendationAsOutfit(recommendation.id, "Recommended outfit");
      if (!mounted.current) return;
      setSaved(true);
      setFeedback("Outfit saved to your wardrobe.");
      try { await onSaved?.(); }
      catch { if (mounted.current) setError("Outfit saved, but the outfit list could not be refreshed. Open your wardrobe to view it."); }
    }
    catch (cause) { if (mounted.current) setError(cause instanceof Error ? cause.message : "Could not save outfit."); }
    finally { saveLock.current = false; if (mounted.current) setSaving(false); }
  };
  return <article className="min-w-0 space-y-6 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7" data-testid="recommendation-result" data-recommendation-id={recommendation.id}>
    {(recommendation.synthetic_fixture_display || recommendation.mixed_wardrobe_display) ? <p className="text-sm font-semibold">Captured development recommendation wearer: {recommendation.wearer_association?.name ?? "Recorded wearer"}</p> : recommendation.intended_wearer ? <p className="text-sm font-semibold">For {recommendation.intended_wearer.name_at_request}{recommendation.wearer_archived ? " — Archived · read-only" : ""}</p> : <p className="text-sm text-slate-600">Legacy: original intended wearer and name were not recorded.{recommendation.wearer_association?.profile_id ? ` Stored association: ${recommendation.wearer_association.name ?? recommendation.wearer_association.profile_id}.` : ""}</p>}
    <h3 className="text-lg font-semibold">{historical ? "Saved recommendation · read-only" : "Your outfit recommendation"}</h3>
    <div aria-label="Recommended garments" className={`grid min-w-0 gap-4 ${recommendation.items.length===1?"sm:max-w-md sm:mx-auto":"sm:grid-cols-2"} ${recommendation.items.length>2?"xl:grid-cols-3":""}`}>{[...recommendation.items].sort((a,b) => a.item_order-b.item_order).map(item => <div key={item.garment_id} className="min-w-0 overflow-hidden rounded-2xl bg-[#f8f7f4] p-4">
      {recommendation.mixed_wardrobe_display && <p className="text-xs font-semibold">{recommendation.mixed_wardrobe_display.items.find(x=>x.garment_id===item.garment_id)?.source === "synthetic_fixture_declaration" ? "Synthetic fixture declaration" : "Original garment ? normal evidence rules"}</p>}
      {item.preferred_media_id ? <ProtectedImage mediaId={item.preferred_media_id} alt={item.name ?? "Recorded garment"} className="h-64 w-full rounded-xl object-contain sm:h-72" /> : <div className="flex h-64 items-center justify-center rounded-lg bg-slate-100 text-sm text-slate-500">Historical image unavailable</div>}
      <p className="mt-3 font-semibold [overflow-wrap:anywhere]">{item.name ?? "Historical garment details unavailable"}</p><p className="text-sm text-slate-600">{item.garment_role.replaceAll("_", " ")}{item.category ? ` · ${item.category.replaceAll("_", " ")}` : ""}</p>
      {!historical && !item.currently_eligible && <p className="text-sm text-amber-800">Unavailable for current use</p>}
    </div>)}</div>
    {historical && <p className="text-sm text-slate-600">These are the saved outfit details. Current availability has not been reassessed.</p>}
    {!historical && !eligible && <p role="status" className="text-sm text-amber-800">One or more recorded garments are no longer eligible in your current wardrobe.</p>}
    {historical && recommendation.mixed_wardrobe_display && <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-900">Saved development example{recommendation.mixed_wardrobe_display.contains_synthetic ? " including synthetic test garments" : " using the recorded development source"}. This is separate from personal wardrobe recommendations.</p>}

    {recommendation.mixed_wardrobe_display && !historical && <section aria-label="Mixed wardrobe evidence" className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm"><strong>Development mixed-source recommendation{recommendation.mixed_wardrobe_display.contains_synthetic ? " ? contains synthetic items" : " ? original items only"}</strong><p>Complete available pool: {recommendation.mixed_wardrobe_display.source_counts.original_confirmed} original confirmed + {recommendation.mixed_wardrobe_display.source_counts.synthetic_declared} declared synthetic garments. Wearer-permitted: {recommendation.mixed_wardrobe_display.source_counts.eligible_original} original + {recommendation.mixed_wardrobe_display.source_counts.eligible_synthetic} synthetic.</p><p>Original garments retain normal B0/B1 qualification. Synthetic declarations are development evidence, never owner review or model extraction. Both sources share exact 3/5 R + 1/5 C + 1/5 P scoring.</p><p>All {recommendation.mixed_wardrobe_display.decision.mandatory.examined} structural candidates examined; {recommendation.mixed_wardrobe_display.decision.mandatory.passed} admitted; {recommendation.mixed_wardrobe_display.decision.mandatory.unknown} Unknown.</p>{recommendation.mixed_wardrobe_display.decision.optional && <p>Optional preference: {recommendation.mixed_wardrobe_display.decision.optional.state}. {optionalSelectionExplanation(recommendation.mixed_wardrobe_display.decision.explanation)}</p>}<p>Saving as an outfit and VTON are unavailable from this development proof namespace.</p></section>}
    {recommendation.synthetic_fixture_display && <section aria-label="Synthetic fixture evidence" className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm"><strong>Synthetic development test result</strong><p>Explicit fixture-only scope. Original wardrobe garments were not candidates. Attributes are authored fixture declarations, not owner-confirmed or model-extracted facts.</p><p>Exact total: {recommendation.synthetic_fixture_display.decision.selected.score.total.numerator}/{recommendation.synthetic_fixture_display.decision.selected.score.total.denominator}. Original weights: 3/5 R + 1/5 C + 1/5 P.</p><p>Complete scope: {recommendation.synthetic_fixture_display.decision.mandatory.examined} examined; {recommendation.synthetic_fixture_display.decision.mandatory.passed} admitted; {recommendation.synthetic_fixture_display.decision.mandatory.unknown} Unknown.</p>{recommendation.synthetic_fixture_display.decision.optional && <p>Optional preference: {recommendation.synthetic_fixture_display.decision.optional.state} ({recommendation.synthetic_fixture_display.decision.optional.resolution.state}). {optionalSelectionExplanation(recommendation.synthetic_fixture_display.decision.explanation)}</p>}<p>Outfit saving, VTON and continuation are unavailable for this test proof namespace.</p></section>}

<div aria-label="Outfit actions" className="flex flex-wrap items-center gap-2 border-b border-slate-100 pb-5">
    {actionsEnabled && savedStatus === "loading" && <p role="status" className="text-sm text-slate-600">Checking saved outfit status…</p>}
    {actionsEnabled && feedback && <p role="status" className="text-sm text-emerald-800">{feedback}</p>}
    {historicalActions && recommendation.status === "saved" && !saved && savedStatus === "ready" && <p className="text-sm text-slate-600">This older recommendation was marked saved. Its original outfit may only be available through your wardrobe.</p>}
    {actionsEnabled && eligible && <div className="contents"><button disabled={saving || saved || savedStatus !== "ready"} onClick={() => void save()} className="aura-button-secondary">{saving ? <LoaderCircle size={17} className="animate-spin" aria-hidden="true"/> : saved ? <Check size={17} aria-hidden="true"/> : <Bookmark size={17} aria-hidden="true"/>}{saving ? "Saving…" : saved ? "Saved as outfit" : "Save as outfit"}</button><Link href={`/try-on?recommendation=${encodeURIComponent(recommendation.id)}`} className="aura-button-primary"><WandSparkles size={17} aria-hidden="true"/>Visualise outfit</Link></div>}
    {actionsEnabled && savedStatus === "error" && <button type="button" onClick={() => { setError(""); setSavedStatus("loading"); setCheckAttempt(value => value + 1); }} className="min-h-11 text-sm underline">Retry saved status</button>}

      {onAnother&&<button type="button" disabled={pending} onClick={onAnother} className="aura-button-secondary"><Shuffle size={17} aria-hidden="true"/>Suggest another outfit</button>}
      {onEdit&&<button type="button" disabled={pending} onClick={onEdit} className="aura-button-quiet"><PencilLine size={16} aria-hidden="true"/>Edit this request</button>}
    </div>
    <RecommendationOverview assessment={evidence?.decision.evidence_assessment} fashion={evidence?.decision.fashion} items={recommendation.items}/>
    {!historical&&ordinaryInterviewNote(recommendation.provenance)&&<p className="text-sm text-slate-600">{ordinaryInterviewNote(recommendation.provenance)}</p>}
    {evidence?.decision.context?.summary.situation === "activity.sports_exercise" && <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-950">Appearance-based suggestion only. Activity safety, comfort and performance remain unverified.</p>}
    {!historical && <PersonalizationControls value={evidence?.decision.personalization} recommendationId={recommendation.id} wearerId={recommendation.intended_wearer?.profile_id ?? recommendation.wearer_association?.profile_id}/>}
    <SelectionDetails recommendation={recommendation} />
    {historical && <Link href="/wardrobe" className="inline-flex min-h-11 items-center text-sm font-semibold underline">Open current wardrobe</Link>}
    {error && <p role="alert" className="text-sm text-rose-700">{error}</p>}
  </article>;
}
