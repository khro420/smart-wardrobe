/** Presentation only. Never modifies retained Student 1 output. */
export const applicableAttribute=(field:string,role:string):boolean|null=>{
  if(role==="unknown")return null;
  if(["neckline","sleeve_length","sleeve_state"].includes(field))return ["upper","outerwear","one_piece"].includes(role);
  return ["pattern","style","colours","silhouette"].includes(field)?true:null;
};
export function attributeSuggestions(role:string,source:Record<string,unknown>){
  const heads=source.fashionpedia_visible_attributes;
  if(!heads||typeof heads!=="object"||Array.isArray(heads))return [];
  return Object.entries(heads).map(([field,prediction])=>({field,prediction,applicable:applicableAttribute(field,role),confirmed:false}));
}
