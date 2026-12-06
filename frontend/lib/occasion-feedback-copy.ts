/** E14C wording only. Never mutates or recalculates the server assessment. */
import type { OccasionFeedback, PilotGarment } from "./outfit-review-pilot";

export const FRIENDLY_OCCASION_COPY_VERSION="occasion-feedback-copy-e14c-0.1.2";
export type FriendlyOccasionCopy={verdict:string;why:string;improvement:string;importantUncertainty:string|null;thingsToKnow:string[]};
const object=(value:unknown):Record<string,unknown>=>value!==null&&typeof value==="object"&&!Array.isArray(value)?value as Record<string,unknown>:{};
const text=(value:unknown)=>typeof value==="string"?value:"";
const styles:Record<string,string>={casual:"casual",smart_casual:"smart-casual",formal:"formal",sporty:"sporty",classic:"classic",minimal:"minimal",streetwear:"streetwear",vintage:"vintage"};
const join=(values:string[])=>values.length<2?(values[0]??"these pieces"):values.slice(0,-1).join(", ")+" and "+values.at(-1);

// Transport/read compatibility only. Decisions and prose remain server-owned.
const requestVersions:Record<string,string>={
  "active-review-request-feedback-1.7.1":"outfit-review-request-1.5.0",
  "active-review-request-feedback-1.7.0":"outfit-review-request-1.5.0",
  "active-review-request-feedback-1.0.0":"outfit-review-request-1.0.0",
  "active-review-request-feedback-1.0.1":"outfit-review-request-1.0.0",
  "active-review-request-feedback-1.1.0":"outfit-review-request-1.0.0",
  "active-review-request-feedback-1.2.0":"outfit-review-request-1.0.0",
  "active-review-request-feedback-1.3.0":"outfit-review-request-1.1.0",
  "active-review-request-feedback-1.4.0":"outfit-review-request-1.2.0",
  "active-review-request-feedback-1.4.1":"outfit-review-request-1.2.1",
  "active-review-request-feedback-1.4.2":"outfit-review-request-1.2.2",
  "active-review-request-feedback-1.4.3":"outfit-review-request-1.2.3",
  "active-review-request-feedback-1.4.4":"outfit-review-request-1.2.4",
  "active-review-request-feedback-1.4.5":"outfit-review-request-1.2.5",
  "active-review-request-feedback-1.4.6":"outfit-review-request-1.2.6",
  "active-review-request-feedback-1.4.7":"outfit-review-request-1.2.7",
  "active-review-request-feedback-1.4.8":"outfit-review-request-1.2.8",
  "active-review-request-feedback-1.4.9":"outfit-review-request-1.2.9",
  "active-review-request-feedback-1.4.10":"outfit-review-request-1.2.10",
  "active-review-request-feedback-1.5.0":"outfit-review-request-1.3.0",
  "active-review-request-feedback-1.5.1":"outfit-review-request-1.3.1",
  "active-review-request-feedback-1.6.2":"outfit-review-request-1.4.0",
  "active-review-request-feedback-1.6.1":"outfit-review-request-1.4.0",
  "active-review-request-feedback-1.6.0":"outfit-review-request-1.4.0",
  "active-review-request-feedback-1.5.2":"outfit-review-request-1.3.2",
};
export function supportedReviewVersions(request:string|undefined,feedback:string|undefined){
  return !!request&&!!feedback&&requestVersions[feedback]===request;
}
const appearanceVersions:Record<string,string>={
  "active-review-request-feedback-1.7.1":"review-consolidated-appearance-1.0.1",
  "active-review-request-feedback-1.7.0":"review-consolidated-appearance-1.0.0",
  "active-review-request-feedback-1.2.0":"review-appearance-heuristics-1.0.0",
  "active-review-request-feedback-1.3.0":"review-appearance-heuristics-1.0.0",
  "active-review-request-feedback-1.4.0":"review-appearance-heuristics-1.1.0",
  "active-review-request-feedback-1.4.1":"review-appearance-heuristics-1.1.1",
  "active-review-request-feedback-1.4.2":"review-appearance-heuristics-1.1.2",
  "active-review-request-feedback-1.4.3":"review-appearance-heuristics-1.2.0",
  "active-review-request-feedback-1.4.4":"review-appearance-heuristics-1.3.0",
  "active-review-request-feedback-1.4.5":"review-appearance-heuristics-1.3.1",
  "active-review-request-feedback-1.4.6":"review-appearance-heuristics-1.3.2",
  "active-review-request-feedback-1.4.7":"review-appearance-heuristics-1.3.3",
  "active-review-request-feedback-1.4.8":"review-appearance-heuristics-1.3.4",
  "active-review-request-feedback-1.4.9":"review-shared-occasion-appearance-1.0.0",
  "active-review-request-feedback-1.4.10":"review-shared-occasion-appearance-1.0.1",
  "active-review-request-feedback-1.5.0":"review-activity-category-appearance-1.0.0",
  "active-review-request-feedback-1.5.1":"review-activity-category-appearance-1.0.1",
  "active-review-request-feedback-1.6.2":"review-activity-category-appearance-1.0.2",
  "active-review-request-feedback-1.6.1":"review-activity-category-appearance-1.0.2",
  "active-review-request-feedback-1.6.0":"review-activity-category-appearance-1.0.2",
  "active-review-request-feedback-1.5.2":"review-activity-category-appearance-1.0.2",
};
function structuredRequestMatches(result:OccasionFeedback){
  const review=object(result.review_assessment);
  return !!requestVersions[result.version]&&review.version===result.version&&object(review.request).version===requestVersions[result.version]
    &&(!["active-review-request-feedback-1.4.0","active-review-request-feedback-1.4.1","active-review-request-feedback-1.4.2","active-review-request-feedback-1.4.3","active-review-request-feedback-1.4.4","active-review-request-feedback-1.4.5","active-review-request-feedback-1.4.6","active-review-request-feedback-1.4.7","active-review-request-feedback-1.4.8","active-review-request-feedback-1.4.9","active-review-request-feedback-1.4.10","active-review-request-feedback-1.5.0","active-review-request-feedback-1.5.1","active-review-request-feedback-1.5.2","active-review-request-feedback-1.6.0","active-review-request-feedback-1.6.1","active-review-request-feedback-1.6.2","active-review-request-feedback-1.7.0","active-review-request-feedback-1.7.1"].includes(result.version)||object(review.appearance_evaluation).version===appearanceVersions[result.version]);
}
export function structuredAppearance(result:OccasionFeedback){
  const evaluation=result.review_assessment?.appearance_evaluation;
  return structuredRequestMatches(result)&&evaluation?.version===appearanceVersions[result.version]?evaluation:undefined;
}

