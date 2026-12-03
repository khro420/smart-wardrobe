"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

/** Real routes preserve direct links and browser history; no generation actions. */
export default function AssistantNavigation() {
  const history = usePathname().startsWith("/history");
  return <nav aria-label="Outfit Assistant navigation" className="mb-6 flex w-fit gap-1 rounded-2xl border border-slate-200 bg-white p-1">
    {([{ label: "Assistant", href: "/assistant", active: !history }, { label: "History", href: "/history", active: history }]).map(tab =>
      <Link key={tab.href} href={tab.href} prefetch={false} aria-current={tab.active ? "page" : undefined} className={`min-h-11 rounded-xl px-5 py-3 text-sm font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#6d335b] ${tab.active ? "bg-[#f5eaf1] text-[#6d335b]" : "text-slate-600 hover:bg-slate-50"}`}>{tab.label}</Link>)}
  </nav>;
}
