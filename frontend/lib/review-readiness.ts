export type ReviewReadiness = {
  active:boolean;photo:boolean;question:string;expired:boolean;garmentCount:number;
  manual:boolean;annotated:boolean;real:boolean;duplicatedMask:boolean;inapplicable:boolean;
  mode:string;unexposed:boolean;typesReviewed:boolean;withOccasion:boolean;
  occasionConfirmed:boolean;occasion:string;requestReady:boolean;
};
export function reviewReady(v:ReviewReadiness):boolean {
  return !v.duplicatedMask && !v.inapplicable && (!v.expired || v.active && !v.photo)
    && (v.active || v.photo) && (v.active || !!v.question.trim()) && v.garmentCount>0
    && v.manual && v.annotated && v.real && (v.mode==='quick' || v.unexposed)
    && (v.mode!=='quick' || v.typesReviewed)
    && (v.mode!=='quick' || !v.withOccasion || v.occasionConfirmed && (!!v.occasion.trim() || v.requestReady));
}
