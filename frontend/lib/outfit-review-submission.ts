import type {ReviewView} from "./outfit-review";

export class FeedbackSubmission {
  phase:"idle"|"submitting"|"running"|"checking"="idle";
  private id:string|null=null;
  private accepted=false;
  pending(id?:string){return this.id===id&&this.phase!=="idle";}
  begin(id:string){
    if(this.phase!=="idle")return false;
    this.id=id;this.accepted=false;this.phase="submitting";return true;
  }
  acknowledge(view:ReviewView){this.accepted=true;this.observe(view);}
  observe(view:ReviewView){
    if(!this.pending(view.id))return;
    if(view.state==="reviewing"){this.accepted=true;this.phase="running";}
    else if(this.accepted&&["completed","failed"].includes(view.state))this.finish();
    else if(this.phase!=="submitting")this.phase="checking";
  }
  rejected(status?:number){
    // A lost response/5xx may conceal acceptance. GET status, never retry POST.
    if(status&&status>=400&&status<500&&status!==409)this.finish();
    else this.phase="checking";
  }
  finish(){this.phase="idle";this.accepted=false;this.id=null;}
}

// Stable setter identity scopes the lock to this mounted editor. No additional
// React hook is needed, preserving the live confirmed session during Fast Refresh.
const submissions=new WeakMap<object,FeedbackSubmission>();
export function feedbackSubmissionFor(owner:object){
  let submission=submissions.get(owner);
  if(!submission){submission=new FeedbackSubmission();submissions.set(owner,submission);}
  return submission;
}

export function feedbackErrorGuidance(error:{code:string;message:string}){
  const actions:Record<string,string>={
    OccasionClarification:"Edit the occasion before retrying. It must describe a supported activity without dropping meaningful requirements. Your confirmed clothing is retained.",
    SemanticUnavailable:"Complete the existing local semantic NLP setup before retrying. Your confirmed clothing is retained.",
    PreloadRamUnavailable:"Free optional RAM and confirm GPU availability again before a new attempt. Your confirmed clothing is retained.",
    ResourceSafetyStop:"Wait for the reported resource or competing-work condition to clear before retrying. Your confirmed clothing is retained.",
    ResourceOrRuntimeUnavailable:"Wait for sufficient resources and retry only after this attempt has finished. Your confirmed clothing is retained.",
    InvalidAssessment:"No assessment or score was accepted. Your confirmed clothing is retained; you can use the basic summary.",
  };
  return actions[error.code]??"No accepted review is available from this attempt. Review the error before retrying; your confirmed clothing is retained.";
}
