"use client";
import { garmentTypeSummary } from "@/lib/verified-subtypes";
import { useWearerCategoryEligibility } from "@/lib/wearer-category-eligibility";

import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { ChevronDown, ChevronUp, Heart, Pencil, Plus, Search, Trash2, WandSparkles, X } from "lucide-react";
import Layout from "@/components/Layout";
import GarmentEditModal from "@/components/GarmentEditModal";
import ProtectedImage from "@/components/ProtectedImage";
import {
  createOutfit, deleteGarment, deleteOutfit, getGarmentDependencies, getGarments,
  getOutfitDependencies, getOutfits, updateGarment, updateOutfit, getWardrobeQuota, wardrobeCapacityText, type WardrobeQuota,
  type Garment, type Outfit, type WardrobeSort,
} from "@/lib/api";

const SORT_OPTIONS: { value: WardrobeSort; label: string }[] = [
  { value: "updated_desc", label: "Recently updated" },
  { value: "updated_asc", label: "Oldest updated" },
  { value: "name_asc", label: "Name A–Z" },
  { value: "name_desc", label: "Name Z–A" },
  { value: "favourites", label: "Favourites first" },
];

function OutfitEditor({ outfit, garments, onCancel, onSaved, onError }: { outfit: Outfit; garments: Garment[]; onCancel: () => void; onSaved: () => Promise<void>; onError: (message: string) => void }) {
  const [name, setName] = useState(outfit.name);
  const [description, setDescription] = useState(outfit.description ?? "");
  const [ids, setIds] = useState(outfit.items.map((item) => item.garment_id));
  const [garmentToAdd, setGarmentToAdd] = useState("");
  const [saving, setSaving] = useState(false);
  const byId = useMemo(() => new Map(garments.map((item) => [item.id, item])), [garments]);
  const unused = garments.filter((item) => !ids.includes(item.id) && item.wearer_category_eligibility?.usable !== false);
  const candidate = unused.find((item) => item.id === garmentToAdd);
  const move = (index: number, offset: number) => setIds((current) => {
    const next = [...current];
    [next[index], next[index + offset]] = [next[index + offset], next[index]];
    return next;
  });
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!ids.length) return;
    setSaving(true);
    try { await updateOutfit(outfit.id, { name: name.trim(), description: description.trim(), garment_ids: ids }); await onSaved(); } catch (caught) { onError(caught instanceof Error ? caught.message : "Could not update the outfit."); } finally { setSaving(false); }
  };

  return <form onSubmit={submit} className="mt-4 space-y-3 border-t border-zinc-200 pt-3" aria-label={`Edit ${outfit.name}`}>
    <label className="block text-xs font-bold">Name<input required maxLength={100} value={name} onChange={(event) => setName(event.target.value)} className="mt-1 w-full border-2 border-black p-2 text-sm" /></label>
    <label className="block text-xs font-bold">Description<textarea maxLength={500} value={description} onChange={(event) => setDescription(event.target.value)} className="mt-1 min-h-20 w-full border-2 border-black p-2 text-sm" /></label>
    <fieldset><legend className="text-xs font-bold">Garments and order</legend><div className="mt-1 space-y-1">
      {ids.map((id, index) => <div key={id} className="flex items-center gap-1 border border-zinc-200 p-2 text-xs"><span className="flex-1">{byId.get(id)?.name ?? "Unavailable garment"}</span><button type="button" disabled={index === 0} onClick={() => move(index, -1)} aria-label="Move garment up"><ChevronUp className="h-4 w-4" /></button><button type="button" disabled={index === ids.length - 1} onClick={() => move(index, 1)} aria-label="Move garment down"><ChevronDown className="h-4 w-4" /></button><button type="button" disabled={ids.length === 1} onClick={() => setIds((current) => current.filter((value) => value !== id))} aria-label="Remove garment from outfit"><X className="h-4 w-4" /></button></div>)}
    </div></fieldset>
    {unused.length > 0 && <section aria-label="Preview garment before adding" className="space-y-2 border-2 border-black bg-zinc-50 p-3"><label className="block text-xs font-bold">Add garment<select value={garmentToAdd} onChange={(event) => setGarmentToAdd(event.target.value)} className="mt-1 w-full border-2 border-black bg-white p-2 text-sm"><option value="">Choose a garment…</option>{unused.map((item) => <option key={item.id} value={item.id}>{item.name} — {item.category}</option>)}</select></label>{candidate && <div className="flex gap-3 border border-zinc-300 bg-white p-2"><div className="h-24 w-24 shrink-0 overflow-hidden bg-zinc-200">{candidate.preferred_media_id ? <ProtectedImage mediaId={candidate.preferred_media_id} alt={candidate.name} className="h-full w-full object-cover" /> : <span className="flex h-full items-center justify-center p-2 text-center text-xs text-zinc-500">Image unavailable</span>}</div><div className="min-w-0"><p className="font-bold">{candidate.name}</p><p className="text-sm text-zinc-600">{candidate.category.replaceAll("_", " ")}</p><p className="mt-2 text-xs text-zinc-500">Preview this garment before adding it to the outfit.</p><button type="button" onClick={() => { setIds((current) => [...current, candidate.id]); setGarmentToAdd(""); }} className="mt-2 min-h-10 bg-black px-3 text-xs font-bold text-white">Add this garment</button></div></div>}</section>}
    <div className="flex gap-2"><button disabled={saving || !ids.length} className="bg-black px-3 py-2 text-xs font-bold text-white disabled:opacity-50">{saving ? "Saving…" : "Save changes"}</button><button type="button" onClick={onCancel} className="border-2 border-black px-3 py-2 text-xs font-bold">Cancel</button></div>
  </form>;
}

