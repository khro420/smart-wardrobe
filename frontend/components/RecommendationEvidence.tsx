import type { RecommendationEvidenceAssessment } from "../lib/api";

export default function RecommendationEvidence({ value }: { value?: RecommendationEvidenceAssessment }) {
  if (!value || !["recommendation-evidence-assessment-1.0.0","recommendation-evidence-assessment-1.0.1","recommendation-evidence-assessment-1.1.0"].includes(value.version)) return null;
  return <section aria-label="Recommendation evidence" className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm">
    <h4 className="font-semibold">{value.title}</h4>
    <p>{value.explanation}</p>
    {value.category_explanation && <p>{value.category_explanation}</p>}
    {value.target_authority === "prototype_convention" && <p>The appearance target is a default convention. Other styles may suit your occasion; an external dress code has not been verified.</p>}
    {value.next_step && <p>{value.next_step}</p>}
    {value.limits.length > 0 && <details><summary className="cursor-pointer">What this recommendation cannot establish</summary>{value.limits.map(note => <p key={note}>{note}</p>)}</details>}
    {value.pool && <details><summary className="cursor-pointer">Recorded appearance comparison</summary><p>{value.pool.exact_target_outfits} of {value.pool.eligible_computable} checked combinations have an exact base-style label match. This is not a fashion-accuracy percentage.</p><p>Selected label alignment: {value.pool.selected_alignment}; highest available alignment: {value.pool.maximum_alignment}.</p></details>}
  </section>;
}
