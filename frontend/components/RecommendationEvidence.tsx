import { assessmentCopy } from "@/lib/recommendation-presentation";
import type { RecommendationEvidenceAssessment } from "../lib/api";

export default function RecommendationEvidence({ value }: { value?: RecommendationEvidenceAssessment }) {
  if (!value || !["recommendation-evidence-assessment-1.0.0","recommendation-evidence-assessment-1.0.1","recommendation-evidence-assessment-1.1.0"].includes(value.version)) return null;
  const copy = assessmentCopy(value);
  return <section aria-label="Recommendation evidence" className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm">
    <h4 className="font-semibold">{copy?.title}</h4>
    <p>{copy?.text}</p>
    {value.category_explanation && <p>{value.category_explanation}</p>}
    {value.target_authority === "prototype_convention" && <p>The appearance target is a default convention. Other styles may suit your occasion; an external dress code has not been verified.</p>}
    {value.next_step && <p>{value.next_step}</p>}

  </section>;
}