function OutfitGarments({ outfit, garments }: { outfit: Outfit; garments: Garment[] }) {
  const byId = useMemo(() => new Map(garments.map((garment) => [garment.id, garment])), [garments]);
  return <section className="mt-4 border-t-2 border-black pt-3" aria-label={`Garments in ${outfit.name}`}>
    <p className="text-xs font-black uppercase tracking-wide">Garments in this outfit ({outfit.items.length})</p>
    <ol className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-3">
      {outfit.items.map((item) => {
        const garment = byId.get(item.garment_id);
        const mediaId = garment?.preferred_media_id ?? item.preferred_media_id;
        return <li key={item.garment_id} className="min-w-0 border border-zinc-300 bg-zinc-50 p-2">
          <div className="aspect-square overflow-hidden bg-zinc-200">{mediaId ? <ProtectedImage mediaId={mediaId} alt={item.name} className="h-full w-full object-cover" /> : <span className="flex h-full items-center justify-center p-2 text-center text-xs text-zinc-500">Image unavailable</span>}</div>
          <p className="mt-2 truncate text-xs font-bold" title={item.name}>{item.name}</p>
          <p className="truncate text-[11px] text-zinc-600">{item.category.replaceAll("_", " ")} · {item.role.replaceAll("_", " ")}</p>
        </li>;
      })}
    </ol>
  </section>;
}

