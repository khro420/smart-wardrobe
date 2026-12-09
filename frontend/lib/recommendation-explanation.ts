import type { FashionCompatibilityDisplay } from "./api";

/** Explain a server-recorded provisional convention; never infer it from text. */
export function ordinaryInterviewNote(provenance: unknown): string | undefined {
  const object=(value:unknown):Record<string,unknown>=>value!==null&&typeof value==='object'&&!Array.isArray(value)?value as Record<string,unknown>:{};
  const proof=object(object(provenance).registered_wardrobe_selection);
  const analysis=object(object(proof.semantic_proposal).analysis);
  if(!["registered-wardrobe-quality-1.7.0","registered-wardrobe-quality-1.7.1"].includes(String(proof.version))||analysis.context!=="professional.job_interview")return undefined;
  const details=analysis.context_details;
  return Array.isArray(details)&&details.some(d=>object(d).kind==="provisional_interview_convention")
    ?"For an ordinary interview, smart casual is a provisional appearance suggestion. The interview type and actual dress code are unspecified.":undefined;
}

/** Read only qualified selected-item facts. Repetition is not fashion approval. */
export function recommendationFacts(value: FashionCompatibilityDisplay, items: {garment_id:string;name?:string|null}[]) {
  const names = new Map(items.map(item => [item.garment_id, item.name || "Recorded garment"]));
  const sources = value.sources?.filter(source => names.has(source.garment_id)) ?? [];
  if (new Set(sources.map(source => source.garment_id)).size !== sources.length) return [];
  const facts = (kind:string) => sources.flatMap(source => {
    const fact = source.facts[kind];
    if (kind === "colour" && fact?.values.length !== 1) return [];
    return fact?.state === "Known" && fact.complete && fact.applicability === "applicable"
      && fact.values.length && fact.values.every(v => typeof v === "string")
      ? [{id:source.garment_id,name:names.get(source.garment_id)!,values:[...new Set(fact.values as string[])]}] : [];
  });
  const colours = facts("colour");
  const messages:string[] = [];
  if (colours.length) messages.push(`Recorded colours: ${colours.map(row => `${row.name}: ${row.values.join(" / ")}`).join("; ")}.`);
  const styles = facts("style");
  const shared = [...new Set(styles.flatMap(row => row.values))].filter(style => styles.filter(row => row.values.includes(style)).length > 1);
  for (const style of shared) messages.push(`${styles.filter(row => row.values.includes(style)).map(row => row.name).join(" and ")} share the saved ${style} style label.`);
  if (styles.length > 1 && !shared.length) messages.push(`Saved style labels: ${styles.map(row => `${row.name}: ${row.values.join(" / ")}`).join("; ")}. Different labels alone do not establish a conflict.`);
  if (sources.length && colours.length < items.length) messages.push("Some selected garments have no usable colour evidence; their colours were not assumed.");
  return messages;
}

export function optionalSelectionExplanation(reason:string) {
  if (reason === "optional_equivalent_tie_diversity") return "An equivalent outfit was chosen to vary recent suggestions. Ranking scores and satisfaction of your optional wish were unchanged.";
  if (reason === "qualified_bounded_promotion") return "The optional preference influenced this choice within the permitted ranking bounds. All required conditions were kept.";
  if (reason === "exact_score_tie_diversity") return "A tied outfit was chosen using recent suggestions and explicit feedback. Ranking scores were unchanged.";
  if (reason === "original_baseline_retained") return "The original highest-ranked choice was retained. The optional preference did not justify a different choice.";
  return "An optional preference was recorded. Its effect on this selection is unavailable.";
}
