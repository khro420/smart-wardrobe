"use client";
import type {ColourFamilyView} from '@/lib/api';

export default function ColourFamilyConfirmation({view,value,onChange,exactColour}:{view?:ColourFamilyView;value:string|undefined;onChange:(value:string)=>void;exactColour?:string|null}){
 if(!view)return null;
 const selected=value??(view.state==='Known'?view.family??'':'');
 return <fieldset className="space-y-2 rounded-xl border border-slate-200 p-3"><legend className="px-1 text-sm font-semibold">Colour family</legend>
   <p className="text-sm text-slate-600">{view.state==='Known'?`You confirmed ${view.family}.`:view.state==='Unknown'?'You left the colour family Unknown. It is not inferred from the image.':view.state==='Stale'?'The earlier colour confirmation needs reviewing after a garment change.':view.state==='Malformed'?'The saved confirmation is inconsistent. It has not been used.':'No owner-confirmed colour family is recorded.'}</p>
   <label className="block text-sm">Confirmed colour family<select aria-label="Confirmed colour family" className="mt-1 min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3" value={selected} disabled={view.state==='Malformed'} onChange={e=>onChange(e.target.value)}><option value="">Unknown / I cannot confirm</option>{view.options.map(f=><option key={f} value={f}>{f}</option>)}</select></label>
   <button type="button" disabled={view.state==='Malformed'} onClick={()=>onChange('')} className="text-xs text-slate-600 underline">Keep colour family Unknown</button>
   <p className="text-xs text-slate-500">Selecting a family and saving records your decision. The exact image colour ({exactColour||'Unknown'}) and palette stay unchanged. Image estimates are not owner confirmation.</p>
   {value!==undefined&&<p role="status" className="text-xs text-[#6d335b]">{value?`${value} will be confirmed when you save.`:'The colour family will remain Unknown when you save.'}</p>}
 </fieldset>;
}
