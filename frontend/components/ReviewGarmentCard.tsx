"use client";
import {useState} from "react";
import {CATEGORIES,FACTS,ROLES,pretty,type Fact} from "@/lib/outfit-review";
import type {ClothesExtraction,PilotGarment} from "@/lib/outfit-review-pilot";
import {applicableAttribute,attributeSuggestions} from "@/lib/review-attribute-applicability";
import {Highlight} from "./PilotClothesExtraction";

type Support=NonNullable<ClothesExtraction['proposals']>['supporting'][number];
const field="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm";
export default function ReviewGarmentCard({garment:g,index,photo,extraction,support,onChange,onRemove}:{garment:PilotGarment;index:number;photo:string;extraction:ClothesExtraction|null;support?:Support;onChange:(g:PilotGarment)=>void;onRemove:()=>void}){
  const [colour,setColour]=useState("");
  const suggestions=extraction?.editable_suggestions?.rows.find(row=>row.garment_id===g.id)?.palette??[];
  const palette=support?.extracted_palette?.palette??support?.source_pixel_palette?.palette??[];
  const predicted=attributeSuggestions(g.role,support?.unmapped_attributes??{});
  function fact(name:string,value:string){onChange({...g,[name]:{state:value?"observed":"unknown",values:value?[value]:[]}});}
  function colours(values:string[]){onChange({...g,colours:{state:values.length?"observed":"unknown",values}});}
  return <article aria-label={`Clothing item ${index+1}`} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
    <div className="flex items-center justify-between gap-3"><h3 className="font-semibold">{pretty(g.category)} <span className="text-sm font-normal text-slate-500">· item {index+1}</span></h3><button className="text-sm text-rose-700 underline" onClick={onRemove} aria-label={`Remove clothing item ${index+1}`}>Remove</button></div>
    <div className="mt-3 grid gap-4 sm:grid-cols-[140px_1fr]">
      <div>{support&&extraction?<Highlight path={`/photos/${photo}/extraction/${extraction.binding.request_id}/items/${g.id}/crop`} label={`Clothing crop ${index+1}`}/>:<p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-500">{photo?'Added manually · check the original photo.':'Added manually.'}</p>}
        {support&&<p className="mt-2 text-xs text-slate-500">Detected: {support.detector_class.replaceAll('_',' ')}</p>}</div>
      <div className="space-y-3">
        <label className="block text-sm font-medium">Clothing type<select aria-label={`Clothing type ${index+1}`} className={field} value={g.category} onChange={e=>{const role=ROLES[e.target.value]??"unknown";onChange({...g,category:e.target.value,role,...(!['upper','outerwear','one_piece','unknown'].includes(role)?{sleeve_length:{state:'unknown',values:[]},sleeve_state:{state:'unknown',values:[]}}:{})});}}>{CATEGORIES.map(v=><option key={v} value={v}>{pretty(v)}</option>)}</select></label>
        <div><p className="text-sm font-medium">Colours</p>
          {!!palette.length&&<div className="my-2 flex flex-wrap gap-2" aria-label={`Detected palette ${index+1}`}>{palette.map((p,n)=>{
            const family=suggestions[n]?.suggested_family,alternatives=suggestions[n]?.alternatives??[];
            return <span key={n} className="rounded-lg border border-slate-200 p-1.5 text-xs" title={`${p.hex} · ${Math.round(p.percentage*100)}% of masked pixels${alternatives.length?' · possible '+alternatives.join(' / '):''}`}><span className="mb-1 block h-6 w-10 rounded border" style={{backgroundColor:p.hex}}/><button type="button" disabled={!family||g.colours.values.length>=4&&!g.colours.values.includes(family)} aria-label={`Palette suggestion ${index+1}-${n+1}${family?' '+family:''}`} className="disabled:cursor-default" onClick={()=>{if(family&&!g.colours.values.includes(family))colours([...g.colours.values,family]);}}>{family??(alternatives.length?alternatives.join(' / ')+'?':'Name unknown')} · {Math.round(p.percentage*100)}%</button></span>;
          })}</div>}
          <div className="flex flex-wrap gap-2">{g.colours.values.map(v=><button key={v} className="rounded-full bg-purple-50 px-3 py-1 text-sm text-purple-950" aria-label={`Remove ${v} from item ${index+1}`} onClick={()=>colours(g.colours.values.filter(c=>c!==v))}>{pretty(v)} ×</button>)}{g.colours.state==='unknown'&&<span className="text-sm text-slate-500">Unknown</span>}{g.colours.state==='uncertain'&&<span className="text-xs text-amber-800">Possible colours · confirm by choosing or editing them</span>}</div>
          <div className="mt-2 flex gap-2"><select aria-label={`Add colour to item ${index+1}`} className={field} value={colour} onChange={e=>{setColour('');if(e.target.value&&!g.colours.values.includes(e.target.value))colours([...g.colours.values,e.target.value]);}}><option value="">Add or correct a colour…</option>{FACTS.colours.map(v=><option key={v} value={v}>{pretty(v)}</option>)}</select><button className="whitespace-nowrap text-xs underline" onClick={()=>colours([])}>Leave colours Unknown</button></div>
          {!!palette.length&&<p className="mt-1 text-xs text-slate-500">Suggestions from masked pixels may include nearby clothing. Remove colours you cannot see on this item.</p>}
        </div>
        <div className="grid gap-3 sm:grid-cols-2">{(['pattern','style','sleeve_length','sleeve_state'] as const).filter(name=>applicableAttribute(name,g.role)===true).map(name=>{
          const value=g[name]??{state:'unknown',values:[]};
          return <label key={name} className="text-sm">{name==='sleeve_state'?'Sleeves worn':pretty(name)}<select aria-label={`${pretty(name)} for item ${index+1}`} className={field} value={value.values.length===1?value.values[0]:value.values.length?'__multiple':''} onChange={e=>fact(name,e.target.value)}><option value="">Unknown / not checked</option>{value.values.length>1&&<option value="__multiple" disabled>Possibilities: {value.values.join(' / ')}</option>}{FACTS[name].map(v=><option key={v} value={v}>{pretty(v)}</option>)}</select>{value.state==='uncertain'&&<small className="text-amber-800">Choose only what you can confirm.</small>}</label>;
        })}</div>
        {predicted.filter(v=>v.applicable===true&&!['pattern','sleeve_length','sleeve_state','style'].includes(v.field)).map(v=><p key={v.field} className="text-xs text-slate-500">{v.field==='silhouette'?'Shape label':pretty(v.field)} suggestion: {String((v.prediction as {value?:unknown})?.value??'Unknown')}. Not a fit measurement or a confirmed assessment fact.</p>)}
        {support&&<p className="text-xs text-slate-500">Detected values are suggestions. Your final confirmation accepts the visible values you keep. Materials are not identified here.</p>}
        <button className="text-xs underline" onClick={()=>onChange({...g,pattern:{state:'unknown',values:[]},style:{state:'unknown',values:[]},sleeve_length:{state:'unknown',values:[]},sleeve_state:{state:'unknown',values:[]}})}>Leave optional details Unknown</button>
      </div>
    </div>
  </article>;
}
