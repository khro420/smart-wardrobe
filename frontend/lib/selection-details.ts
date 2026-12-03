import type { IntegratedRecommendation } from "./api";

type Ratio = { n: bigint; d: bigint };
const record = (value: unknown): Record<string, unknown> => value && typeof value === "object" && !Array.isArray(value) ? value as Record<string, unknown> : {};
function integer(value: unknown): bigint | null {
  if (typeof value === "number") return Number.isSafeInteger(value) && value >= 0 ? BigInt(value) : null;
  return typeof value === "string" && value.length <= 4096 && /^(0|[1-9]\d*)$/.test(value) ? BigInt(value) : null;
}
function ratio(value: unknown): Ratio | null {
  const raw = value === "0" || value === "1" ? { numerator: value, denominator: "1" } : typeof value === "string" && /^\d+\/\d+$/.test(value) && value.length <= 8193
    ? { numerator: value.split("/")[0], denominator: value.split("/")[1] } : record(value);
  const n = integer(raw.numerator), d = integer(raw.denominator);
  return n !== null && d !== null && d > BigInt(0) && n <= d ? { n, d } : null;
}

/** Format the supplied exact ratio only. Never recalculate a ranking decision. */
export function scorePercentage(value: unknown): string | null {
  const r = ratio(value); if (!r) return null;
  const tenths = (r.n * BigInt(2000) + r.d) / (BigInt(2) * r.d);
  return `${tenths / BigInt(10)}.${tenths % BigInt(10)}%`;
}
export function scoreState(state: unknown, value: unknown): string {
  if (state === "NotApplicable") return "Not applicable";
  if (state === "Unknown") return "Unknown";
  if (state === "Unavailable") return "Unavailable";
  if (state === "NoPreferences" || state === "NoSupportedPreferences") return "No recorded preference";
  if (state === "Available" || state === "Partial") {
    const number = scorePercentage(value);
    if (number) return number + (state === "Partial" ? " · incomplete evidence" : "");
  }
  return "Unavailable";
}

export type SelectionScore = { label: string; value: string; note?: string };
const NAMES: Record<string, string> = { R: "Request relevance", C: "Outfit compatibility", P: "User preference" };
const PROFILES = new Set(["wardrobe_quality_scoring_v1", "fashion_compatibility_v2", "experimental_compatibility_decision_v1", "context_relevance_decision_v1", "attribute_preference_decision_v2", "recorded_palette_p1_decision_v1", "recorded_palette_context_p1_decision_v1", "recorded_palette_p2_decision_v1", "recorded_palette_context_p2_decision_v1"]);
const VERSIONS = new Set(["assistant-scoring-display-2.0.0", "assistant-scoring-display-2.1.0", "assistant-scoring-display-2.2.0", "assistant-scoring-display-3.0.0", "assistant-scoring-display-4.0.0"]);

/** Project only versioned data delivered by the server's historical/current reader.
 * SQL float columns, explanation text and current policies are never fallbacks.
 */
export function selectionScores(recommendation: IntegratedRecommendation): { rows: SelectionScore[]; total: string | null } {
  const metadata = record(recommendation.score_metadata), view = recommendation.scoring_display;
  if (PROFILES.has(String(metadata.profile_name)) && scorePercentage(metadata.total)) {
    const rows = ([['request_match', 'R'], ['compatibility', 'C'], ['preference', 'P']] as const).map(([field, name]) => {
      const component = record(metadata[field]), summary = record(component.summary), decision = record(component.decision);
      let value = scoreState(summary.state, summary.value), note: string | undefined;
      if (name === "R" && summary.state === "NotApplicable") note = "Mandatory requirements were checked before ranking; no separate relevance goal was scored.";
      if (name === "P" && component.decision_version === "exact-outfit-preference-decision-1.0.0") {
        if (component.feedback === "like" || component.feedback === "dislike") {
          value = component.feedback === "like" ? "100.0% · previously liked" : "0.0% · previously disliked";
          note = "Your saved rating for this exact combination was used at selection time.";
        } else if (["NoPreferences", "NoSupportedPreferences", "NotApplicable"].includes(String(summary.state))) {
          value = "Neutral preference"; note = "A neutral ranking reference was used; this is not a dislike.";
        }
      }
      if (name === "C" && decision.basis === "NoPairReference") note = "No garment-pair comparison applies; a neutral ranking reference was used.";
      else if (name === "C" && ["PartiallyConventional", "FullyConventional"].includes(String(decision.basis))) note = "Missing compatibility evidence uses the saved ranking convention, not a measured score.";
      return { label: NAMES[name], value, note };
    });
    return { rows, total: scorePercentage(metadata.total) };
  }
  if (view && VERSIONS.has(view.version) && "components" in view && "total" in view && scorePercentage(view.total)) {
    return { rows: view.components.filter(c => NAMES[c.name]).map(c => ({ label: NAMES[c.name], value: scoreState(c.state, "raw_value" in c ? c.raw_value : null),
      note: !("raw_value" in c) ? "The component measurement was not recorded separately from its ranking contribution." : undefined })), total: scorePercentage(view.total) };
  }
  if (view?.version === "assistant-scoring-display-1.0.0" && view.kind === "Decision") {
    return { rows: [{ label: NAMES.C, value: scoreState(view.raw_state, view.raw_value), note: view.basis === "NoPairReference" ? "A neutral reference was used for this single-piece outfit." : view.basis !== "Computed" ? "The saved ranking convention accounts for missing evidence." : undefined }], total: null };
  }
  return { rows: [], total: null };
}

export const FACTOR_LABELS: Record<string, string> = { colour: "Colour coordination", style: "Style coordination", pattern: "Pattern relationships", layering: "Layering", silhouette: "Garment shape relationships" };


export function selectionFactors(recommendation: IntegratedRecommendation): SelectionScore[] {
  const fashion = (recommendation.registered_wardrobe_display ?? recommendation.mixed_wardrobe_display)?.decision.fashion;
  if (fashion) return fashion.factors.filter(factor => FACTOR_LABELS[factor.name]).map(factor => ({ label: FACTOR_LABELS[factor.name], value: scoreState(factor.state, factor.value) }));
  const metadata = record(recommendation.score_metadata);
  if (!PROFILES.has(String(metadata.profile_name))) return [];
  const details = record(metadata.compatibility).details;
  const labels = { ...FACTOR_LABELS, colour_coordination: "Colour coordination", style_consistency: "Style coordination" } as Record<string, string>;
  return Array.isArray(details) ? details.flatMap(raw => {
    const factor = record(raw), name = String(factor.name);
    return labels[name] ? [{ label: labels[name], value: scoreState(factor.state, factor.value) }] : [];
  }) : [];
}
