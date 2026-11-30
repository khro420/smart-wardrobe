"use client";

export type ClarificationView = {
  status: "pending" | "ready";
  known: { context: null | { situation: string; role: string; label?: string }; hard_conditions: unknown; wishes: unknown[] };
  context_resolution?: { kind: string };
  issues: { field: string; kind: string; code?: string; message: string; choices?: string[]; choice_labels?: Record<string, string>; unresolved_spans?: { text: string }[] }[];
};
const names: Record<string, string> = {
  "academic.presentation": "a university presentation",
  "professional.job_interview": "a job interview",
  presenter: "I’m giving the presentation",
  attendee: "I’m attending it",
  candidate: "I’m the applicant",
  interviewer: "I’m interviewing applicants",
};

/** Development preview; no production request or automatic retry is performed. */
export default function RecommendationClarification({ value, pending = false, onAnswer, onContextChoice }: {
  value: ClarificationView; pending?: boolean; onAnswer: (answer: string) => void; onContextChoice?: (context: string) => void;
}) {
  const canClarify = value.issues.some(question => question.kind === "genuine_ambiguity" || !!question.choices?.length);
  return <section aria-label="Request understanding" className="space-y-3 rounded-xl border p-4">
    <h2>{value.status === "ready" ? "Your request is ready" : canClarify ? "One detail to confirm" : "This request needs a change"}</h2>
    {value.known.context && (value.context_resolution?.kind === "explicit_context_selection" ? <p>Confirmed occasion: {value.known.context.label ?? "your selected occasion"}.</p> : <p>I understood your occasion as {names[value.known.context.situation] ?? "the stated activity"}.</p>)}
    {value.known.hard_conditions ? <p>Your understood clothing requirements have been kept.</p> : null}
    {value.known.wishes.length > 0 && <p>Your optional preferences remain optional.</p>}
    {value.issues.map((question, index) => <div key={index}>
      <p>{question.message}</p>
      {!!question.unresolved_spans?.length && <p>I could not reliably interpret: <q>{question.unresolved_spans.map(span => span.text).join(" ")}</q>.</p>}
      {question.kind === "implementation_limit" && <p>{question.code === "attribute_execution_unavailable" ? "This requirement is understood, but this recommendation path cannot evaluate it yet." : question.field === "action" ? "This action is outside the recommender's supported scope." : question.field === "ownership" ? "This request must use your authorized wardrobe." : "This is a limitation in how I interpreted the request; it does not mean your wording was unclear."}</p>}
      <div className="flex flex-wrap gap-2">{(question.choices ?? []).map(choice => {
        const contextChoice = question.code === "occasion_needs_confirmation";
        const label = question.choice_labels?.[choice] ?? names[choice] ?? (contextChoice ? "Confirm this occasion" : choice);
        return <button key={choice} disabled={pending || (contextChoice && !onContextChoice)} type="button" onClick={() => contextChoice ? onContextChoice?.(choice) : onAnswer(names[choice] ?? choice)} className="rounded-lg border px-3 py-2">{label}</button>;
      })}</div>
    </div>)}
    {value.status === "pending" && <p>No outfit will be selected until this is resolved.</p>}
    {pending && <p role="status">Checking your answer…</p>}
  </section>;
}
