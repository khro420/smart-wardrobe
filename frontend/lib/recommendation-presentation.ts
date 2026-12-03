import type { RecommendationEvidenceAssessment } from "./api";

/** Presentation only: the server's captured decision remains authoritative. */
export function assessmentCopy(value?: RecommendationEvidenceAssessment) {
  if (!value || !["recommendation-evidence-assessment-1.0.0","recommendation-evidence-assessment-1.0.1","recommendation-evidence-assessment-1.1.0"].includes(value.version)) return null;
  const target=value.target?.replaceAll("_"," ");
  const copies:Record<string,{title:string;text:string}>={
    request_facts_satisfied:{title:"Matches your requirements",text:"These pieces meet the clothing requirements in your request."},
    ranked_combination:{title:"Selected from your wardrobe",text:"Chosen from your available wardrobe using the clothing details and preferences you’ve saved."},
    context_requirements_only:{title:"Request conditions checked",text:"These pieces meet the recorded conditions for your request. Their appearance for the occasion still needs your judgment."},
    appearance_unknown:{title:"Style match uncertain",text:"This combination meets the checked conditions, but there isn’t enough saved style information to assess the look you want."},
    recorded_target_match:{title:value.target_authority === "prototype_convention" ? "Matches the suggested style" : "Matches your requested style",text:target?`The main pieces have saved style labels matching the ${target} look.`:value.explanation},
    ranking_tradeoff:{title:"Better overall combination",text:"Another combination is closer to your requested style. This outfit ranked higher overall when compatibility and preferences were considered."},
    available_style_compromise:{title:"Closest available style",text:target?`The fully checked outfits don’t exactly match the ${target} look. This is a compromise, rather than a confirmed match for your occasion.`:value.explanation},
    required_evidence_missing:{title:"Some clothing details need checking",text:"Your wardrobe doesn’t have enough confirmed information to check every requirement. Review the missing details or edit your request."},
    no_required_match:{title:"No matching outfit found",text:"No complete outfit meets all your requirements. Edit your request or check the clothes available in your wardrobe."},
  };
  const result=copies[value.kind]??{title:"Assessment unavailable",text:"A supported assessment was not recorded for this result."};
  return {...result,text:[result.text,...(value.assumptions??[])].join(" ")};
}

export function conciseNotice(message:string) {
  // Shorten service explanations, never interpret or modify the user's text.
  if (/not enough available RAM|insufficient.*memory/i.test(message)) return "There isn’t enough free memory to finish. Free some optional apps or tabs, then try again. Your request is kept.";
  if (/No complete outfit has enough usable|No reliable outfit could be established|required garment details.*cannot be verified/i.test(message)) return "Some clothing details are missing or need checking. Review them in My wardrobe, or edit your request. Your requirements haven’t been relaxed.";
  return message.match(/^.*?[.!?](?=\s|$)/)?.[0]??message;
}
