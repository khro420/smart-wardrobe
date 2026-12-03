import type { FashionCompatibilityDisplay, RecommendationEvidenceAssessment } from "@/lib/api";
import { assessmentCopy } from "@/lib/recommendation-presentation";
import { recommendationFacts } from "@/lib/recommendation-explanation";

export default function RecommendationOverview({assessment,fashion,items}:{assessment?:RecommendationEvidenceAssessment;fashion?:FashionCompatibilityDisplay;items:{garment_id:string;name?:string|null}[]}) {
  const copy=assessmentCopy(assessment);
  const facts=fashion?recommendationFacts(fashion,items):[];
  return <section aria-label="Why this outfit" className="space-y-3">
    <h4 className="text-lg font-semibold text-slate-900">{copy?.title??"About this outfit"}</h4>
    {copy&&<p className="max-w-3xl text-sm leading-relaxed text-slate-600">{copy.text}</p>}
    {assessment?.category_explanation&&<p className="max-w-3xl text-sm leading-relaxed text-slate-600">{assessment.category_explanation}</p>}
    {facts.length>0&&<ul className="space-y-2 text-sm leading-relaxed text-slate-600">{facts.slice(0,2).map(text=><li key={text}>{text.replace(/^Recorded colours:/,"Colours:").replace(/share the saved (.+) style label\./,"share the $1 style label in your wardrobe.")}</li>)}</ul>}
    {assessment?.target_authority==="prototype_convention"&&<p className="text-xs leading-relaxed text-slate-500">This style target is a general starting point. Check any dress code for your event.</p>}
    {assessment&&'optional_state' in assessment&&assessment.optional_state==='Unsatisfied'&&<p className="text-sm text-amber-800">Your optional preference wasn’t met by this outfit.</p>}
    {assessment&&'optional_state' in assessment&&assessment.optional_state==='Unverifiable'&&<p className="text-sm text-amber-800">There isn’t enough saved information to check your optional preference.</p>}
    {assessment&&'explicit_outfit_rating_at_selection' in assessment&&assessment.explicit_outfit_rating_at_selection==='dislike'&&<p className="text-sm text-amber-800">You previously disliked this combination. It still ranked highest among the outfits that could be checked.</p>}
  </section>;
}