function garmentName(item:PilotGarment,result:OccasionFeedback) {
  let category=item.category;
  // Display only source-provided aliases, never infer sneakers/cargo from colour.
  for(const value of Object.values(object(result.assessment.fixture_references))){
    const ref=object(value),ids=ref.garment_ids,raw=text(object(ref.raw_fixture).category);
    if(Array.isArray(ids)&&ids.length===1&&ids[0]===item.id&&({cargo_pants:"trousers",sneakers:"footwear"} as Record<string,string>)[raw]===category){category=raw;break;}
  }
  return ({t_shirt:"T-shirt",cargo_pants:"cargo trousers",sneakers:"sneakers"} as Record<string,string>)[category]??(category==="unknown"?"garment":category.replaceAll("_"," "));
}

/** Display wording only; the saved assessment and its meaning are unchanged. */
export function naturalOccasionWording(value:string):string {
  return value
    .replace(/recorded ([a-z]+(?:[ -][a-z]+)*) appearance convention/g,"suggested $1 style")
    .replace(/recorded ([a-z]+(?:[ -][a-z]+)*) appearance/g,"suggested $1 style")
    .replace(/recorded appearance convention/g,"suggested style")
    .replace(/recorded appearance aligns with the occasion convention/g,"outfit matches the suggested style for this occasion")
    .replace(/This is an appearance contrast, not proof that the outfit is inappropriate\./g,"This does not mean the outfit is inappropriate.");
}

