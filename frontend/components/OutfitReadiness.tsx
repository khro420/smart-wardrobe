"use client";
import {useRef,useState} from "react";
import {ApiError} from "@/lib/api";
import {useReviewTransport} from "@/lib/outfit-review-pilot";

const copy={
  ready:["Ready for extraction","The sampled resources meet the current admission policy. Extraction will independently repeat every check."],
  gpu_activity:["GPU activity detected","Measured GPU activity exceeds the current near-idle policy. Ordinary browser, editor or desktop rendering can trigger this result even with zero model jobs. Safe coexistence with the full extraction pipeline has not yet been measured; this result does not prove another AI model is running."],
  insufficient_ram:["Insufficient available RAM","Free optional memory or defer extraction. The 8 GiB preload requirement is unchanged."],
  insufficient_vram:["Insufficient available GPU memory","Wait for other GPU work to finish. Do not bypass the current GPU-memory floor."],
  conflicting_processing:["Conflicting AI processing","Wait for processing, try-on or other model work to finish. An existing inference lock or evaluation lease can also prevent admission."],
  unable_to_verify:["Unable to verify readiness","The required resource, identity or monitoring checks could not be completed. Do not infer readiness from missing readings. Check backend availability and monitoring, then request another check manually."],
} as const;
type Status=keyof typeof copy;
type Result={version:string;activity_policy?:string;status:Status;ready:boolean;checked_at:number;informational_only:true;resources_reserved:false;attempt_consumed:false;extraction_rechecks:true;
  checks:{ram:{met:boolean|null;available_gib:number|null;required_gib:number};gpu_memory:{met:boolean|null;free_mib:number|null;required_mib:number};jobs:{met:boolean|null;active_count:number|null};coordination:{met:boolean|null};quiet_gpu:{met:boolean|null;consecutive:number;required:number}};
  diagnostics:{contributors:{pid:number;name:string|null;scope:string;engine:string;percent:number}[]}};
const state=(met:boolean|null)=>met===null?"Not verified":met?"Met":"Not met";
export default function OutfitReadiness(){
  const {request}=useReviewTransport();const pending=useRef(false);
  const [busy,setBusy]=useState(false),[result,setResult]=useState<Result|null>(null),[error,setError]=useState("");
  async function check(){if(pending.current)return;pending.current=true;setBusy(true);setError("");setResult(null);
    try{const value=await request<Result>("/readiness");
      if(!["student1-readiness-e18-3-0.1.0","student1-review-readiness-1.0.0"].includes(value?.version)||!(value.status in copy)||!value.checks||value.resources_reserved!==false||value.attempt_consumed!==false||value.extraction_rechecks!==true)throw new Error("Invalid readiness response");
      setResult(value);
    }catch(e){setError(e instanceof ApiError&&e.status===404?"Load the updated backend to use this readiness action.":e instanceof ApiError&&e.status===401?"Sign in to check this computer's readiness.":"The backend could not provide a verified readiness result. Check its availability and monitoring; no extraction was requested.");}
    finally{pending.current=false;setBusy(false);}}
  return <section aria-label="System readiness" className="space-y-3 rounded-2xl border border-[#ead7e2] bg-[#faf5f8] p-5 text-sm text-slate-700">
    <h2 className="font-semibold text-slate-900">Before extracting clothes</h2>
    <p className="text-slate-500">Check available resources without using your photo’s extraction attempt.</p>
    <button className="aura-button-secondary" disabled={busy} onClick={check}>Check system readiness</button>
    {busy&&<p role="status">Checking system readiness. This may take up to about 20 seconds; no model is being loaded.</p>}
    {error&&<div role="alert"><h3 className="font-semibold">Unable to verify readiness</h3><p>{error}</p></div>}
    {result&&<div role="status" className="space-y-2"><h3 className="font-semibold">{copy[result.status][0]}</h3><p>{result.activity_policy==="monitored_desktop_v1"&&result.status==="gpu_activity"?"Active compute or activity on an unclassified GPU engine was detected. Wait for other GPU work to finish; do not bypass the monitoring checks.":copy[result.status][1]}</p>
      <details className="aura-disclosure"><summary>Resource readings</summary><ul className="mt-3 list-disc space-y-1 pl-5">
        <li>Available RAM: {result.checks.ram.available_gib??"Unknown"} GiB; minimum {result.checks.ram.required_gib} GiB. {state(result.checks.ram.met)}.</li>
        <li>Free VRAM: {result.checks.gpu_memory.free_mib??"Unknown"} MiB; minimum {result.checks.gpu_memory.required_mib} MiB. {state(result.checks.gpu_memory.met)}.</li>
        <li>Model jobs: {result.checks.jobs.active_count??"Unknown"} recorded active jobs. {state(result.checks.jobs.met)}.</li>
        <li>Inference coordination idle: {state(result.checks.coordination.met)}.</li>
        <li>{result.activity_policy==="monitored_desktop_v1"?"GPU monitoring":"GPU quietness"}: {result.checks.quiet_gpu.consecutive}/{result.checks.quiet_gpu.required} consecutive valid {result.activity_policy==="monitored_desktop_v1"?"monitored":"quiet"} intervals. {state(result.checks.quiet_gpu.met)}.</li>
      </ul></details>
      <p>Snapshot at {new Date(result.checked_at*1000).toLocaleTimeString()}. No resources reserved; no extraction attempt used. Extraction always rechecks independently.</p>
      {process.env.NODE_ENV!=="production"&&!!result.diagnostics?.contributors?.length&&<details><summary>Readiness technical details</summary><p>Measured process/engine activity, not proof of model execution. A name is shown only when the process creation identity matched.</p><ul>{result.diagnostics.contributors.map((c,i)=><li key={i}>PID {c.pid}, {c.name??"name not verified"}, {c.scope}, engine {c.engine}: {c.percent.toFixed(3)}%.</li>)}</ul></details>}
    </div>}
  </section>;
}
