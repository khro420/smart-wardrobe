import { CapturedAttributeRequirements } from "./AttributeRequirements";
import { storedTypedAttributes, type AttributeConditions } from "@/lib/attribute-request";
import type { IntegratedRecommendation } from "@/lib/api";
import { selectionFactors, selectionScores } from "@/lib/selection-details";

export default function SelectionDetails({ recommendation }: { recommendation: IntegratedRecommendation }) {
  const { rows, total } = selectionScores(recommendation);
  const factors = selectionFactors(recommendation);
  let attributes: AttributeConditions | undefined, attributeError = false;
  try {
    attributes = storedTypedAttributes(recommendation);
    if (!attributes && recommendation.attribute_display?.version === "assistant-attribute-display-1.0.0") {
      attributes = { version: "attribute-conditions-1.0.0", groups: recommendation.attribute_display.groups };
    }
  } catch { attributeError = true; }
  return <details className="aura-disclosure" aria-label="View selection details"><summary>View selection details</summary><div className="space-y-4 pt-4 text-sm text-slate-600">
    <p>Scores follow predefined ranking rules. Component scores are shown before weighting; the overall score combines them. They are not confidence or measured fashion quality.</p>
    {rows.length > 0 ? <dl className="grid gap-4 sm:grid-cols-2">{rows.map(row => <div key={row.label}><dt className="font-semibold text-slate-800">{row.label}</dt><dd className="mt-1">{row.value}</dd>{row.note && <dd className="mt-1 text-xs leading-relaxed">{row.note}</dd>}</div>)}<div><dt className="font-semibold text-slate-800">Overall ranking score</dt><dd className="mt-1">{total ?? "Not recorded"}</dd></div></dl> : <p>Detailed scores were not recorded in a supported format for this saved result. They have not been recalculated.</p>}
    {factors.length > 0 && <section aria-label="Compatibility factors" className="space-y-2"><h4 className="font-semibold text-slate-800">Compatibility factors</h4><dl className="grid gap-3 sm:grid-cols-2">{factors.map(factor => <div key={factor.label}><dt>{factor.label}</dt><dd>{factor.value}</dd></div>)}</dl></section>}
    <CapturedAttributeRequirements value={attributes} />
    {attributeError && <p>The saved clothing conditions could not be read. They have not been substituted with new conditions.</p>}
  </div></details>;
}
