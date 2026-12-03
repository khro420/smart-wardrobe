"use client";

import { useEffect, useState } from "react";
import { ApiError, getClothingPreferences, saveClothingPreferences, type ClothingPreferences, type PreferenceOptions } from "@/lib/api";

type Kind = keyof PreferenceOptions;
type Draft = Record<Kind, { values: string[]; weight: number | null }>;
const KINDS: Kind[] = ["colours", "styles", "garment_categories", "formality"];
const LABELS = { colours: "Preferred colours", styles: "Preferred styles", garment_categories: "Preferred garment categories", formality: "Preferred formality" };
const COLOURS: Record<string, string> = { black: "#171717", white: "#ffffff", grey: "#858585", navy: "#172554", blue: "#2563eb", green: "#15803d", red: "#dc2626", pink: "#ec4899", purple: "#9333ea", yellow: "#facc15", orange: "#ea580c", brown: "#854d0e", beige: "#dbc7a3", cream: "#fff5dc" };
function byKind<T>(value: (kind: Kind) => T): Record<Kind, T> {
  return { colours: value("colours"), styles: value("styles"), garment_categories: value("garment_categories"), formality: value("formality") };
}
const label = (value: string) => value.replaceAll("_", " ").replace(/^./, c => c.toUpperCase());
function draftFrom(view: ClothingPreferences): Draft {
  return byKind(kind => {
    const row = view.preferences.find(item => item.preference_type === kind);
    const raw = row?.preference_value.values;
    return { weight: row ? row.weight ?? null : 1, values: Array.isArray(raw) ? raw.flatMap(value => {
      if (typeof value === "string") return [value];
      if (kind === "garment_categories" && value && typeof value === "object" && "kind" in value && "value" in value) return [`${value.kind}:${value.value}`];
      return [];
    }) : [] };
  });
}

