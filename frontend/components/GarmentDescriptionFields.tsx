"use client";
import {type ReactNode} from 'react';
import {DESCRIPTION_FIELDS,type DescriptionView,type DescriptionDraft} from '@/lib/api';
import {useWearerCategoryEligibility} from '@/lib/wearer-category-eligibility';
import GarmentColourPicker,{GarmentColourPreview} from './GarmentColourPicker';
function DescriptionControls({ view, draft, onChange, id, imageMediaId, readOnly = false, fieldIds }: { view: DescriptionView; draft: DescriptionDraft; onChange: (next: DescriptionDraft) => void; id: string; imageMediaId?: string | null; readOnly?: boolean; fieldIds?: string[] }) {
  const categoryPolicy = useWearerCategoryEligibility();
  const display = (value: unknown): string => Array.isArray(value) ? value.map(display).join("; ") : value && typeof value === "object" && "hex" in value ? `${String(value.hex)} (coverage ${"coverage" in value && value.coverage != null ? String(value.coverage) : "unknown"})` : typeof value === "boolean" ? value ? "Yes" : "No" : typeof value === "string" ? value : "No recorded value";
  const update = (field: string, kind: DescriptionDraft[string]["kind"], value?: unknown) => {
    const next = {...draft};
    if (kind === "keep") delete next[field]; else next[field] = {kind, ...(kind === "set" ? {value} : {})};
    onChange(next);
  };
  const initial = (field: typeof DESCRIPTION_FIELDS[number]): unknown => {
    const record = view.evidence.fields[field.id];
    const suggested = typeof record?.suggestion?.value === "string" ? record.suggestion.value.replace(/ \((pattern|length|fit|neck|neckline)\)$/, "") : "";
    const values = record?.canonical_values?.length ? record.canonical_values : suggested ? [suggested] : [];
    if (field.kind === "set" || field.kind === "palette") return values;
    if (field.kind === "tags") return values.map(String).join("\n");
    if (field.kind === "boolean") return typeof values[0] === "boolean" ? String(values[0]) : "";
    return typeof values[0] === "string" ? values[0] : "";
  };
  const category = draft.category?.kind === "set" ? draft.category.value : view.evidence.fields.category?.canonical_values[0];
  return <section data-description-editor={id} className="min-w-0 space-y-3 [overflow-wrap:anywhere]" aria-label="Optional recorded descriptions">
    <div className="space-y-1 text-sm"><p>{readOnly ? "Stored descriptions are read-only." : "Review the details that matter. Values stay unchanged until you edit a field, confirm style labels, or mark a detail Unknown."}</p><details className="text-xs text-slate-600"><summary className="cursor-pointer">About image suggestions</summary><p className="mt-1">Suggestions are visual estimates, not confirmed facts. Visible silhouette does not establish physical fit, and material does not establish comfort or fibre verification.</p></details></div>
    <div className="grid min-w-0 gap-3 sm:grid-cols-2">{DESCRIPTION_FIELDS.filter(field=>!fieldIds||fieldIds.includes(field.id)).map(field => {
      const record = view.evidence.fields[field.id]; const action = draft[field.id]; const kind = action?.kind ?? "keep";
      const inapplicable = (field.id === "neckline" || field.id === "sleeve_length") && typeof category === "string" && ["shorts", "trousers", "skirt"].includes(category);
      if(inapplicable&&!readOnly)return null;
      const value = kind === "set" ? action?.value : initial(field);
      const selections = Array.isArray(value) ? value.filter((entry): entry is string => typeof entry === "string") : [];
      const palette = Array.isArray(value) ? value as {hex: string; coverage: string | null}[] : [];
      return <fieldset key={field.id} disabled={inapplicable} className="min-w-0 space-y-2 rounded-lg border border-slate-300 p-3 disabled:opacity-60">
        <legend className="text-sm font-semibold">{field.label}</legend>
        {readOnly && <div className="rounded-md bg-slate-50 px-3 py-2"><p className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Recorded value</p><p className="mt-0.5 text-sm font-semibold text-slate-900">{display(record?.canonical_values?.length ? record.canonical_values : initial(field))}</p></div>}
        {field.kind === "colour" && <GarmentColourPreview label="Current selected colour" value={typeof record?.canonical_values?.[0] === "string" ? record.canonical_values[0] : ""} />}
        {record?.applicability === "unknown" && <p className="text-xs">Applicability is unknown until the garment role is established.</p>}
        {record?.selected?.value != null && ["Unrecognized", "Unsure", "Unspecified"].includes(record.state) && <p className="text-xs">Original recorded value: {display(record.selected.value)}. It is not treated as a supported positive fact.</p>}
        {record?.suggestion && <p className="text-xs text-slate-600">Image suggestion only. Select or explicitly confirm a value before saving it as reviewed.</p>}
        {readOnly ? null : inapplicable ? <p className="text-xs">Not applicable to a bottom garment.</p> : <>
          {field.id==='style'&&selections.length>0&&selections.every(v=>field.options.includes(v))&&<><p className="text-xs text-slate-600">{view.source_qualified.style?'These saved style labels have reviewed evidence.':'Saved or suggested labels are not confirmed by opening this form.'}</p><button type="button" onClick={()=>update('style','set',selections)} className="block text-sm font-medium text-[#6d335b] underline">Confirm these style labels when I save</button></>}
          {field.clear && <button type="button" onClick={()=>update(field.id,kind === "clear" ? "keep" : "clear")} className="text-xs font-medium text-slate-600 underline">{kind === "clear" ? "Restore recorded value" : "I can’t tell — save as unknown"}</button>}
          {kind === "clear" && <p className="text-xs text-amber-800">This detail will be saved as unknown.</p>}
          <>
            {field.kind === "set" ? <div className="space-y-2">{[...selections, ""].map((selected,index)=><select key={`${selected}-${index}`} aria-label={`${field.label} value ${index + 1}`} value={selected} onChange={event=>{ const next=[...selections]; if (event.target.value) { next[index]=event.target.value; } else { next.splice(index,1); } update(field.id,"set",Array.from(new Set(next.filter(Boolean)))); }} className="min-h-11 w-full rounded-md border border-slate-300 bg-white px-3 text-sm"><option value="">Choose another value</option>{field.options.filter(option=>option === selected || !selections.includes(option)).map(option=><option key={option} value={option}>{option}</option>)}</select>)}</div>
            : field.kind === "enum" || field.kind === "boolean" ? <select aria-label={`${field.label} value`} value={typeof value === "string" ? value : ""} onChange={event=>update(field.id,"set",event.target.value)} className="min-h-11 w-full border border-slate-400 bg-white px-2"><option value="">Choose a recorded value</option>{(field.kind === "boolean" ? ["true","false"] : field.options).filter(option => field.id !== "category" || categoryPolicy.permits(option) || option === value).map(option=><option disabled={field.id === "category" && !categoryPolicy.permits(option)} key={option} value={option}>{option === "true" ? "Yes, I observed this" : option === "false" ? "No, I observed this" : option}</option>)}</select>
            : field.kind === "palette" ? <div className="space-y-2">{palette.map((entry,index)=><div key={index} className="space-y-1 border border-slate-200 p-2"><label className="block text-xs">Exact hex colour<input aria-label={`Palette colour ${index+1}`} maxLength={7} value={entry.hex} onChange={event=>update(field.id,"set",palette.map((p,i)=>i===index ? {...p,hex:event.target.value} : p))} placeholder="#123abc" className="min-h-11 w-full border border-slate-400 px-2" /></label><label className="block text-xs">Recorded coverage 0–1 (blank means unknown)<input aria-label={`Palette coverage ${index+1}`} inputMode="decimal" value={entry.coverage ?? ""} onChange={event=>update(field.id,"set",palette.map((p,i)=>i===index ? {...p,coverage:event.target.value || null} : p))} className="min-h-11 w-full border border-slate-400 px-2" /></label><button type="button" onClick={()=>update(field.id,"set",palette.filter((_,i)=>i!==index))} className="min-h-11 border border-slate-400 px-2">Remove palette entry {index+1}</button></div>)}<button type="button" disabled={palette.length>=5} onClick={()=>update(field.id,"set",[...palette,{hex:"",coverage:null}])} className="min-h-11 border border-slate-400 px-2">Add palette entry</button></div>
            : field.kind === "tags" ? <label className="block text-xs">One literal tag per line<textarea aria-label="Literal descriptive tags values" value={typeof value === "string" ? value : ""} onChange={event=>update(field.id,"set",event.target.value)} className="mt-1 min-h-24 w-full border border-slate-400 p-2" /><span>Existing suitability restrictions stay in their separate controls.</span></label>
            : field.kind === "colour" ? <GarmentColourPicker label={field.label} value={typeof value === "string" ? value : ""} mediaId={imageMediaId} onChange={next => update(field.id, "set", next)} />
            : <input aria-label={`${field.label} value`} maxLength={field.id === "garment_name" ? 100 : 50} value={typeof value === "string" ? value : ""} onChange={event=>update(field.id,"set",event.target.value)} placeholder="Recorded value" className="min-h-11 w-full border border-slate-400 px-2" />}
          </>
        </>}
      </fieldset>;
    })}</div>
  </section>;
}

export default function GarmentDescriptionFields(props:{view:DescriptionView;draft:DescriptionDraft;onChange:(next:DescriptionDraft)=>void;id:string;imageMediaId?:string|null;readOnly?:boolean;mainExtra?:ReactNode;advancedExtra?:ReactNode}){
 const primary=['garment_name','category','style','pattern'];
 return <div className="space-y-4"><DescriptionControls {...props} fieldIds={primary}/>{props.mainExtra}<details className="aura-disclosure"><summary>More garment details (optional)</summary><p className="mt-3 text-sm text-slate-600">Use details you can verify for specific requests. Exact image colours and palette are separate from the colour family you confirm. Leave uncertain information Unknown.</p><DescriptionControls {...props} id={props.id+'-details'} fieldIds={DESCRIPTION_FIELDS.map(f=>f.id).filter(id=>!primary.includes(id))}/>{props.advancedExtra}</details>{!props.readOnly&&<button type="button" onClick={()=>props.onChange({})} className="min-h-11 rounded border border-slate-400 px-3">Cancel description changes</button>}</div>;
}
