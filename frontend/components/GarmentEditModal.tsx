"use client";
import {useEffect,useRef,useState,type FormEvent} from 'react';
import {X} from 'lucide-react';
import ProtectedImage from './ProtectedImage';
import VerifiedSubtypeFields from './VerifiedSubtypeFields';
import DescriptionControls from './GarmentDescriptionFields';
import ColourFamilyConfirmation from './ColourFamilyConfirmation';
import GarmentSuitabilityFields,{declarationKey,type SuitabilityChoice} from './GarmentSuitabilityFields';
import {useWearerCategoryEligibility} from '@/lib/wearer-category-eligibility';
import {descriptionUpdate,updateGarment,type Garment,type GarmentUpdate,type DescriptionDraft,type AppearanceReviewAction} from '@/lib/api';
import type {SubtypeUpdate} from '@/lib/verified-subtypes';
const asText=(v:unknown)=>typeof v==='string'?v:'';
const asCsv=(v:unknown)=>Array.isArray(v)?v.filter((x):x is string=>typeof x==='string').join(', '):asText(v);
const csv=(v:string)=>v.split(',').map(x=>x.trim()).filter(Boolean);
const features=['collared_neckline','tailored_cut','structured_shape'] as const;
export default function GarmentEditModal({ garment, onCancel, onSaved }: { garment: Garment; onCancel: () => void; onSaved: () => Promise<void> }) {
  const [error,onError]=useState('');
  const dialog=useRef<HTMLDialogElement>(null), title=useRef<HTMLHeadingElement>(null);
  const closeAction=useRef(()=>{});
  const [subtypeAction,setSubtypeAction]=useState<SubtypeUpdate>();
  const [subtypeEditing,setSubtypeEditing]=useState(false),[subtypeKey,setSubtypeKey]=useState(0);
  const appearance=garment.appearance_edit;
  const originalFeatures=Object.fromEntries(appearance?.features??[]);
  const [observations,setObservations]=useState<Record<string,string>>(Object.fromEntries(features.map(k=>[k,originalFeatures[k]===true?'true':originalFeatures[k]===false?'false':'unknown'])));
  const [condition,setCondition]=useState(appearance?.condition??'unknown');
  const [appearanceAction,setAppearanceAction]=useState<'confirm'|'withdraw'|null>(null);
  const [weddingChoice,setWeddingChoice]=useState(garment.contextual_edit?.wedding_choice??'unknown');

  const categoryPolicy = useWearerCategoryEligibility();
  const [name, setName] = useState(garment.name);
  const typedDescription = garment.description?.editable === true && garment.description.update_contract === "garment-description-update-1.0.0";
  const [descriptionDraft, setDescriptionDraft] = useState<DescriptionDraft>({});
  const [descriptionRevision, setDescriptionRevision] = useState(garment.description?.revision ?? "");
  const [familyChoice,setFamilyChoice]=useState<string|undefined>(undefined);

  const [category, setCategory] = useState(garment.category);
  const [colour, setColour] = useState(garment.primary_colour ?? "");
  const [pattern, setPattern] = useState(garment.pattern ?? "");
  const [fit, setFit] = useState(asText(garment.attributes.fit));
  const attributeStyle = Object.prototype.hasOwnProperty.call(garment.attributes, "style")
    ? garment.attributes.style : garment.additional_attributes?.style;
  const currentStyle = garment.style_tags ?? attributeStyle;
  const [style, setStyle] = useState(asCsv(currentStyle));
  const [styleMode, setStyleMode] = useState("keep");
  const [material, setMaterial] = useState(asText(garment.attributes.material));
  const tagEdit = garment.tag_edit;
  const [tags, setTags] = useState(tagEdit ? asCsv(tagEdit.ordinary_tags) : asCsv(garment.attributes.custom_tags));
  const [suitabilityChoices, setSuitabilityChoices] = useState<Record<string, SuitabilityChoice>>({});
  const [removedAnnotations, setRemovedAnnotations] = useState<number[]>([]);
  const [temperature, setTemperature] = useState(asText(garment.attributes.color_temperature) || "neutral");
  const [dominant, setDominant] = useState(garment.attributes.is_dominant === true);
  const [saving, setSaving] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if(saving)return;onError('');
    if(subtypeEditing&&!subtypeAction){onError('Include the garment type review in this save, or cancel that review first.');return;}
    const payload: GarmentUpdate = {};
    if (typedDescription && garment.description) {
      try {
        payload.description_update = descriptionUpdate(garment.description,descriptionDraft,descriptionRevision);
        if (payload.description_update?.operations.descriptive_tags && (Object.keys(suitabilityChoices).length || removedAnnotations.length)) {
          onError("Save literal tag changes and suitability annotation changes separately."); return;
        }
      } catch (cause) { onError(cause instanceof Error ? cause.message : "Could not prepare description changes."); return; }
    }

    const attributes: NonNullable<GarmentUpdate["attributes"]> = {};
    if (name !== garment.name) payload.name = name.trim();
    if (category !== garment.category) payload.category = category.trim();
    if (colour !== (garment.primary_colour ?? "")) payload.primary_colour = colour.trim() || null;
    if (pattern !== (garment.pattern ?? "")) payload.pattern = pattern.trim() || null;
    if (fit !== asText(garment.attributes.fit)) attributes.fit = fit.trim();
    if (material !== asText(garment.attributes.material)) attributes.material = material.trim();
    const ordinaryChanged = tags !== (tagEdit ? asCsv(tagEdit.ordinary_tags) : asCsv(garment.attributes.custom_tags));
    if (ordinaryChanged || Object.keys(suitabilityChoices).length || removedAnnotations.length) {
      if (!tagEdit?.editable) { onError("Reload the garment before changing its tags. Invalid stored collections require explicit repair."); return; }
      const ordinary = csv(tags);
      if (ordinaryChanged && ordinary.some(tag=>tag.toLowerCase().startsWith("rec:"))) { onError("Use the suitability controls for reserved annotations."); return; }
      const reserved = new Set(tagEdit.reserved_indices);
      let nextTags = tagEdit.tags.filter((_,index)=>!removedAnnotations.includes(index) && (!ordinaryChanged || reserved.has(index)));
      if (ordinaryChanged) nextTags = [...nextTags,...ordinary];
      for (const [key,choice] of Object.entries(suitabilityChoices)) {
        const declaration = tagEdit.declarations.find(item=>declarationKey(item.field,item.value) === key)!;
        nextTags = nextTags.filter(tag=>tag.trim() !== declaration.allow_tag && tag.trim() !== declaration.deny_tag);
        if (choice !== "unknown") nextTags.push(choice === "allow" ? declaration.allow_tag : declaration.deny_tag);
      }
      attributes.custom_tags = nextTags;
    }
    if (temperature !== (asText(garment.attributes.color_temperature) || "neutral")) attributes.color_temperature = temperature;
    if (dominant !== (garment.attributes.is_dominant === true)) attributes.is_dominant = dominant;
    if (styleMode === "unknown") attributes.style = null;
    if (styleMode === "empty") attributes.style = [];
    if (styleMode === "values") {
      const values = csv(style);
      if (!values.length) { onError("Enter style tags, or explicitly choose Unknown or No assigned tags."); return; }
      attributes.style = values;
      const canonical = values.length === 1 ? values[0].trim().toLowerCase().replace(/\s+/g, " ") : undefined;
      if (garment.style_confirmation && canonical && garment.contextual_edit?.style_options.includes(canonical)) {
        payload.style_confirmation = { contract: "owner-style-confirmation-1.0.0", expected_revision: garment.style_confirmation.revision, style: canonical };
      }
    }
    if (Object.keys(attributes).length) payload.attributes = attributes;
    if(familyChoice!==undefined&&garment.colour_family_confirmation)payload.colour_family_confirmation={contract:"owner-colour-family-1.0.0",expected_revision:garment.colour_family_confirmation.revision,family:familyChoice||null};
    if(subtypeAction)payload.subtype_update=subtypeAction;
    if(appearanceAction&&appearance){
      const value=(key:string)=>observations[key]==='unknown'?null:observations[key]==='true';
      const action:AppearanceReviewAction=appearanceAction==='withdraw'?{withdraw:true}:{construction_features:{collared_neckline:value('collared_neckline'),tailored_cut:value('tailored_cut'),structured_shape:value('structured_shape')},condition_observation:condition as 'clean_intact'|'needs_attention'|'unknown'};
      payload.appearance_update={revision:appearance.revision,appearance_review:action};
    }
    if(garment.contextual_edit&&weddingChoice!==garment.contextual_edit.wedding_choice)payload.wedding_update={revision:garment.contextual_edit.revision,wedding_choice:weddingChoice};
    if(Object.values(payload).every(v=>v===undefined)){onCancel();return;}
    setSaving(true);
    try { await updateGarment(garment.id, payload, tagEdit?.revision); window.dispatchEvent(new Event("wearer-category-policy-changed")); await onSaved(); } catch (caught) { onError(caught instanceof Error ? caught.message : "Could not update the garment."); } finally { setSaving(false); }
  };

  const dirty=Object.keys(descriptionDraft).length>0||familyChoice!==undefined||Object.keys(suitabilityChoices).length>0||removedAnnotations.length>0||appearanceAction!==null||weddingChoice!==(garment.contextual_edit?.wedding_choice??'unknown')||subtypeEditing||!!subtypeAction||name!==garment.name||category!==garment.category||colour!==(garment.primary_colour??'')||pattern!==(garment.pattern??'')||fit!==asText(garment.attributes.fit)||material!==asText(garment.attributes.material)||tags!==(tagEdit?asCsv(tagEdit.ordinary_tags):asCsv(garment.attributes.custom_tags))||styleMode!=='keep'||temperature!==(asText(garment.attributes.color_temperature)||'neutral')||dominant!==(garment.attributes.is_dominant===true);
  useEffect(()=>{closeAction.current=()=>{if(!saving&&(!dirty||window.confirm('Discard unsaved garment changes?')))onCancel();};},[dirty,saving,onCancel]);
  useEffect(()=>{
    const node=dialog.current!;const active=document.activeElement as HTMLElement|null;
    const scroll={x:window.scrollX,y:window.scrollY};
    const overflow=document.body.style.overflow,padding=document.body.style.paddingRight;
    const gap=window.innerWidth-document.documentElement.clientWidth;
    if(gap>0)document.body.style.paddingRight=(parseFloat(getComputedStyle(document.body).paddingRight)+gap)+'px';
    document.body.style.overflow='hidden';
    node.showModal();title.current?.focus({preventScroll:true});
    return()=>{node.close();document.body.style.overflow=overflow;document.body.style.paddingRight=padding;
      requestAnimationFrame(()=>{const target=active?.isConnected?active:document.querySelector<HTMLElement>(`[data-garment-id="${garment.id}"] button[data-edit-garment]`);target?.focus({preventScroll:true});window.scrollTo(scroll.x,scroll.y);});};
  },[garment.id]);
  useEffect(()=>{if(!dirty)return;const warn=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue='';};window.addEventListener('beforeunload',warn);return()=>window.removeEventListener('beforeunload',warn);},[dirty]);
  const observationControls=appearance&&<fieldset className="mt-4 space-y-3 rounded-xl border border-slate-200 p-4"><legend className="px-1 font-semibold">Construction and condition (optional)</legend>
    <p className="text-sm text-slate-600">Your observations support specific clothing requests; they do not certify occasion suitability. Leave anything uncertain Unknown.</p>
    <p className="text-xs text-slate-500">{appearance.current?'Saved observations are current for this garment image.':'No current confirmed observations.'} Last reviewed: {appearance.reviewed_at??'Never'}.</p>
    <div className="grid gap-3 sm:grid-cols-2">{features.map(key=><label key={key} className="text-sm">{key.replaceAll('_',' ')}<select aria-label={key.replaceAll('_',' ')} value={observations[key]} onChange={e=>{setObservations(v=>({...v,[key]:e.target.value}));setAppearanceAction('confirm');}} className="mt-1 min-h-11 w-full rounded border border-slate-300 bg-white px-3"><option value="unknown">Unknown</option><option value="true">Yes, I observed this</option><option value="false">No</option></select></label>)}
    <label className="text-sm">Dated condition observation<select aria-label="Dated condition observation" value={condition} onChange={e=>{setCondition(e.target.value);setAppearanceAction('confirm');}} className="mt-1 min-h-11 w-full rounded border border-slate-300 bg-white px-3"><option value="unknown">Unknown</option><option value="clean_intact">Observed clean and intact</option><option value="needs_attention">Needs attention</option></select></label></div>
    <p className="text-xs text-slate-600">A visible collar, tailored construction and a shape-holding structure are separate observations. This is a dated condition check, not a guarantee of current condition.</p>
    <div className="flex flex-wrap gap-3 text-sm"><button type="button" onClick={()=>setAppearanceAction('confirm')} className="text-[#6d335b] underline">Confirm these observations when I save</button><button type="button" onClick={()=>setAppearanceAction('withdraw')} className="text-rose-700 underline">Withdraw observations when I save</button></div>
    {appearanceAction&&<p role="status" className="text-sm">{appearanceAction==='withdraw'?'Observation withdrawal':'Your reviewed observations'} will be saved with your garment changes.</p>}
  </fieldset>;
  const subtypeControls=<><VerifiedSubtypeFields key={subtypeKey} view={garment.verified_subtype} category={descriptionDraft.category?.kind==='set'?String(descriptionDraft.category.value):category} disabled={saving} deferred onEditing={()=>{setSubtypeEditing(true);setSubtypeAction(undefined);}} onConfirm={async value=>{setSubtypeAction(value);setSubtypeEditing(true);}}/>{subtypeEditing&&<><p role="status" className="text-sm">{subtypeAction?'Garment type review will be saved with your changes.':'Garment type review has not been included yet.'}</p><button type="button" onClick={()=>{setSubtypeEditing(false);setSubtypeAction(undefined);setSubtypeKey(v=>v+1);}} className="text-sm underline">Cancel garment type review</button></>}</>;
  const weddingControl=garment.contextual_edit?.wedding_choice!=='unknown'&&garment.contextual_edit&&<label className="block text-sm">Earlier wedding override<select aria-label="Earlier wedding override" value={weddingChoice} onChange={e=>setWeddingChoice(e.target.value as typeof weddingChoice)} className="mt-1 min-h-11 w-full rounded border border-slate-300 bg-white px-3"><option value="unknown">Remove override / Unknown</option><option value="allow">Allow for wedding</option><option value="deny">Deny for wedding</option></select></label>;
  return <dialog ref={dialog} aria-labelledby="edit-garment-title" onCancel={e=>{e.preventDefault();closeAction.current();}} onClick={e=>{if(e.target===e.currentTarget){const r=e.currentTarget.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeAction.current();}}} className="m-auto w-[min(56rem,calc(100vw-2rem))] max-w-none max-h-[90dvh] rounded-2xl border border-slate-200 bg-white p-0 text-slate-900 shadow-2xl backdrop:bg-slate-950/50">
  <form onSubmit={submit} className="flex max-h-[90dvh] flex-col" aria-label={`Edit ${garment.name}`}>
    <header className="flex shrink-0 items-center justify-between gap-3 border-b border-slate-200 px-5 py-4"><h2 id="edit-garment-title" ref={title} tabIndex={-1} className="text-xl font-bold outline-none">Edit garment</h2><button type="button" disabled={saving} onClick={()=>closeAction.current()} aria-label="Close edit garment" className="rounded-lg p-2 hover:bg-slate-100"><X className="h-5 w-5"/></button></header>
    {error&&<p role="alert" className="shrink-0 border-b border-rose-200 bg-rose-50 px-5 py-3 text-sm text-rose-800">{error} Your pending changes are still here.</p>}
    <div data-testid="garment-modal-body" className="min-h-0 space-y-4 overflow-y-auto p-5">
    <div className="flex h-40 items-center justify-center rounded-xl bg-slate-50">{garment.preferred_media_id?<ProtectedImage mediaId={garment.preferred_media_id} alt={garment.name+' preview'} className="max-h-full max-w-full object-contain"/>:<span className="text-sm text-slate-500">No garment image</span>}</div>
    {!typedDescription && garment.description && <details><summary className="cursor-pointer text-sm font-semibold">Stored descriptions (read-only)</summary><DescriptionControls id={`${garment.id}-stored`} view={garment.description} draft={{}} onChange={()=>undefined} readOnly /></details>}
    {typedDescription && garment.description ? <fieldset disabled={saving} className="min-w-0 space-y-3">
      <ColourFamilyConfirmation view={garment.colour_family_confirmation} value={familyChoice} onChange={setFamilyChoice} exactColour={garment.primary_colour}/>
      <DescriptionControls mainExtra={subtypeControls} advancedExtra={observationControls} id={garment.id} imageMediaId={garment.preferred_media_id} view={garment.description} draft={descriptionDraft} onChange={next=>{
        if (!Object.keys(descriptionDraft).length) setDescriptionRevision(garment.description!.revision);
        setDescriptionDraft(next);
      }} />

      {tagEdit && <details className="col-span-2 aura-disclosure"><summary>Occasion restrictions (optional)</summary><GarmentSuitabilityFields view={tagEdit} choices={suitabilityChoices} removed={removedAnnotations} onChoice={(key,choice)=>setSuitabilityChoices(current=>({...current,[key]:choice}))} onRemove={index=>setRemovedAnnotations(current=>[...current,index])} />{weddingControl}</details>}
    </fieldset> : <>
    <div className="grid grid-cols-2 gap-2">
      <label className="col-span-2 text-xs font-bold">Name<input required maxLength={100} value={name} onChange={(event) => setName(event.target.value)} className="mt-1 w-full border-2 border-black p-2 text-sm" /></label>
      <label className="text-xs font-bold">Category<select required value={category} onChange={(event) => setCategory(event.target.value)} className="mt-1 w-full border-2 border-black p-2 text-sm">{(categoryPolicy.data?.allowed_categories ?? []).concat(categoryPolicy.data?.allowed_categories.includes(category) ? [] : [category]).map(value => <option key={value} value={value} disabled={!categoryPolicy.permits(value)}>{value.replaceAll("_", " ")}</option>)}</select></label>
      <label className="text-xs font-bold">Primary colour<input list={`primary-colours-${garment.id}`} maxLength={50} value={colour} onChange={(event) => setColour(event.target.value)} className="mt-1 w-full border-2 border-black p-2 text-sm" /></label>
      {tagEdit && <><datalist id={`primary-colours-${garment.id}`}>{tagEdit.colour_names.map(name=><option key={name} value={name} />)}</datalist><p className="col-span-2 text-xs text-zinc-600">Review the primary colour explicitly. Supported names: {tagEdit.colour_names.join(", ")}. Exact anchors also work; other hex values may be unknown. No approximate conversion is performed.</p></>}
      <label className="text-xs font-bold">Pattern<input maxLength={50} value={pattern} onChange={(event) => setPattern(event.target.value)} className="mt-1 w-full border-2 border-black p-2 text-sm" /></label>
      <label className="text-xs font-bold">Fit<input maxLength={100} value={fit} onChange={(event) => setFit(event.target.value)} className="mt-1 w-full border-2 border-black p-2 text-sm" /></label>
      <label className="col-span-2 text-xs font-bold">Style evidence<select value={styleMode} onChange={(event) => setStyleMode(event.target.value)} className="mt-1 w-full border-2 border-black bg-white p-2 text-sm"><option value="keep">Preserve current value</option><option value="unknown">Unknown</option><option value="empty">No assigned tags (empty set)</option><option value="values">Assigned style tags</option></select></label>
      <p className="col-span-2 text-xs text-zinc-600">{garment.style_confirmation ? "Saving an explicit supported style also records your optional confirmation. Ordinary suggestions can use supported saved styles without it. Preserving the current value creates no new human-review event." : "This backend does not support this confirmation contract. Existing values remain unchanged unless explicitly edited."}</p>
      <label className="col-span-2 text-xs font-bold">Styles (comma-separated)<input value={style} disabled={styleMode === "unknown" || styleMode === "empty"} onChange={(event) => { setStyle(event.target.value); setStyleMode("values"); }} className="mt-1 w-full border-2 border-black p-2 text-sm" /></label>
      <p className="col-span-2 text-xs text-zinc-600">Current style evidence: {currentStyle == null ? "Unknown" : Array.isArray(currentStyle) && currentStyle.length === 0 ? "No assigned tags (empty set)" : asCsv(currentStyle) || "Invalid stored value"}. Unknown means missing evidence; an empty set means no assigned style tags. Unchanged values are preserved.</p>
      <label className="text-xs font-bold">Material<input maxLength={100} value={material} onChange={(event) => setMaterial(event.target.value)} className="mt-1 w-full border-2 border-black p-2 text-sm" /></label>
      <label className="text-xs font-bold">Tags<input disabled={!tagEdit?.editable} value={tags} onChange={(event) => setTags(event.target.value)} className="mt-1 w-full border-2 border-black p-2 text-sm" /></label>
      {tagEdit && <details className="col-span-2 aura-disclosure"><summary>Occasion restrictions (optional)</summary><GarmentSuitabilityFields view={tagEdit} choices={suitabilityChoices} removed={removedAnnotations} onChoice={(key,choice)=>setSuitabilityChoices(current=>({...current,[key]:choice}))} onRemove={index=>setRemovedAnnotations(current=>[...current,index])} /></details>}
      <label className="text-xs font-bold">Colour temperature<select value={temperature} onChange={(event) => setTemperature(event.target.value)} className="mt-1 w-full border-2 border-black bg-white p-2 text-sm"><option value="warm">Warm</option><option value="cool">Cool</option><option value="neutral">Neutral</option></select></label>
      <label className="flex items-center gap-2 self-end border-2 border-black p-2 text-xs font-bold"><input type="checkbox" checked={dominant} onChange={(event) => setDominant(event.target.checked)} />One dominant colour</label>
    </div>{subtypeControls}<details><summary>More garment details (optional)</summary>{observationControls}</details>{weddingControl}
    </>}
    </div><footer className="flex shrink-0 justify-end gap-3 border-t border-slate-200 bg-white px-5 py-4"><button disabled={saving} className="bg-black px-3 py-2 text-xs font-bold text-white disabled:opacity-50">{saving ? "Saving…" : "Save changes"}</button><button type="button" disabled={saving} onClick={()=>closeAction.current()} className="border-2 border-black px-3 py-2 text-xs font-bold">Cancel</button></footer>
  </form></dialog>;
}