export default function ClothingPreferencesEditor({ wearerId, options, onDirty }: { wearerId: string; options: PreferenceOptions; onDirty: (key: string, dirty: boolean, busy?: boolean) => void }) {
  const [stored, setStored] = useState<ClothingPreferences>();
  const [draft, setDraft] = useState<Draft>();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const [conflict, setConflict] = useState(false);
  const dirty = !!stored && !!draft && KINDS.some(kind => {
    const saved = draftFrom(stored)[kind];
    return draft[kind].weight !== saved.weight || JSON.stringify([...draft[kind].values].sort()) !== JSON.stringify([...saved.values].sort());
  });
  useEffect(() => { onDirty("preferences", dirty, busy); return () => onDirty("preferences", false); }, [dirty, busy, onDirty]);
  useEffect(() => {
    let live = true;
    void getClothingPreferences(wearerId).then(view => { if (live && view.profile_id === wearerId) { setStored(view); setDraft(draftFrom(view)); } }).catch((error: unknown) => { if (live) { setFailed(true); setMessage(error instanceof Error ? error.message : "Could not load clothing preferences."); } });
    return () => { live = false; };
  }, [wearerId]);
  const toggle = (kind: Kind, value: string) => setDraft(current => current && ({ ...current, [kind]: { ...current[kind], values: current[kind].values.includes(value) ? current[kind].values.filter(item => item !== value) : [...current[kind].values, value] } }));
  const save = async (event: React.FormEvent) => {
    event.preventDefault(); if (!draft || !stored || !dirty) return;
    setBusy(true); setMessage("");
    try {
      const groups = byKind(kind => ({ weight: draft[kind].weight, preference_value: { values: kind === "garment_categories" ? draft[kind].values.map(value => { const [kind, category] = value.split(":"); return { kind, value: category }; }) : draft[kind].values } }));
      const next = await saveClothingPreferences(wearerId, stored.revision, groups);
      setStored(next); setDraft(draftFrom(next)); setConflict(false); setFailed(false); setMessage("Clothing preferences saved.");
    } catch (error) { setFailed(true); setConflict(error instanceof ApiError && error.status === 409); setMessage(error instanceof Error ? error.message : "Could not save preferences. Your edits are retained."); }
    finally { setBusy(false); }
  };
  const reload = async () => {
    setBusy(true);
    try { const next = await getClothingPreferences(wearerId); setStored(next); setConflict(false); setFailed(false); setMessage("Latest information loaded. Your pending edits are retained; review them before saving."); }
    catch (error) { setFailed(true); setMessage(error instanceof Error ? error.message : "Could not reload preferences."); }
    finally { setBusy(false); }
  };
  const chip = (kind: Kind, value: string, text = label(value)) => <button key={value} type="button" aria-pressed={draft?.[kind].values.includes(value) ?? false} onClick={() => toggle(kind, value)} className={`inline-flex min-h-10 items-center gap-2 rounded-xl border px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#6d335b] ${draft?.[kind].values.includes(value) ? "border-[#6d335b] bg-[#f5eaf1] text-[#6d335b]" : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"}`}>
    {kind === "colours" && <span aria-hidden="true" className="h-5 w-5 shrink-0 rounded-full border border-slate-300" style={{ backgroundColor: COLOURS[value] ?? value }} />}{text}{draft?.[kind].values.includes(value) && <span aria-hidden="true">✓</span>}
  </button>;
  return <form onSubmit={save} aria-label="Clothing preferences" aria-busy={busy} className="space-y-5">
    {typeof stored?.legacy_style_note === "string" && <details className="rounded-xl border border-slate-200 p-3 text-sm"><summary className="cursor-pointer font-semibold">Earlier style note</summary><p className="mt-2 whitespace-pre-wrap break-words">{stored.legacy_style_note}</p><p className="mt-2 text-xs text-slate-600">A supported whole style name can influence ranking when no preferred styles are selected. This earlier note is retained.</p></details>}
    {!stored && !failed && <p role="status">Loading preferences…</p>}
    <fieldset disabled={busy || !draft} className="space-y-5">
      {KINDS.map(kind => <fieldset key={kind}><legend className="mb-2 text-sm font-semibold text-slate-800">{LABELS[kind]}</legend>
        {kind === "garment_categories" ? <div className="space-y-3">{(["category", "group"] as const).map(type => <div key={type}><p className="mb-2 text-xs text-slate-500">{type === "category" ? "Specific categories" : "Broader garment groups"}</p><div className="flex flex-wrap gap-2">{options.garment_categories.filter(item => item.kind === type).map(item => chip(kind, `${item.kind}:${item.value}`, label(item.value)))}</div></div>)}</div> : <div className="flex flex-wrap gap-2">{options[kind].map(value => chip(kind, value))}</div>}
        {draft?.[kind].values.filter(value => !(kind === "garment_categories" ? options.garment_categories.map(item => `${item.kind}:${item.value}`) : options[kind]).includes(value)).map(value => <p key={value} className="mt-2 text-sm text-amber-800">Earlier selection: {label(value.replace(/^(category|group):/, ""))}. <button type="button" className="underline" onClick={() => toggle(kind, value)}>Remove earlier selection</button></p>)}
      </fieldset>)}
      <details className="rounded-xl border border-slate-200 p-3"><summary className="cursor-pointer text-sm font-semibold">Advanced preference importance (optional)</summary>
        <p className="my-3 text-xs leading-relaxed text-slate-600">Higher importance gives a group more influence. Preferences never override mandatory requirements.</p>
        <div className="grid gap-x-6 gap-y-4 sm:grid-cols-2">{KINDS.map(kind => <label key={kind} className="block text-sm font-medium">{label(LABELS[kind].replace("Preferred ", ""))}<input type="range" aria-label={`${label(LABELS[kind].replace("Preferred ", ""))} importance`} min={0} max={1} step={0.1} aria-valuetext={(draft?.[kind].weight ?? 1) === 0 ? "Ignored" : (draft?.[kind].weight ?? 1) === 1 ? "Most important" : "Intermediate importance"} value={draft?.[kind].weight ?? 1} onChange={event => { const weight = event.target.valueAsNumber; setDraft(current => current && ({ ...current, [kind]: { ...current[kind], weight } })); }} className="mt-2 block min-h-8 w-full cursor-pointer accent-[#6d335b] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#6d335b]" /><span className="flex justify-between text-xs font-normal text-slate-500"><span>Ignored</span><span>Most important</span></span></label>)}</div>
        <button type="button" onClick={() => setDraft(current => current && byKind(kind => ({ ...current[kind], weight: 1 })))} className="mt-3 min-h-11 text-sm font-semibold text-[#6d335b] underline underline-offset-2">Reset to default</button>
      </details>
    </fieldset>
    {message && <p role={failed ? "alert" : "status"} className={`rounded-xl p-3 text-sm ${failed ? "bg-rose-50 text-rose-800" : "bg-emerald-50 text-emerald-800"}`}>{message}</p>}
    <div className="flex flex-wrap gap-2">
      <button disabled={busy || !dirty} className="min-h-11 rounded-xl bg-[#6d335b] px-4 text-sm font-semibold text-white disabled:opacity-40">{busy ? "Saving…" : "Save changes"}</button>
      <button type="button" disabled={busy || !dirty} onClick={() => { if (stored && window.confirm("Discard unsaved clothing preference changes?")) { setDraft(draftFrom(stored)); setFailed(false); setMessage("Edits cancelled."); } }} className="min-h-11 rounded-xl border border-slate-300 px-4 text-sm font-semibold disabled:opacity-40">Cancel</button>
      <button type="button" disabled={busy || !draft || KINDS.every(kind => !draft[kind].values.length)} onClick={() => setDraft(current => current && byKind(kind => ({ ...current[kind], values: [] })))} className="min-h-11 px-3 text-sm font-semibold text-slate-600 disabled:opacity-40">Clear all</button>
      {conflict && <button type="button" disabled={busy} onClick={() => void reload()} className="min-h-11 px-3 text-sm font-semibold underline">Reload latest information</button>}
    </div>
  </form>;
}