function OutfitBuilder({ garments, selectedIds, onToggle, name, onNameChange, description, onDescriptionChange, onCancel, onSubmit, saving }: { garments: Garment[]; selectedIds: string[]; onToggle: (id: string) => void; name: string; onNameChange: (value: string) => void; description: string; onDescriptionChange: (value: string) => void; onCancel: () => void; onSubmit: (event: FormEvent) => void; saving: boolean }) {
  const available = garments.filter((garment) => garment.status === "available" && garment.wearer_category_eligibility?.usable !== false);
  return <form onSubmit={onSubmit} aria-busy={saving} className="space-y-4 border-2 border-black bg-zinc-50 p-4">
    <div className="flex items-start justify-between gap-3"><div><h2 className="font-black">Create outfit from your garments</h2><p className="text-sm text-zinc-600">Choose confirmed, available garments, then give the outfit a name.</p></div><button type="button" onClick={onCancel} className="min-h-10 border-2 border-black px-3 text-xs font-bold">Cancel</button></div>
    <fieldset><legend className="text-sm font-bold">Select garments ({selectedIds.length})</legend><div className="mt-2 grid max-h-80 gap-2 overflow-y-auto sm:grid-cols-2 lg:grid-cols-4">{available.map((garment) => <label key={garment.id} className={`flex cursor-pointer gap-2 border-2 p-2 ${selectedIds.includes(garment.id) ? "border-black bg-white" : "border-zinc-300 bg-zinc-100"}`}><input type="checkbox" checked={selectedIds.includes(garment.id)} onChange={() => onToggle(garment.id)} /><div className="h-14 w-14 shrink-0 overflow-hidden bg-zinc-200">{garment.preferred_media_id && <ProtectedImage mediaId={garment.preferred_media_id} alt="" className="h-full w-full object-cover" />}</div><span className="min-w-0 text-xs"><strong className="block truncate">{garment.name}</strong><span className="block truncate text-zinc-600">{garment.category.replaceAll("_", " ")}</span></span></label>)}</div></fieldset>
    <div className="grid gap-3 sm:grid-cols-2"><label className="text-sm font-bold">Outfit name<input required maxLength={100} disabled={saving} value={name} onChange={(event) => onNameChange(event.target.value)} className="mt-1 min-h-11 w-full border-2 border-black bg-white p-2" placeholder="Outfit name" /></label><label className="text-sm font-bold">Description (optional)<input maxLength={500} disabled={saving} value={description} onChange={(event) => onDescriptionChange(event.target.value)} className="mt-1 min-h-11 w-full border-2 border-black bg-white p-2" placeholder="When or how you wear it" /></label></div>
    <button type="submit" disabled={!selectedIds.length || !name.trim() || saving} className="min-h-11 bg-black px-4 py-3 text-xs font-mono font-black uppercase text-white disabled:opacity-40">{saving ? "Saving outfit…" : "Create outfit"}</button>
  </form>;
}