export function friendlyOccasionCopy(result:OccasionFeedback):FriendlyOccasionCopy {
  if(structuredRequestMatches(result)){
    const p=result.presentation;
    const verdict=p.summary==="The outfit has an appearance contrast to consider for this occasion."
      ?"Your outfit does not fully match the suggested style for this occasion.":naturalOccasionWording(p.summary);
    // A category-level option describes one piece, not a complete outfit fix.
    const improvement=p.improvement.startsWith("If you want the recorded smart-casual appearance, consider ")
      ?p.improvement+" This is one possible change; consider the rest of the outfit too.":p.improvement;
    return {verdict,why:naturalOccasionWording(p.explanation),improvement:naturalOccasionWording(improvement),importantUncertainty:null,thingsToKnow:p.uncertainties};
  }
  if(result.version.startsWith("active-review-request-feedback-"))return {
    verdict:"This review response could not be displayed safely.",why:"The request and assessment versions do not match a supported response format.",
    improvement:"Refresh the page to load the current reviewer. Your recorded outfit details have not been changed.",importantUncertainty:null,
    thingsToKnow:["No new clothing or occasion conclusion has been inferred from an incompatible response."],
  };
  const partial=object((result as OccasionFeedback&{partial_appearance?:unknown}).partial_appearance);
  if(result.version==="active-review-partial-appearance-1.0.0"&&["partial","clarification","requirements_unassessed","not_supported"].includes(text(partial.state))){
    const p=result.presentation;
    return {verdict:p.summary,why:p.explanation,improvement:p.improvement,importantUncertainty:null,thingsToKnow:p.uncertainties};
  }
  const assessment=result.assessment,comparison=object(assessment.appearance_comparison),scenario=object(assessment.scenario);
  const status=text(assessment.styling_assessment),target=styles[text(comparison.target_style)],occasion=text(scenario.occasion).trim();
  const inventory=Array.isArray(assessment.inventory)?assessment.inventory:[];
  const unknownStyles=inventory.some(g=>g.style?.state!=="observed"||!Array.isArray(g.style?.values)||!g.style.values.length);
  const extra=Array.isArray(comparison.unresolved_additional_requirements)&&comparison.unresolved_additional_requirements.length>0;
  const names=join(inventory.map(g=>garmentName(g,result)));
  const things=["Venue acceptance, safety and physical suitability haven't been checked."];
  const uncertainColours=inventory.filter(g=>g.colours?.state!=="observed"||!Array.isArray(g.colours?.values)||g.colours.values.includes("multicoloured"));
  if(uncertainColours.length)things.push("The exact colours of the "+join(uncertainColours.map(g=>garmentName(g,result)))+" still need confirming; the whole colour combination hasn't been assessed.");
  const unknown=(why:string):FriendlyOccasionCopy=>({verdict:"I'm not sure yet.",why,improvement:"Confirm these details before deciding what to change.",importantUncertainty:null,thingsToKnow:things});
  if(!occasion||["unknown","not known","unspecified"].includes(occasion.toLowerCase()))return unknown("Tell me which occasion you're dressing for and the look you want.");
  if(extra||status==="unresolved_stated_requirements")return unknown("Some requirements are unclear, conflicting or still unassessed. Please confirm what the occasion calls for.");
  if(!target||comparison.truth===null||typeof comparison.truth!=="boolean"||!inventory.length)return unknown(unknownStyles?"Some garment styles still need confirming, so I can't tell whether they suit the occasion yet.":"Confirm the look you're aiming for, or any dress code you've been given.");
  const positive=status==="plausible_declared_context_style"||status==="recorded_style_alignment_not_compliance";
  if(positive&&comparison.truth===true){
    if(unknownStyles)return unknown("Some garment styles still need confirming, so I can't give a confident answer yet.");
    return {verdict:status==="plausible_declared_context_style"?"Looks like a good option for the "+target+" look you want.":"It looks consistent with the "+target+" look requested.",
      why:"The "+names+" share the "+target+" look you want for “"+occasion+"”.",
      improvement:"You can keep this combination for that look; there's no clear reason to change a piece based on the details provided.",importantUncertainty:null,thingsToKnow:things};
  }
  if(status==="recorded_requirement_mismatch"&&comparison.truth===false){
    const known=inventory.filter(g=>g.style?.state==="observed"&&Array.isArray(g.style.values)&&g.style.values.length);
    if(!known.length)return unknown("The garment styles still need confirming before I can explain a mismatch.");
    const allCasual=known.length>0&&known.every(g=>g.style.values.length===1&&g.style.values[0]==="casual");
    // Keep differing labels attached to their garments; a pooled union can
    // obscure which piece matches and imply the same styles belong to all.
    const groups=new Map<string,PilotGarment[]>();
    for(const garment of known){const key=[...garment.style.values].sort().join("\0");groups.set(key,[...(groups.get(key)??[]),garment]);}
    const description=[...groups.values()].map((rows,index)=>(index===0?"The ":"the ")+join(rows.map(g=>garmentName(g,result)))+(rows.length===1?" is":" are")+" described as "+join(rows[0].style.values.map(v=>styles[v]??v.replaceAll("_"," ")))).join("; ");
    const suggestions=Array.isArray(assessment.suggestions)?assessment.suggestions:[];
    const suggestion=suggestions.map(object).find(s=>s.kind==="hypothetical_category_level_style_option"&&s.owned_alternative===false&&s.guarantee===false&&inventory.some(g=>g.id===s.garment_id));
    const from=suggestion?inventory.find(g=>g.id===suggestion.garment_id):undefined;
    const alternative=from?({upper:"a shirt",lower:"trousers",footwear:"footwear"} as Record<string,string>)[from.role]:undefined;
    if(alternative)things.push("The suggested alternative is only an option to explore; it hasn't been checked in your wardrobe.");
    return {verdict:allCasual&&(target==="smart-casual"||target==="formal")?"It may be too casual for the "+target+" request.":"It may not match the "+target+" look requested.",
      why:description+". You specified "+target+" for “"+occasion+"”.",
      improvement:from&&alternative?"You could explore "+alternative+" with a "+target+" look instead of the "+garmentName(from,result)+". Check it with the rest of the outfit; one change may not be enough.":"Check the expected look before choosing a replacement; there's no verified alternative to recommend yet.",
      importantUncertainty:unknownStyles?"Some other garment styles still need confirming, so this is only a partial review.":null,thingsToKnow:things};
  }
  return unknown(status==="declared_context_style_not_established"?"The details don't yet establish the look you want for this occasion. Confirm the style you're aiming for before changing anything.":"Some review details are incomplete or inconsistent. Please review them before relying on a verdict.");
}

export function reviewerCapabilitiesMatch(request:string|undefined,assessment:string|undefined){
  // The original structured backend advertised only request 1.0.0. Preserve
  // that explicit legacy shape; modern versions always require an exact pair.
  if(request==="outfit-review-request-1.0.0"&&assessment===undefined)return true;
  return !!request&&!!assessment&&requestVersions[assessment]===request;
}
