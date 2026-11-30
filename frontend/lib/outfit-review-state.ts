import {itemLabel,issueMessage,type Prediction,type ReviewView} from "./outfit-review";

export function reviewIssueDescriptions(issues:string[],prediction:Prediction):string[]{
  return [...new Set(issues.map(issue=>{
    const split=issue.lastIndexOf(":"),id=split<0?null:issue.slice(0,split),code=issue.slice(split+1);
    const index=prediction.items.findIndex(item=>item.id===id);
    const subject=index<0?"":`Garment ${index+1} (${itemLabel(prediction.items[index])}): `;
    const message=code==="region_outside_person"
      ?"The clothing highlight extends outside the selected person's highlight. Adjust the person highlight to include their visible clothing, or correct this garment's highlight, then save."
      :issueMessage(issue);
    return subject+message;
  }))];
}

// UI explanations only. Server confirmation, revision and source validation
// remain authoritative; an incomplete correction may still be saved for review.
export function reviewControls(view:ReviewView,dirty:boolean,reviewed:boolean,busy:boolean,active:boolean,unavailable:boolean,remaining:number){
  const common=unavailable?"This temporary review is unavailable. Upload the photo again.":
    remaining<=0?"The temporary review time has elapsed. It must still be valid on the server before corrections can be saved or confirmed.":
    busy?"Wait for the current request to finish.":active?"Wait for analysis or feedback to finish.":
    !view.revision?"The analyzed inventory has no saved revision yet.":null;
  const saveReason=common??(!dirty?"No unsaved corrections. Your current changes are already saved.":null);
  const confirmReasons=common?[common]:view.confirmed?["Outfit details are already confirmed."]:[
    ...(dirty?["Save your corrections first so the server can check the updated inventory."]:[]),
    ...(view.prediction?reviewIssueDescriptions(view.issues,view.prediction):["Analyze the photo before confirming clothing."]),
    ...(!reviewed?["Check the inventory-review checkbox after reviewing the saved details."]:[]),
  ];
  return {saveDisabled:saveReason!==null,saveReason,confirmDisabled:confirmReasons.length>0,confirmReasons};
}
