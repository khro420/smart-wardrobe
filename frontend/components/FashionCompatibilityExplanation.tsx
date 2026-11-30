import type { FashionCompatibilityDisplay } from "../lib/api";
import { recommendationFacts } from "../lib/recommendation-explanation";

export default function FashionCompatibilityExplanation({ value, items = [] }: { value?: FashionCompatibilityDisplay; items?:{garment_id:string;name?:string|null}[] }) {
  if (!value) return null;
  const labels: Record<string,string> = {colour:"Recorded colour comparison",style:"Saved style comparison",pattern:"Recorded pattern comparison",layering:"Sleeve layering",silhouette:"Recorded garment shape comparison"};
  return <section aria-label="Fashion compatibility v2" className="rounded-xl border border-slate-200 p-3 text-sm">
    <strong>Fashion compatibility v2: {value.compatibility.value ?? value.compatibility.state}</strong>
    <p>Explainable prototype rules, not a validated fashion-quality or professional-appropriateness rating. Exact total: 3/5 request + 1/5 compatibility + 1/5 preference.</p>
    {value.decision?.basis === "NoPairReference" && <p>No garment pair applies to this one-piece outfit. Compatibility uses an explicit neutral ranking reference of {value.decision.value}; this is not a measured fashion rating.</p>}
    {recommendationFacts(value, items).map(text => <p key={text}>{text}</p>)}
    <p>Shared colours or style labels alone do not establish attractiveness or occasion suitability.</p>
    <details><summary>How the compatibility ranking was calculated</summary><ul>{value.factors.map(f => <li key={f.name}>{labels[f.name] ?? f.name}: {f.value ?? f.state}; evidence {f.observed}/{f.possible}; active compatibility weight {f.effective_weight}; contribution to total {f.total_contribution}.</li>)}</ul></details>
    {value.context.channel === "existing_request_R" && <p>Situation style target: {value.context.targets.join(", ")}. Already evaluated in request matching; not counted again in compatibility.</p>}
    {value.context.channel === "compatibility_style" && <p>Situation style comparison: {value.context.targets.join(", ")}, within the style factor. This does not verify an external dress code.</p>}
    <p>Unknown attributes remain unverified and earn no contribution. Structurally inapplicable comparisons have no active weight. Material, physical wearer fit and garment condition are not inferred.</p>
  </section>;
}
