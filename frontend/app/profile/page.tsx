"use client";
import { useWearerCategoryEligibility } from "@/lib/wearer-category-eligibility";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import Layout from "@/components/Layout";
import ClothingPreferencesEditor from "@/components/ClothingPreferencesEditor";
import AttributePreferenceEditor from "@/components/AttributePreferenceEditor";
import { rememberWearer, selectedWearer } from "@/lib/wearer-selection";
import type { AttributePreferenceCapability } from "@/lib/attribute-preferences";
import { ApiError, getWearerProfileDetails, saveWearerProfileDetails, type WearerProfileDetails, getAttributePreferenceCapabilities } from "@/lib/api";
import { createWardrobeProfile, archiveWardrobeProfile, getPreferenceOptions, getProfile, getSelectedWardrobeProfileId, getWardrobeProfiles, setSelectedWardrobeProfileId, updateProfile, type Profile, type PreferenceOptions, type WardrobeProfile } from "@/lib/api";

function WearerDetailsEditor({ wearer, onDirty }: { wearer: WardrobeProfile; onDirty: (key: string, dirty: boolean, busy?: boolean) => void }) {
  const categoryPolicy = useWearerCategoryEligibility(wearer.id);
  const [stored, setStored] = useState<WearerProfileDetails>();
  const [gender, setGender] = useState("");
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [conflict, setConflict] = useState(false);
  const dirty = !!stored && gender !== (stored.gender_identity ?? "");
  useEffect(() => { onDirty("wearer", dirty, busy); return () => onDirty("wearer", false); }, [dirty, busy, onDirty]);
  useEffect(() => {
    let live = true;
    void getWearerProfileDetails(wearer.id).then(next => {
      if (live && next.profile_id === wearer.id) { setStored(next); setGender(next.gender_identity ?? ""); }
    }).catch((error: unknown) => { if (live) { setFailed(true); setMessage(error instanceof Error ? error.message : "Could not load wearer information."); } });
    return () => { live = false; };
  }, [wearer.id]);
  const save = async (event: FormEvent) => {
    event.preventDefault(); if (!stored) return; setBusy(true); setMessage("");
    try {
      const next = await saveWearerProfileDetails(wearer.id, stored.revision, gender.trim().normalize("NFC") || null);
      if (getSelectedWardrobeProfileId() !== wearer.id) return;
      setStored(next); setGender(next.gender_identity ?? ""); setConflict(false); window.dispatchEvent(new Event("wearer-category-policy-changed")); setFailed(false); setMessage("Wearer information saved.");
    } catch (error) { setConflict(error instanceof ApiError && error.status === 409); setFailed(true); setMessage(error instanceof Error ? error.message : "Could not save. Your edits are retained."); }
    finally { setBusy(false); }
  };
  const preset = !gender ? "unspecified" : ["male", "female"].includes(gender) ? gender : "custom";
  return <form onSubmit={save} aria-label="Wearer information" aria-busy={busy} className="space-y-3">
    <h2 className="text-sm font-semibold">Wearer information: {wearer.name}</h2>
    <p className="text-sm">{categoryPolicy.data?.enabled ? "Male excludes skirts and dresses; Female permits all supported categories. Other descriptions require an approved category policy before new work. Shared garments and history are retained." : "Optional information; gender does not change garment filtering or outfit ranking."}</p>
    <fieldset disabled={busy || !stored} className="space-y-3">
      <label className="block font-bold">Gender (optional)<select value={preset} onChange={event => setGender(event.target.value === "unspecified" ? "" : event.target.value === "custom" ? "Self-described" : event.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 p-2"><option value="unspecified">Unspecified</option><option value="male">Male</option><option value="female">Female</option><option value="custom">Self-described</option></select></label>
      {preset === "custom" && <label className="block">Gender description<input maxLength={60} required value={gender} onChange={event => setGender(event.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 p-2" /></label>}
      <div className="flex flex-wrap gap-3"><button disabled={!dirty} className="min-h-11 rounded-xl bg-[#6d335b] px-4 py-2 font-bold text-white disabled:opacity-40">Save changes</button><button type="button" disabled={!dirty} onClick={() => { if (!window.confirm("Discard unsaved wearer information?")) return; setGender(stored?.gender_identity ?? ""); setMessage("Edits cancelled."); setFailed(false); }} className="min-h-11 rounded-xl border border-slate-300 px-4 py-2 disabled:opacity-40">Cancel</button>{conflict && <button type="button" onClick={() => { void getWearerProfileDetails(wearer.id).then(next => { if (getSelectedWardrobeProfileId() === wearer.id) { setStored(next); setConflict(false); setMessage("Latest revision loaded. Your draft is retained."); setFailed(false); } }).catch((error: unknown) => { setFailed(true); setMessage(error instanceof Error ? error.message : "Could not reload."); }); }} className="min-h-11 rounded-xl border border-slate-300 px-4 py-2">Reload latest information</button>}</div>
    </fieldset>
    {message && <p role={failed ? "alert" : "status"}>{message}</p>}
  </form>;
}

export default function ProfilePage() {
  const [profile, setProfile] = useState<Profile>();
  const [name, setName] = useState("");
  const [options, setOptions] = useState<PreferenceOptions>();
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [wardrobes, setWardrobes] = useState<WardrobeProfile[]>([]);
  const [archivedWearers, setArchivedWearers] = useState<WardrobeProfile[]>([]);
  const [newWardrobeName, setNewWardrobeName] = useState("");
  const [creatingWardrobe, setCreatingWardrobe] = useState(false);
  const [archivingWardrobeId, setArchivingWardrobeId] = useState<string>();
  const [attributeCapability, setAttributeCapability] = useState<AttributePreferenceCapability>({ enabled: false });
  useEffect(() => { let live = true; void getAttributePreferenceCapabilities().then(value => { if (live) setAttributeCapability(value); }).catch(() => { /* Existing preferences remain available if P2 capabilities cannot be loaded. */ }); return () => { live = false; }; }, []);
  useEffect(() => {
    let active = true;
    void Promise.all([getProfile(), getPreferenceOptions(), getWardrobeProfiles(), getWardrobeProfiles("archived")]).then(([next, choices, profiles, archived]) => {
      if (!active) return;
      setProfile(next); setName(next.display_name); setOptions(choices);
      setWardrobes(profiles); setArchivedWearers(archived);

    }).catch((error: unknown) => { if (active) { setFailed(true); setMessage(error instanceof Error ? error.message : "Could not load profile."); } }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);
  const pending = useRef<Record<string, { dirty: boolean; busy: boolean }>>({});
  const skipLeaveWarning = useRef(false);
  const onDirty = useCallback((key: string, dirty: boolean, pendingSave = false) => { pending.current[key] = { dirty, busy: pendingSave }; }, []);
  const accountDirty = !!profile && name !== profile.display_name;
  onDirty("account", accountDirty, busy);
  onDirty("new-wearer", !!newWardrobeName.trim(), creatingWardrobe || !!archivingWardrobeId);
  useEffect(() => {
    const hasPending = () => Object.values(pending.current).some(item => item.dirty || item.busy);
    const allowLeave = () => {
      if (!hasPending()) return true;
      if (Object.values(pending.current).some(item => item.busy)) { window.alert("Please wait for the current save to finish."); return false; }
      return window.confirm("Discard unsaved Profile changes?");
    };
    const switchWearer = (event: Event) => { if (!allowLeave()) event.preventDefault(); else skipLeaveWarning.current = true; };
    const unload = (event: BeforeUnloadEvent) => { if (!skipLeaveWarning.current && hasPending()) { event.preventDefault(); event.returnValue = ""; } };
    const navigate = (event: MouseEvent) => {
      const anchor = event.target instanceof Element ? event.target.closest("a[href]") as HTMLAnchorElement | null : null;
      if (!anchor || anchor.target === "_blank" || anchor.hasAttribute("download") || anchor.href === window.location.href || anchor.getAttribute("href")?.startsWith("#")) return;
      if (!allowLeave()) { event.preventDefault(); event.stopPropagation(); } else skipLeaveWarning.current = true;
    };
    window.addEventListener("smart-wardrobe-before-wearer-change", switchWearer);
    window.addEventListener("beforeunload", unload);
    document.addEventListener("click", navigate, true);
    return () => { window.removeEventListener("smart-wardrobe-before-wearer-change", switchWearer); window.removeEventListener("beforeunload", unload); document.removeEventListener("click", navigate, true); };
  }, []);
  const save = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setMessage("");
    try { const next = await updateProfile(name.trim()); setProfile(next); setName(next.display_name); setFailed(false); setMessage("Profile updated."); }
    catch (error) { setFailed(true); setMessage(error instanceof Error ? error.message : "Could not save profile. Your edits are retained."); }
    finally { setBusy(false); }
  };
  const createWardrobe = async (event: FormEvent) => {
    event.preventDefault(); setCreatingWardrobe(true); setMessage("");
    try { const editing = selectedWearer(wardrobes); const created = await createWardrobeProfile(newWardrobeName.trim()); if (editing) rememberWearer(editing.id, true); setWardrobes((current) => [...current, created]); setNewWardrobeName(""); window.dispatchEvent(new Event("smart-wardrobe-profiles-changed")); setFailed(false); setMessage(`${created.name} is ready. Select it from the active wearer menu.`); }
    catch (error) { setFailed(true); setMessage(error instanceof Error ? error.message : "Could not create this wardrobe."); }
    finally { setCreatingWardrobe(false); }
  };
  const archiveWardrobe = async (wardrobe: WardrobeProfile) => {
    if (Object.values(pending.current).some(item => item.dirty || item.busy)) { setFailed(true); setMessage("Save or cancel pending changes before archiving a wearer."); return; }
    if (!window.confirm(`Archive wearer “${wardrobe.name}”? Their history, preferences, images and completed visualisations will be retained. Shared garments and outfits stay available. Finish or cancel pending work first.`)) return;
    setArchivingWardrobeId(wardrobe.id); setMessage("");
    try {
      const result = await archiveWardrobeProfile(wardrobe.id);
      const archivedActiveWardrobe = getSelectedWardrobeProfileId() === wardrobe.id;
      setWardrobes((current) => current.filter((item) => item.id !== wardrobe.id));
      setArchivedWearers((current) => [...current, { ...wardrobe, status: "archived", is_default: false }]);
      if (archivedActiveWardrobe) setSelectedWardrobeProfileId(result.next_profile_id);
      window.dispatchEvent(new Event("smart-wardrobe-profiles-changed"));
      setFailed(false); setMessage(`${wardrobe.name} was archived. Shared inventory and historical records were retained.`);
      if (archivedActiveWardrobe) window.setTimeout(() => window.location.reload(), 250);
    } catch (error) { setFailed(true); setMessage(error instanceof Error ? error.message : "Could not archive this wearer."); }
    finally { setArchivingWardrobeId(undefined); }
  };
  const activeWearer = selectedWearer(wardrobes);
  return <Layout><div className="mx-auto max-w-4xl space-y-5" aria-busy={loading}>
    <h1 className="text-2xl font-bold tracking-tight">Your profile</h1>
    {message && <p role={failed ? "alert" : "status"} className="rounded-xl border border-slate-300 p-3">{message}</p>}
    {loading && <p role="status">Loading profile…</p>}
    {profile && options && <>
      <form onSubmit={save} aria-label="Account information" className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
        <h2 className="text-lg font-bold">Account information</h2>
        <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm font-bold">Display name<input required maxLength={100} value={name} disabled={busy} onChange={(event) => setName(event.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 p-2" /></label>
        <label className="block text-sm font-bold">Email<input readOnly value={profile.email} className="mt-1 w-full rounded-xl border border-slate-200 bg-zinc-100 p-2" /></label></div>
        <div className="flex flex-wrap gap-3"><button disabled={busy || !name.trim() || !accountDirty} className="min-h-11 rounded-xl bg-[#6d335b] px-4 py-2 font-bold text-white disabled:opacity-40">Save changes</button><button type="button" disabled={busy || !accountDirty} onClick={() => { if (!window.confirm("Discard unsaved account changes?")) return; setName(profile.display_name); setFailed(false); setMessage("Edits cancelled."); }} className="min-h-11 rounded-xl border border-slate-300 px-4 py-2 disabled:opacity-40">Cancel</button></div>
      </form>
      <section aria-labelledby="wearer-heading" className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6"><div><h2 id="wearer-heading" className="text-lg font-bold">Wearer management and information</h2><p className="mt-1 text-sm text-zinc-600">Shared wardrobe, separate preferences and history.</p></div><p className="rounded-xl bg-[#f5eaf1] px-3 py-2 text-sm font-semibold text-[#6d335b]">{activeWearer ? `Editing wearer: ${activeWearer.name}` : "Choose the intended wearer in the Active wearer menu."}</p>{activeWearer && <WearerDetailsEditor key={activeWearer.id} wearer={activeWearer} onDirty={onDirty} />}<details className="border-t border-slate-200 pt-3"><summary className="cursor-pointer text-sm font-semibold">Manage wearers</summary><ul className="space-y-2">{wardrobes.map((wardrobe) => <li key={wardrobe.id} className="flex flex-wrap items-center justify-between gap-3 border border-zinc-200 p-3"><span className="font-semibold">{wardrobe.name}{wardrobe.is_default ? " (default)" : ""}</span><button type="button" disabled={wardrobes.length === 1 || archivingWardrobeId !== undefined} onClick={() => void archiveWardrobe(wardrobe)} className="min-h-10 border-2 border-rose-700 px-3 text-sm font-bold text-rose-700 disabled:cursor-not-allowed disabled:opacity-40">{archivingWardrobeId === wardrobe.id ? "Archiving…" : "Archive wearer"}</button></li>)}</ul>{wardrobes.length === 1 && <p className="text-xs text-zinc-600">Create another wearer before archiving this one, so the account always retains an active wearer.</p>}<form onSubmit={createWardrobe} className="flex flex-wrap gap-2"><label className="sr-only" htmlFor="new-wardrobe-name">New wearer name</label><input id="new-wardrobe-name" required maxLength={60} value={newWardrobeName} disabled={creatingWardrobe} onChange={(event) => setNewWardrobeName(event.target.value)} placeholder="e.g. Alex" className="min-h-11 flex-1 rounded-xl border border-slate-300 px-3" /><button disabled={creatingWardrobe || !newWardrobeName.trim()} className="min-h-11 rounded-xl bg-[#6d335b] px-4 py-2 font-bold text-white disabled:opacity-40">Add wearer</button></form>
      {archivedWearers.length > 0 && <section className="rounded-xl border border-slate-300 p-4"><h2 className="font-bold">Archived wearers</h2><p className="text-sm">Records are retained. Archived wearers cannot start new work.</p><ul>{archivedWearers.map((wearer) => <li key={wearer.id} className="mt-2"><span>{wearer.name} — Archived</span> <a className="underline" href={`/history?view=historical&wearer_profile_id=${encodeURIComponent(wearer.id)}`}>Recommendation history</a> · <a className="underline" href={`/extract/results?view=historical&wearer_profile_id=${encodeURIComponent(wearer.id)}`}>Processing history</a></li>)}</ul></section>}
      </details></section>
      <section aria-labelledby="preferences-heading" className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6"><div><h2 id="preferences-heading" className="text-lg font-bold">Clothing preferences</h2><p className="mt-1 text-sm text-slate-600">{activeWearer ? `Optional choices for ${activeWearer.name}. Select as many as you like.` : "Choose the intended wearer to edit their preferences."}</p></div>
      {attributeCapability.enabled ? activeWearer ? <AttributePreferenceEditor key={activeWearer.id} wearerId={activeWearer.id} wearerName={activeWearer.name} capability={attributeCapability} /> : <p role="status">Choose the intended wearer in Active wearer to edit soft preferences.</p> : activeWearer ? <ClothingPreferencesEditor key={activeWearer.id} wearerId={activeWearer.id} options={options} onDirty={onDirty} /> : <p>Choose the intended wearer to edit preferences.</p>}
      </section>
      <p className="text-xs text-zinc-600">Your profile, wardrobe and preferences are private to your account. Your sign-in email cannot be changed here.</p>
    </>}
  </div></Layout>;
}