export default function WardrobePage() {
  const categoryPolicy = useWearerCategoryEligibility();
  const [tab, setTab] = useState<"garments" | "outfits">("garments");
  const [garments, setGarments] = useState<Garment[]>([]);
  const [allGarments, setAllGarments] = useState<Garment[]>([]);
  const [outfits, setOutfits] = useState<Outfit[]>([]);
  const [garmentQuery, setGarmentQuery] = useState("");
  const [garmentCategory, setGarmentCategory] = useState("");
  const [garmentColour, setGarmentColour] = useState("");
  const [garmentStyle, setGarmentStyle] = useState("");
  const [garmentAvailability, setGarmentAvailability] = useState<"available" | "unavailable" | "archived" | "all">("available");
  const [garmentFavourite, setGarmentFavourite] = useState("");
  const [garmentSort, setGarmentSort] = useState<WardrobeSort>("updated_desc");
  const [outfitQuery, setOutfitQuery] = useState("");
  const [outfitCategory, setOutfitCategory] = useState("");
  const [outfitType, setOutfitType] = useState<"" | Outfit["creation_type"]>("");
  const [outfitFavourite, setOutfitFavourite] = useState("");
  const [outfitSort, setOutfitSort] = useState<WardrobeSort>("updated_desc");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [newOutfitName, setNewOutfitName] = useState("");
  const [newOutfitDescription, setNewOutfitDescription] = useState("");
  const [showOutfitBuilder, setShowOutfitBuilder] = useState(false);
  const [editingGarment, setEditingGarment] = useState<string | null>(null);
  const [editingOutfit, setEditingOutfit] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [creatingOutfit, setCreatingOutfit] = useState(false);
  const loadSequence = useRef(0);
  const [quota, setQuota] = useState<WardrobeQuota>();
  const quotaSequence = useRef(0);
  const refreshQuota = useCallback(async () => {
    const sequence = ++quotaSequence.current;
    try { const next = await getWardrobeQuota(); if (sequence === quotaSequence.current) setQuota(next); }
    catch { if (sequence === quotaSequence.current) setQuota(undefined); }
  }, []);
  useEffect(() => {
    const refresh = () => { if (document.visibilityState === "visible") void refreshQuota(); };
    const initial = window.setTimeout(() => void refreshQuota(), 0);
    window.addEventListener("focus", refresh); document.addEventListener("visibilitychange", refresh);
    return () => { window.clearTimeout(initial); window.removeEventListener("focus", refresh); document.removeEventListener("visibilitychange", refresh); };
  }, [refreshQuota]);


  const load = useCallback(async () => {
    const sequence = ++loadSequence.current;
    setLoading(true);
    try {
      const [completeGarments, nextGarments, nextOutfits] = await Promise.all([
        getGarments({includeWearerEligibility: true}),
        getGarments({ includeWearerEligibility: true, colour: garmentColour, style: garmentStyle, availability: garmentAvailability, query: garmentQuery, category: garmentCategory || undefined, favourite: garmentFavourite ? garmentFavourite === "true" : undefined, sort: garmentSort }),
        getOutfits({ query: outfitQuery, category: outfitCategory || undefined, creationType: outfitType || undefined, favourite: outfitFavourite ? outfitFavourite === "true" : undefined, sort: outfitSort }),
      ]);
      if (sequence !== loadSequence.current) return;
      setAllGarments(completeGarments); setGarments(nextGarments); setOutfits(nextOutfits); setError("");
    } catch (caught) { if (sequence === loadSequence.current) setError(caught instanceof Error ? caught.message : "Could not load your wardrobe."); }
    finally { if (sequence === loadSequence.current) setLoading(false); }
  }, [garmentColour, garmentStyle, garmentAvailability, garmentCategory, garmentFavourite, garmentQuery, garmentSort, outfitCategory, outfitFavourite, outfitQuery, outfitSort, outfitType]);

  useEffect(() => { const timer = window.setTimeout(() => void load(), 200); return () => window.clearTimeout(timer); }, [load]);
  const categories = useMemo(() => [...new Set(allGarments.map((garment) => garment.category))].sort(), [allGarments]);
  const garmentFiltersActive = Boolean(garmentColour || garmentStyle || garmentAvailability !== "available" || garmentQuery || garmentCategory || garmentFavourite || garmentSort !== "updated_desc");
  const outfitFiltersActive = Boolean(outfitQuery || outfitCategory || outfitType || outfitFavourite || outfitSort !== "updated_desc");
  const resetGarmentFilters = () => { setGarmentColour(""); setGarmentStyle(""); setGarmentAvailability("available"); setGarmentQuery(""); setGarmentCategory(""); setGarmentFavourite(""); setGarmentSort("updated_desc"); };
  const resetOutfitFilters = () => { setOutfitQuery(""); setOutfitCategory(""); setOutfitType(""); setOutfitFavourite(""); setOutfitSort("updated_desc"); };
  const toggleSelection = (id: string) => setSelectedIds((current) => current.includes(id) ? current.filter((value) => value !== id) : [...current, id]);
  const perform = async (action: () => Promise<void>, success: string) => { try { setError(""); setNotice(""); await action(); setNotice(success); await load(); await refreshQuota(); } catch (caught) { setError(caught instanceof Error ? caught.message : "The request could not be completed."); } };

  const createManualOutfit = async (event: FormEvent) => {
    event.preventDefault();
    if (!newOutfitName.trim() || !selectedIds.length) return;
    setCreatingOutfit(true);
    try { await perform(async () => { await createOutfit(newOutfitName.trim(), selectedIds, newOutfitDescription.trim()); setNewOutfitName(""); setNewOutfitDescription(""); setSelectedIds([]); setShowOutfitBuilder(false); setTab("outfits"); }, "Outfit saved."); }
    finally { setCreatingOutfit(false); }
  };

  const archiveGarment = async (garment: Garment) => {
    try {
      const dependencies = await getGarmentDependencies(garment.id);
      if (!dependencies.can_archive) {
        const outfitNames = dependencies.active_outfits.map((item) => item.name).join(", ");
        setError(`${dependencies.policy}${outfitNames ? ` Remove it from: ${outfitNames}.` : ""}${dependencies.active_visualisations.length ? ` ${dependencies.active_visualisations.length} visualisation(s) are unfinished.` : ""}`);
        return;
      }
      if (window.confirm(`Archive ${garment.name}? It will be removed from your active garment collection.`)) await perform(() => deleteGarment(garment.id), "Garment archived.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Could not check garment dependencies."); }
  };

  const archiveOutfit = async (outfit: Outfit) => {
    try {
      const dependencies = await getOutfitDependencies(outfit.id);
      if (!dependencies.can_archive) { setError(`${dependencies.policy} ${dependencies.active_visualisations.length} visualisation(s) are unfinished.`); return; }
      if (window.confirm(`Archive ${outfit.name}? Its garments will remain in your garment collection.`)) await perform(() => deleteOutfit(outfit.id), "Outfit archived.");
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Could not check outfit dependencies."); }
  };

  return <Layout><div className="space-y-6"><p data-testid="wearer-category-guidance" role="status">Shared account inventory. {categoryPolicy.text} <Link href="/profile" className="underline">Wearer information</Link></p>
    <div className="flex flex-col justify-between gap-4 border-b-4 border-black pb-5 sm:flex-row sm:items-end"><div><p className="font-mono text-[10px] font-black tracking-widest text-zinc-500">DIGITAL WARDROBE</p><h1 className="text-3xl font-black tracking-tight">Your confirmed items</h1><p className="mt-1 text-sm text-zinc-600">Browse garments and outfits, update their details, or archive them after dependency checks.</p></div><div className="flex flex-wrap gap-2">{quota?.remaining === 0 ? <button type="button" disabled className="bg-zinc-200 px-4 py-3 text-xs font-bold">Add from image (wardrobe full)</button> : <Link href="/extract" className="inline-flex min-h-11 items-center justify-center gap-2 bg-black px-4 py-3 text-xs font-mono font-black uppercase text-white"><Plus className="h-4 w-4" /> Add from image</Link>}<button type="button" onClick={() => { setTab("garments"); setShowOutfitBuilder(true); }} className="inline-flex min-h-11 items-center justify-center gap-2 border-2 border-black px-4 py-3 text-xs font-mono font-black uppercase"><Plus className="h-4 w-4" /> Create outfit</button></div></div>
    <section aria-label="Wardrobe capacity" className="rounded-lg border border-slate-200 p-3 text-sm">
      <p role="status" aria-live="polite">{quota ? wardrobeCapacityText(quota) : "Capacity unavailable"}</p>
      <p className="text-xs text-slate-600">Non-archived entries include unavailable items. Pending uploads do not reserve spaces. Archiving a garment releases its space.</p>
      <button type="button" onClick={() => void refreshQuota()} className="mt-1 underline">Refresh capacity</button>
    </section>
    <div className="grid grid-cols-2 border-2 border-black p-1 text-sm font-bold" role="tablist" aria-label="Wardrobe collection"><button type="button" role="tab" aria-selected={tab === "garments"} onClick={() => setTab("garments")} className={`min-h-11 p-2 ${tab === "garments" ? "bg-black text-white" : ""}`}>Garments ({garments.length})</button><button type="button" role="tab" aria-selected={tab === "outfits"} onClick={() => setTab("outfits")} className={`min-h-11 p-2 ${tab === "outfits" ? "bg-black text-white" : ""}`}>Outfits ({outfits.length})</button></div>
    {error && <p role="alert" className="border-2 border-rose-600 bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
    {notice && <p role="status" className="border-2 border-emerald-600 bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p>}

    {tab === "garments" && <>
      {showOutfitBuilder && <OutfitBuilder garments={allGarments} selectedIds={selectedIds} onToggle={toggleSelection} name={newOutfitName} onNameChange={setNewOutfitName} description={newOutfitDescription} onDescriptionChange={setNewOutfitDescription} onCancel={() => setShowOutfitBuilder(false)} onSubmit={createManualOutfit} saving={creatingOutfit} />}
      <div className="grid gap-3 border-2 border-black p-3 sm:grid-cols-2 lg:grid-cols-4"><label className="flex min-h-11 items-center gap-2 border-2 border-black px-3"><Search className="h-4 w-4" aria-hidden="true" /><input value={garmentQuery} onChange={(event) => setGarmentQuery(event.target.value)} className="w-full py-2 text-sm outline-none" placeholder="Search garments" aria-label="Search garments" /></label><select value={garmentCategory} onChange={(event) => setGarmentCategory(event.target.value)} className="min-h-11 border-2 border-black bg-white px-3 py-2 text-sm" aria-label="Filter garments by category"><option value="">All categories</option>{categories.map((value) => <option key={value} value={value}>{value.replaceAll("_", " ")}</option>)}</select><label className="text-xs font-bold">Primary colour<input value={garmentColour} maxLength={50} onChange={(event) => setGarmentColour(event.target.value)} placeholder="Confirmed family or exact colour" className="mt-1 min-h-11 w-full border-2 border-black px-3 text-sm" /></label><label className="text-xs font-bold">Style filter<input value={garmentStyle} maxLength={100} onChange={(event) => setGarmentStyle(event.target.value)} placeholder="Exact stored style" className="mt-1 min-h-11 w-full border-2 border-black px-3 text-sm" /></label><select aria-label="Filter garments by availability" value={garmentAvailability} onChange={(event) => setGarmentAvailability(event.target.value as typeof garmentAvailability)} className="min-h-11 border-2 border-black bg-white px-3 py-2 text-sm"><option value="available">Available</option><option value="unavailable">Unavailable / other active status</option><option value="archived">Archived</option><option value="all">All stored garments</option></select><select value={garmentFavourite} onChange={(event) => setGarmentFavourite(event.target.value)} className="min-h-11 border-2 border-black bg-white px-3 py-2 text-sm" aria-label="Filter garments by favourite"><option value="">All favourites</option><option value="true">Favourites only</option><option value="false">Not favourites</option></select><select value={garmentSort} onChange={(event) => setGarmentSort(event.target.value as WardrobeSort)} className="min-h-11 border-2 border-black bg-white px-3 py-2 text-sm" aria-label="Sort garments">{SORT_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></div>
      <div className="flex min-h-10 items-center justify-between gap-3 text-xs text-zinc-500"><span role="status">{loading ? "Updating garments…" : `${garments.length} garment${garments.length === 1 ? "" : "s"} shown`}</span>{garmentFiltersActive && <button type="button" onClick={resetGarmentFilters} className="inline-flex min-h-10 items-center gap-1 px-2 font-bold text-zinc-700 underline"><X className="h-3.5 w-3.5" aria-hidden="true" /> Clear filters</button>}</div>
      {loading ? <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" role="status" aria-label="Loading garments">{[0, 1, 2].map((item) => <div key={item} className="ui-skeleton aspect-[4/5] rounded-xl" />)}</div> : garments.length ? <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{garments.map((garment) => <article key={garment.id} className="min-w-0 border-2 border-black bg-white p-3 [overflow-wrap:anywhere]" data-garment-id={garment.id}><p className="text-sm">{garment.development_evidence ? `Category: ${garment.category.replaceAll("_", " ")} (synthetic fixture)` : `Garment type: ${garmentTypeSummary(garment.category, garment.verified_subtype)}`}</p><div className="flex aspect-square items-center justify-center overflow-hidden bg-zinc-100">{garment.preferred_media_id ? <ProtectedImage mediaId={garment.preferred_media_id} alt={garment.name} className="h-full w-full object-cover" /> : <span className="text-xs text-zinc-500">No reviewed image</span>}</div><div className="mt-3 flex items-start justify-between gap-3"><label className="flex flex-1 items-start gap-2"><input type="checkbox" disabled={categoryPolicy.blocked || garment.wearer_category_eligibility?.usable === false || garment.status !== "available"} checked={selectedIds.includes(garment.id)} onChange={() => toggleSelection(garment.id)} aria-label={`Select ${garment.name} for outfit`} /><span><strong className="block">{garment.name}</strong>{garment.wearer_category_eligibility && <span data-testid="garment-wearer-availability" className="block text-xs">{garment.development_evidence ? garment.development_evidence.eligible ? "Synthetic development evidence ? eligible for mixed recommendations; normal outfit actions remain unavailable" : `Synthetic development evidence ? unavailable (${garment.development_evidence.reason ?? "unqualified source"})` : garment.wearer_category_eligibility.usable ? "Usable for selected wearer" : "Shared item; not usable for selected wearer"}</span>}<span className="block text-xs">{garment.status ?? "Unknown status"}</span><span className="text-xs text-zinc-500">{garment.category.replaceAll("_", " ")}{garment.primary_colour ? ` · ${garment.primary_colour}` : ""}{garment.pattern ? ` · ${garment.pattern}` : ""}</span>{garment.colour_family_confirmation?.state==="Known"&&<span className="block text-xs text-slate-600">Confirmed colour: {garment.colour_family_confirmation.family}</span>}</span></label><button type="button" disabled={garment.status !== "available"} className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg disabled:opacity-40" onClick={() => void perform(() => updateGarment(garment.id, { is_favourite: !garment.is_favourite }).then(() => undefined), "Favourite updated.")} aria-label={`${garment.is_favourite ? "Remove" : "Add"} ${garment.name} ${garment.is_favourite ? "from" : "to"} favourites`} aria-pressed={garment.is_favourite}><Heart className={`h-5 w-5 ${garment.is_favourite ? "fill-black" : ""}`} /></button></div><div className="mt-3 flex gap-2"><button type="button" disabled={garment.status !== "available"} data-edit-garment onClick={() => setEditingGarment(garment.id)} className="inline-flex min-h-10 items-center gap-1 border-2 border-black px-3 py-1 text-xs font-bold"><Pencil className="h-3 w-3" aria-hidden="true" /> Edit</button><button type="button" disabled={garment.status !== "available"} onClick={() => void archiveGarment(garment)} className="flex h-10 w-10 items-center justify-center border-2 border-black text-rose-700" aria-label={`Archive ${garment.name}`}><Trash2 className="h-4 w-4" /></button></div></article>)}</div> : <p className="border-2 border-dashed border-zinc-400 p-8 text-center text-sm text-zinc-500">No matching garments. Adjust the filters or add a wardrobe image.</p>}
      <form onSubmit={createManualOutfit} aria-busy={creatingOutfit} className="grid gap-3 border-2 border-black bg-zinc-50 p-4 sm:grid-cols-2 sm:items-end"><label className="text-sm font-bold">Create an outfit from {selectedIds.length} selected garment(s)<input required maxLength={100} disabled={creatingOutfit} value={newOutfitName} onChange={(event) => setNewOutfitName(event.target.value)} className="mt-1 min-h-11 w-full border-2 border-black bg-white p-2" placeholder="Outfit name" /></label><label className="text-sm font-bold">Description (optional)<input maxLength={500} disabled={creatingOutfit} value={newOutfitDescription} onChange={(event) => setNewOutfitDescription(event.target.value)} className="mt-1 min-h-11 w-full border-2 border-black bg-white p-2" placeholder="When or how you wear it" /></label><button type="submit" disabled={!selectedIds.length || !newOutfitName.trim() || creatingOutfit} className="min-h-11 bg-black px-4 py-3 text-xs font-mono font-black uppercase text-white disabled:opacity-40 sm:col-span-2">{creatingOutfit ? "Saving outfit…" : "Save outfit"}</button></form>
    </>}

    {tab === "outfits" && <>
      <div className="grid gap-3 border-2 border-black p-3 sm:grid-cols-2 lg:grid-cols-5"><label className="flex min-h-11 items-center gap-2 border-2 border-black px-3"><Search className="h-4 w-4" aria-hidden="true" /><input value={outfitQuery} onChange={(event) => setOutfitQuery(event.target.value)} className="w-full py-2 text-sm outline-none" placeholder="Search outfits" aria-label="Search outfits" /></label><select value={outfitCategory} onChange={(event) => setOutfitCategory(event.target.value)} className="min-h-11 border-2 border-black bg-white px-3 py-2 text-sm" aria-label="Filter outfits by category"><option value="">All categories</option>{categories.map((value) => <option key={value} value={value}>{value.replaceAll("_", " ")}</option>)}</select><select value={outfitType} onChange={(event) => setOutfitType(event.target.value as "" | Outfit["creation_type"])} className="min-h-11 border-2 border-black bg-white px-3 py-2 text-sm" aria-label="Filter outfits by source"><option value="">All sources</option><option value="manual">Manual</option><option value="image_upload">Image upload</option><option value="recommendation">Recommendation</option></select><select value={outfitFavourite} onChange={(event) => setOutfitFavourite(event.target.value)} className="min-h-11 border-2 border-black bg-white px-3 py-2 text-sm" aria-label="Filter outfits by favourite"><option value="">All favourites</option><option value="true">Favourites only</option><option value="false">Not favourites</option></select><select value={outfitSort} onChange={(event) => setOutfitSort(event.target.value as WardrobeSort)} className="min-h-11 border-2 border-black bg-white px-3 py-2 text-sm" aria-label="Sort outfits">{SORT_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></div>
      <div className="flex min-h-10 items-center justify-between gap-3 text-xs text-zinc-500"><span role="status">{loading ? "Updating outfits…" : `${outfits.length} outfit${outfits.length === 1 ? "" : "s"} shown`}</span>{outfitFiltersActive && <button type="button" onClick={resetOutfitFilters} className="inline-flex min-h-10 items-center gap-1 px-2 font-bold text-zinc-700 underline"><X className="h-3.5 w-3.5" aria-hidden="true" /> Clear filters</button>}</div>
      {loading ? <div className="grid gap-4 md:grid-cols-2" role="status" aria-label="Loading outfits">{[0, 1].map((item) => <div key={item} className="ui-skeleton h-44 rounded-xl" />)}</div> : outfits.length ? <div className="grid gap-4 md:grid-cols-2">{outfits.map((outfit) => <article key={outfit.id} className="border-2 border-black bg-white p-4" data-outfit-id={outfit.id}><div className="flex justify-between gap-3"><div><h2 className="font-black">{outfit.name}</h2>{outfit.description && <p className="mt-1 text-sm text-zinc-600">{outfit.description}</p>}<p className="mt-1 text-xs text-zinc-500">{outfit.creation_type.replace("_", " ")} outfit</p></div><button type="button" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg" onClick={() => void perform(() => updateOutfit(outfit.id, { is_favourite: !outfit.is_favourite }).then(() => undefined), "Favourite updated.")} aria-label={`${outfit.is_favourite ? "Remove" : "Add"} ${outfit.name} ${outfit.is_favourite ? "from" : "to"} favourites`} aria-pressed={outfit.is_favourite}><Heart className={`h-5 w-5 ${outfit.is_favourite ? "fill-black" : ""}`} /></button></div><OutfitGarments outfit={outfit} garments={allGarments} /><div className="mt-4 flex flex-wrap gap-2"><Link href={`/try-on?outfit=${outfit.id}`} className="inline-flex min-h-10 items-center gap-1 bg-black px-3 py-2 text-xs font-bold text-white"><WandSparkles className="h-4 w-4" aria-hidden="true" /> Visualise</Link><button type="button" onClick={() => setEditingOutfit(editingOutfit === outfit.id ? null : outfit.id)} className="inline-flex min-h-10 items-center gap-1 border-2 border-black px-3 py-2 text-xs font-bold"><Pencil className="h-3 w-3" aria-hidden="true" /> Edit</button><button type="button" onClick={() => void archiveOutfit(outfit)} className="min-h-10 border-2 border-black px-3 py-2 text-xs font-bold text-rose-700">Archive</button></div>{editingOutfit === outfit.id && <OutfitEditor outfit={outfit} garments={allGarments} onCancel={() => setEditingOutfit(null)} onError={setError} onSaved={async () => { setEditingOutfit(null); setNotice("Outfit updated."); await load(); }} />}</article>)}</div> : <p className="border-2 border-dashed border-zinc-400 p-8 text-center text-sm text-zinc-500">No matching outfits. Adjust the filters or create one from confirmed garments.</p>}
    </>}
  </div>{editingGarment&&allGarments.find(g=>g.id===editingGarment)&&<GarmentEditModal key={editingGarment} garment={allGarments.find(g=>g.id===editingGarment)!} onCancel={()=>setEditingGarment(null)} onSaved={async()=>{await load();setEditingGarment(null);setNotice('Garment updated.');}}/>}</Layout>;
}
