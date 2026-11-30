import {test,expect,type Page} from "@playwright/test";
import type {Prediction,ReviewView} from "../lib/outfit-review";
import {reviewControls} from "../lib/outfit-review-state";
import {FeedbackSubmission} from "../lib/outfit-review-submission";
const unknown={state:"unknown" as const,values:[]};
const prediction:Prediction={version:"outfit-review-observation-1.0.0",scene:"single_person",people:[{id:"p1",region:{xyxy:[0,0,1000,1000]}}],target_person_id:"p1",footwear_visibility:"not_visible",items:[{id:"g1",person_id:"p1",region:{xyxy:[100,100,800,900]},category:"dress",category_alternatives:[],role:"one_piece",visibility:"visible",unit:"single",colours:{state:"observed",values:["blue"]},pattern:unknown,sleeve_length:unknown,sleeve_state:unknown}],layering:[],identity_questions:[]};
const blank:ReviewView={id:"temporary-fixture",state:"uploaded",image:{width:128,height:192},revision:null,generation:0,prediction:null,original_prediction:null,issues:[],confirmed:false,result:null,error:null,raw_failed_proposal:null,privacy:"Temporary memory only",expires_in_seconds:900};
const png=Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aX1kAAAAASUVORK5CYII=","base64");

async function setup(page:Page,mode="success"){
  let view=structuredClone(blank),writes=0;
  await page.addInitScript(()=>sessionStorage.setItem("smart_wardrobe_access_token","disposable-browser-fixture"));
  await page.route("**/api/v1/**",async route=>{
    const req=route.request(),path=new URL(req.url()).pathname;
    const send=(json:unknown,status=200)=>route.fulfill({status,json});
    if(!path.includes("outfit-reviews")){
      expect(req.method()).toBe("GET");
      return send(path.includes("activity")?{jobs:[]}:[]);
    }
    if(path.endsWith("/capabilities"))return send({enabled:mode!=="disabled",assets_present:true,ai_feedback:true});
    if(req.method()==="GET"&&path.endsWith("/photo"))return route.fulfill({contentType:"image/png",body:png});
    if(req.method()==="GET")return send(view);
    writes++;
    if(req.method()==="DELETE")return route.fulfill({status:204});
    if(path.endsWith("/analyze")){
      expect(req.postDataJSON().gpu_available).toBe(true);
      if(mode==="failure")view={...view,state:"failed",error:{code:"ModelUnavailable",message:"The pinned model is unavailable."}};
      else {
        const value=structuredClone(prediction);
        if(mode==="numeric"||mode==="normalized"||mode.startsWith("reasoned")){
          value.version="outfit-review-observation-1.1.0";value.feet_observation="bare_feet_visible";
          value.items[0].style={state:"observed",values:["casual"]};value.items[0].pattern={state:"observed",values:["plain"]};
        }
        if(mode==="socks"){
          value.version="outfit-review-observation-1.1.0";value.feet_observation="uncertain";
          const base=value.items[0];
          value.items=[{...structuredClone(base),id:"jersey",category:"jersey",role:"upper",unit:"unresolved",category_alternatives:["shirt","jacket"],colours:{state:"observed",values:["black","red"]}},
                       {...structuredClone(base),id:"shorts",category:"shorts",role:"lower",colours:{state:"observed",values:["black"]},region:{xyxy:[100,500,800,700]}},
                       {...structuredClone(base),id:"feet",category:"footwear",role:"footwear",unit:"footwear_pair",colours:{state:"observed",values:["white"]},region:{xyxy:[100,700,800,950]}}];
        }
        if(mode==="person-boundary"){
          value.version="outfit-review-observation-1.1.0";value.feet_observation="uncertain";
          value.people[0].region.xyxy=[0,0,700,1000];
          const base=value.items[0];
          value.items=[{...structuredClone(base),category:"jersey",role:"upper",colours:{state:"observed",values:["black","red"]},region:{xyxy:[100,100,600,400]}},
            {...structuredClone(base),id:"shorts",category:"shorts",role:"lower",colours:{state:"observed",values:["black"]},region:{xyxy:[100,500,705,700]}}];
        }
        if(mode.startsWith("reasoned")){
          const base=value.items[0];value.feet_observation="shoes_visible";value.footwear_visibility="visible";
          value.items=[{...structuredClone(base),id:"top",category:"top",role:"upper",colours:{state:"observed",values:["black"]}},
            {...structuredClone(base),id:"lower",category:"unknown",role:"unknown",colours:{state:"observed",values:["blue"]}},
            {...structuredClone(base),id:"shoes",category:"footwear",role:"footwear",unit:"footwear_pair",colours:{state:"observed",values:["blue"]}}];
        }
        view={...view,state:"needs_review",revision:"a".repeat(64),prediction:value,original_prediction:structuredClone(value),issues:mode==="conflict"?["g1:category_role_conflict"]:mode==="socks"?["jersey:unresolved_identity","jersey:invalid_category_alternatives","feet:footwear_visibility_conflict"]:[]};
        if(mode==="person-boundary")view.issues=["shorts:region_outside_person"];
        if(mode==="normalized"){
          const original=structuredClone(value);original.items[0].pattern.values=["plain","plain","plain"];
          view.original_model_response=JSON.stringify(original);
          view.normalization={version:"identical-attribute-label-dedup-1.0.0",changes:[{path:"/items/0/pattern/values",before:["plain","plain","plain"],after:["plain"]}]};
        }
        if(mode==="review-blockers"){
          value.version="outfit-review-observation-1.1.0";value.target_person_id=null;value.feet_observation="uncertain";
          value.items.push({...structuredClone(value.items[0]),id:"false-outer",category:"jacket",role:"outerwear"});
          value.layering=[{over:"false-outer",under:"g1",state:"uncertain"}];
          view.prediction=value;view.original_prediction=structuredClone(value);view.issues=["target_selection_required","g1:wrong_person","false-outer:wrong_person"];
        }
      }
      return send(view,202);
    }
    if(path.endsWith("/inventory")){
      const body=req.postDataJSON();
      if(mode==="socks"){
        expect(body.changes).toHaveLength(3);expect(body.prediction.items[2].category).toBe("socks");expect(body.prediction.items[2].role).toBe("hosiery");expect(body.prediction.items[2].unit).toBe("pair");expect(body.prediction.footwear_visibility).toBe("not_visible");
      }else if(mode==="review-blockers"){
        expect(body.changes).toHaveLength(3);expect(body.selected_target).toBe("p1");expect(body.prediction.items).toHaveLength(1);expect(body.prediction.layering).toEqual([]);
        expect(body.changes.map((c:{operation:string})=>c.operation).sort()).toEqual(["remove_item","review_relations","select_target"]);
      }else if(mode==="person-boundary"){
        expect(body.revision).toBe("a".repeat(64));expect(body.selected_target).toBe("p1");
        expect(body.prediction.items).toEqual(view.prediction!.items);
        expect(body.prediction.people[0].region.xyxy[2]).toBeGreaterThanOrEqual(705);
        expect(body.changes).toEqual([expect.objectContaining({operation:"select_target",subject:"scene"})]);
      }else{expect(body.changes).toHaveLength(1);expect(body.changes[0].operation).toBe("replace_item");}
      if(mode.startsWith("reasoned")){expect(body.prediction.items[1].category).toBe("unknown");expect(body.prediction.items[1].role).toBe("lower");}
      view={...view,prediction:body.prediction,revision:"b".repeat(64),confirmed:false,issues:[]};return send(view);
    }
    if(path.endsWith("/confirm")){
      expect(req.postDataJSON().revision).toBe(view.revision);
      expect(req.postDataJSON().inventory_reviewed).toBe(true);view={...view,confirmed:true,state:"confirmed"};return send(view);
    }
    if(path.endsWith("/review")){
      expect(view.confirmed).toBe(true);
      expect(req.postDataJSON().use_ai).toBe(true);expect(req.postDataJSON().gpu_available).toBe(true);
      view={...view,state:"completed",result:{occasion:{original_text:req.postDataJSON().occasion},overall_assessment:"Confirmation-based fixture review, not model evaluation.",facts:[{item_id:"g1",text:"User-reviewed dress"}],sections:[{dimension:"colour_coordination",text:"Recorded blue clothing. No fabric claim is made.",item_ids:["g1"]}],strengths:["User-reviewed inventory"],potential_improvements:["Check the venue requirements."],unknown_details:["g1.pattern"],limitations:["Fixture inference; not a model accuracy result."],provenance:{"g1.colours":"user_correction_not_model_verified"},rubric:{message:"Not enough information to provide a reliable score",score:null,dimensions:[{name:"occasion_suitability",weight_percent:40,score:null}]}}};
      if(mode==="numeric"&&view.result){view.result.feedback_source="local_model_grounded_anchors";view.result.rubric.score=75;view.result.rubric.message="Experimental outfit assessment";view.result.rubric.dimensions=[{name:"occasion_suitability",weight_percent:40,score:75},{name:"colour_coordination",weight_percent:25,score:90},{name:"style_consistency",weight_percent:20,score:75},{name:"pattern_layering",weight_percent:15,score:50}];}
      if(mode.startsWith("reasoned")&&view.result){
        view.result.version=mode.includes("v133")?"outfit-review-feedback-1.3.3":mode.includes("v132")?"outfit-review-feedback-1.3.2":mode.includes("v131")?"outfit-review-feedback-1.3.1":mode.includes("v13")?"outfit-review-feedback-1.3.0":"outfit-review-feedback-1.2.0";view.result.feedback_source="local_model_grounded_anchors";
        view.result.overall_assessment="The confirmed palette supports a coherent visible-outfit judgment.";
        view.result.strengths=["Your black top provides a neutral base, while blue repeats across the reviewed lower garment and footwear."];
        view.result.potential_improvements=[];view.result.suggestions=["Keep the blue repetition between your reviewed pieces."];
        const partial=mode.endsWith("partial");view.result.rubric.score=partial?null:75;
        view.result.rubric.dimensions=[{name:"occasion_suitability",weight_percent:40,score:partial?null:75,explanation:partial?"Appearance style remains Unknown; no clothing flaw is inferred.":"Coherent — 75: reviewed casual appearance supports the visible outfit judgment.",missing_evidence:partial?["Appearance style remains unconfirmed for the blue lower garment."]:[]},
          {name:"colour_coordination",weight_percent:25,score:75,explanation:"Coherent — 75: black is the base and blue repeats across two pieces."},
          {name:"style_consistency",weight_percent:20,score:partial?null:75}, {name:"pattern_layering",weight_percent:15,score:partial?null:75}];
        if(mode.includes("v13"))view.result.rubric.dimensions[1].anchor_explanation="75: a supporting whole-outfit relationship was selected.";
        if(mode.includes("v132")){
          view.result.overall_assessment="An explicit requirement remains unresolved; compliance is not established.";
          view.result.rubric.score=null;
          view.result.rubric.dimensions[0]={name:"occasion_suitability",weight_percent:40,score:null,anchor:"not_assessable",explanation:"Explicit requirement (formal) remains unresolved: the AI did not establish a defensible comparison; this does not mean garment evidence is missing.",missing_evidence:["An explicit requirement remains unresolved."]};
        }
        if(mode.includes("v133")){
          view.result.overall_assessment="The stated requirement was compared with the confirmed appearance; unassessed dimensions prevent an overall score.";
          view.result.rubric.dimensions[0]={name:"occasion_suitability",weight_percent:40,score:null,anchor:"not_assessable",explanation:"The confirmed facts are retained, but the AI did not establish a defensible occasion suitability judgment.",missing_evidence:["The AI declined a complete occasion judgment; garment facts remain confirmed."]};
        }
      }
      return send(view,202);
    }
    return send(view,201);
  });
  await page.goto("/outfit-review");
  await expect(page.getByRole("heading",{name:"AI Outfit Review",exact:true})).toBeVisible();
  return {writes:()=>writes,snapshot:()=>structuredClone(view)};
}

async function upload(page:Page){
  await page.getByLabel("Outfit photograph").setInputFiles({name:"disposable.png",mimeType:"image/png",buffer:png});
  await page.getByRole("button",{name:"Upload photo",exact:true}).click();
  await expect(page.getByRole("button",{name:"Analyze Outfit",exact:true})).toBeDisabled();
  await page.getByRole("checkbox",{name:/GPU-intensive games/}).check();
  await page.getByRole("button",{name:"Analyze Outfit",exact:true}).click();
}

test("confirmation-first flow keeps corrections separate and abstains honestly",async({page})=>{
  const fixture=await setup(page);await upload(page);
  await expect(page.getByRole("button",{name:"Review My Outfit",exact:true})).toHaveCount(0);
  await expect(page.getByRole("button",{name:"Confirm Outfit Details",exact:true})).toBeDisabled();
  await page.getByLabel("Garment 1 clothing type",{exact:true}).selectOption("top");
  await page.getByRole("button",{name:"Save my corrections",exact:true}).click();
  await page.getByRole("checkbox",{name:/I reviewed the person/}).check();
  await page.getByRole("button",{name:"Confirm Outfit Details",exact:true}).click();
  await page.getByLabel("Occasion or purpose").fill("I'm going to the library to study.");
  await page.getByRole("checkbox",{name:/GPU availability is confirmed/}).check();
  await page.getByRole("button",{name:"Review My Outfit",exact:true}).click();
  await expect(page.getByText("Not enough information to provide a reliable score",{exact:true})).toBeVisible();
  await expect(page.getByRole("region",{name:"Outfit review result"})).toBeVisible();
  expect(fixture.writes()).toBe(5);
  await page.getByLabel("Garment 1 clothing type",{exact:true}).selectOption("shirt");
  await expect(page.getByRole("region",{name:"Outfit review result"})).toHaveCount(0);
});

test("structural issues prevent confirmation",async({page})=>{
  await setup(page,"conflict");await upload(page);
  await expect(page.locator("#review-confirm-reasons").getByText(/Confirm the clothing type so its wearing position/)).toBeVisible();
  await expect(page.getByText('g1:category_role_conflict',{exact:true})).not.toBeVisible();
  await page.getByRole("checkbox",{name:/I reviewed the person/}).check();
  await expect(page.getByRole("button",{name:"Confirm Outfit Details",exact:true})).toBeDisabled();
  await expect(page.getByRole("region",{name:"Outfit review result"})).toHaveCount(0);
});

test("unavailable model errors never show completed feedback",async({page})=>{
  await setup(page,"failure");await upload(page);
  await expect(page.getByText("The pinned model is unavailable.",{exact:true})).toBeVisible();
  await expect(page.getByRole("button",{name:"Review My Outfit",exact:true})).toHaveCount(0);
  await expect(page.getByRole("region",{name:"Outfit review result"})).toHaveCount(0);
});

test("disabled backend cannot upload or launch a model",async({page})=>{
  const fixture=await setup(page,"disabled");
  await page.getByLabel("Outfit photograph").setInputFiles({name:"disposable.png",mimeType:"image/png",buffer:png});
  await expect(page.getByRole("button",{name:"Upload photo",exact:true})).toBeDisabled();
  expect(fixture.writes()).toBe(0);
});

test("supported experimental score is displayed without hiding its subjective status",async({page})=>{
  await setup(page,"numeric");await upload(page);
  await page.getByRole('checkbox',{name:/I reviewed the person/}).check();
  await page.getByRole('button',{name:'Confirm Outfit Details',exact:true}).click();
  await page.getByLabel('Occasion or purpose').fill("I'm going to the library to study.");
  await page.getByRole('checkbox',{name:/GPU availability is confirmed/}).check();
  await page.getByRole('button',{name:'Review My Outfit',exact:true}).click();
  await expect(page.getByLabel('Overall outfit score')).toContainText('75');
  await expect(page.getByText('Experimental, subjective rating',{exact:true})).toBeVisible();
});

test("audited label deduplication is explained without exposing technical editing",async({page})=>{
  await setup(page,"normalized");await upload(page);
  await expect(page.getByText(/Repeated identical attribute labels were recorded once/)).toBeVisible();
  await expect(page.getByRole('textbox')).toHaveCount(0);
  await page.getByRole('checkbox',{name:/I reviewed the person/}).check();
  await page.getByRole('button',{name:'Confirm Outfit Details',exact:true}).click();
  await expect(page.getByText('Outfit details confirmed. You can now describe the occasion.',{exact:true})).toBeVisible();
});

test("person selection and false-layer removal resolve real-model review blockers",async({page})=>{
  await setup(page,"review-blockers");await upload(page);
  await page.getByRole('button',{name:'Choose Person 1',exact:true}).click();
  await page.getByRole('article').nth(1).getByRole('button',{name:'Remove this item',exact:true}).click();
  await page.locator('summary').filter({hasText:'Layers and identity questions'}).click();
  await page.getByRole('button',{name:'Remove relationship',exact:true}).click();
  await page.getByRole('button',{name:'Save my corrections',exact:true}).click();
  await page.getByRole('checkbox',{name:/I reviewed the person/}).check();
  await page.getByRole('button',{name:'Confirm Outfit Details',exact:true}).click();
  await expect(page.getByText('Outfit details confirmed. You can now describe the occasion.',{exact:true})).toBeVisible();
});

for(const mode of ["reasoned","reasoned-partial","reasoned-v13","reasoned-v13-partial","reasoned-v131","reasoned-v132-partial","reasoned-v133-partial"]){
  test(`${mode} review explains grounded ratings and explicit coarse position`,async({page})=>{
    await setup(page,mode);await upload(page);
    await page.getByLabel('Garment 2 wearing position',{exact:true}).selectOption('lower');
    await page.getByRole('button',{name:'Save my corrections',exact:true}).click();
    await expect(page.getByRole('heading',{name:/Blue Lower garment \(type unconfirmed\)/})).toBeVisible();
    await page.getByRole('checkbox',{name:/I reviewed the person/}).check();
    await page.getByRole('button',{name:'Confirm Outfit Details',exact:true}).click();
    await page.getByLabel('Occasion or purpose').fill("I'm going to the library to study.");
    await page.getByRole('checkbox',{name:/GPU availability is confirmed/}).check();
    await page.getByRole('button',{name:'Review My Outfit',exact:true}).click();
    await expect(page.getByText(/Your black top provides a neutral base/)).toBeVisible();
    if(mode.includes("v13"))await expect(page.getByText("75: a supporting whole-outfit relationship was selected.",{exact:true})).toBeVisible();
    if(mode.endsWith("partial")){
      await expect(page.getByText('Overall score withheld — some dimensions remain unassessed',{exact:true})).toBeVisible();
      if(mode.includes("v132")){
        await expect(page.getByText('An explicit requirement remains unresolved.',{exact:true})).toBeVisible();
        await page.getByText('Why this is limited',{exact:true}).first().click();
        await expect(page.locator('p').filter({hasText:/this does not mean garment evidence is missing/})).toBeVisible();
      }else if(mode.includes("v133")){
        await expect(page.getByText('The AI declined a complete occasion judgment; garment facts remain confirmed.',{exact:true})).toBeVisible();
        await page.getByText('Why this is limited',{exact:true}).first().click();
        await expect(page.locator('p').filter({hasText:/did not establish a defensible occasion suitability judgment/})).toBeVisible();
      }else await expect(page.getByText('Appearance style remains unconfirmed for the blue lower garment.',{exact:true})).toBeVisible();
    }else{
      await expect(page.getByLabel('Overall outfit score')).toContainText('75');
      await page.getByText('Why this rating',{exact:true}).first().click();
      await expect(page.locator('p').filter({hasText:'reviewed casual appearance supports'})).toBeVisible();
    }
  });
}

test("jersey, shorts and socks confirmation hides contracts and preserves original predictions",async({page})=>{
  await page.setViewportSize({width:390,height:844});await setup(page,"socks");await upload(page);
  await expect(page.locator("#review-confirm-reasons")).toContainText("Garment 1 (Black and Red Jersey): Please confirm whether this is one garment or a pair.");
  await page.getByRole('article').filter({has:page.getByRole('heading',{name:/1\. Black and Red Jersey/})}).getByRole('button',{name:'Confirm this type',exact:true}).click();
  await page.getByRole('article').filter({has:page.getByRole('heading',{name:/1\. Black and Red Jersey/})}).getByRole('button',{name:'One garment',exact:true}).click();
  await page.getByLabel('Garment 3 clothing type',{exact:true}).selectOption('socks');
  await page.getByRole('article').filter({has:page.getByRole('heading',{name:/3\. White Socks/})}).getByRole('button',{name:'A visible pair',exact:true}).click();
  await page.getByLabel('What can you see around the feet?').selectOption('socks_only_visible');
  await page.getByRole('button',{name:'Save my corrections',exact:true}).click();
  await page.getByRole('checkbox',{name:/I reviewed the person/}).check();
  await page.getByRole('button',{name:'Confirm Outfit Details',exact:true}).click();
  await expect(page.getByText('Outfit details confirmed. You can now describe the occasion.',{exact:true})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
  await expect(page.getByText('jersey:unresolved_identity',{exact:true})).not.toBeVisible();
});

async function readyForFeedback(page:Page){
  const fixture=await setup(page,"numeric");await upload(page);
  await page.getByRole("checkbox",{name:/I reviewed the person/}).check();
  await page.getByRole("button",{name:"Confirm Outfit Details",exact:true}).click();
  await page.getByLabel("Occasion or purpose").fill("I'm going to the library to study.");
  await page.getByRole("checkbox",{name:/GPU availability is confirmed/}).check();
  return fixture;
}

test("session countdown advances while idle and expired POST gives actionable recovery",async({page})=>{
  await page.clock.install();await readyForFeedback(page);
  await expect(page.getByText(/approximately 15 minutes remaining/)).toBeVisible();
  await page.clock.fastForward(8*60*1000);
  await expect(page.getByText(/approximately 7 minutes remaining/)).toBeVisible();
  await page.route("**/outfit-reviews/*/review",route=>route.fulfill({status:404,json:{detail:{message:"Review unavailable or expired."}}}));
  await page.getByRole("button",{name:"Review My Outfit",exact:true}).click();
  await expect(page.getByRole("alert").filter({hasText:"This temporary review"})).toContainText("expired or the backend restarted");
  await expect(page.getByText(/approximately 7 minutes remaining/)).toHaveCount(0);
  await expect(page.getByRole("button",{name:"Review My Outfit",exact:true})).toBeDisabled();
  await page.getByRole("button",{name:"Delete photo / start again",exact:true}).click();
  await expect(page.getByLabel("Outfit photograph")).toBeVisible();
});

test("feedback shows immediate progress and transient polling failure keeps confirmed review",async({page})=>{
  const fixture=await readyForFeedback(page);
  let release!:()=>void;const gate=new Promise<void>(resolve=>{release=resolve;});
  const confirmed=fixture.snapshot();let polls=0,posts=0;
  await page.route("**/outfit-reviews/*/review",async route=>{posts++;await gate;await route.fulfill({status:202,json:{...confirmed,state:"reviewing"}});});
  await page.route("**/outfit-reviews/temporary-fixture",async route=>{
    if(route.request().method()!=="GET")return route.fallback();
    polls++;if(polls===1)return route.abort("failed");
    return route.fulfill({json:{...confirmed,state:"failed",error:{code:"PreloadRamUnavailable",message:"AI did not start: at least 8 GiB RAM is required. Confirmed clothing is retained."}}});
  });
  await page.getByRole("button",{name:"Review My Outfit",exact:true}).click();
  await expect(page.getByText(/Sending your request/)).toBeVisible();release();
  await expect(page.getByText(/Checking the occasion and resources/)).toBeVisible();
  await expect(page.getByText(/AI did not start/)).toBeVisible({timeout:10000});
  await expect(page.getByText("Outfit details confirmed. You can now describe the occasion.",{exact:true})).toBeVisible();
  expect(polls).toBe(2);expect(posts).toBe(1);
});

test("status retries are bounded and manual status check never resubmits inference",async({page})=>{
  const fixture=await readyForFeedback(page);const confirmed=fixture.snapshot();let polls=0,posts=0;
  await page.route("**/outfit-reviews/*/review",async route=>{posts++;return route.fulfill({status:202,json:{...confirmed,state:"reviewing"}});});
  await page.route("**/outfit-reviews/temporary-fixture",async route=>{
    if(route.request().method()!=="GET")return route.fallback();
    polls++;if(polls<=3)return route.fulfill({status:503,json:{detail:"Temporarily unreachable"}});
    return route.fulfill({json:{...confirmed,state:"failed",error:{code:"OccasionClarification",message:"Clarify the occasion. Confirmed clothing is retained."}}});
  });
  await page.getByRole("button",{name:"Review My Outfit",exact:true}).click();
  await expect(page.getByRole("button",{name:"Check review status",exact:true})).toBeVisible({timeout:10000});
  expect(polls).toBe(3);
  await page.getByRole("button",{name:"Check review status",exact:true}).click();
  await expect(page.getByText(/Clarify the occasion/)).toBeVisible();
  expect(polls).toBe(4);expect(posts).toBe(1);
});

test("saved black shorts outside person explain both disabled controls and can be corrected",async({page})=>{
  await setup(page,"person-boundary");await upload(page);
  await page.getByRole("checkbox",{name:/I reviewed the person/}).check();
  await expect(page.getByRole("button",{name:"Save my corrections",exact:true})).toBeDisabled();
  await expect(page.getByText("No unsaved corrections. Your current changes are already saved.",{exact:true})).toBeVisible();
  await expect(page.locator("#review-confirm-reasons")).toContainText("Garment 2 (Black Shorts)");
  await expect(page.locator("#review-confirm-reasons")).toContainText("outside the selected person's highlight");
  await expect(page.getByRole("button",{name:"Confirm Outfit Details",exact:true})).toBeDisabled();
  await expect(page.getByLabel("Selected person boundary",{exact:true})).toBeVisible();
  await page.getByRole("button",{name:"Adjust person highlight",exact:true}).click();
  const box=await page.getByRole("img",{name:"Outfit photo with editable highlights",exact:true}).boundingBox();
  if(!box)throw Error("Photo highlight canvas is unavailable");
  await page.mouse.move(box.x+box.width*.02,box.y+box.height*.02);await page.mouse.down();
  await page.mouse.move(box.x+box.width*.98,box.y+box.height*.98,{steps:3});await page.mouse.up();
  await expect(page.getByRole("button",{name:"Save my corrections",exact:true})).toBeEnabled();
  await expect(page.getByRole("button",{name:"Confirm Outfit Details",exact:true})).toBeDisabled();
  await page.getByRole("button",{name:"Save my corrections",exact:true}).click();
  await expect(page.getByRole("checkbox",{name:/I reviewed the person/})).not.toBeChecked();
  await page.getByRole("checkbox",{name:/I reviewed the person/}).check();
  await expect(page.getByRole("button",{name:"Confirm Outfit Details",exact:true})).toBeEnabled();
  await page.getByRole("button",{name:"Confirm Outfit Details",exact:true}).click();
  await expect(page.getByText("Outfit details confirmed. You can now describe the occasion.",{exact:true})).toBeVisible();
});

test("control reasons cover unsaved, unreviewed, expired and active states without accepting invalid inventory",()=>{
  const view={...structuredClone(blank),state:"needs_review",revision:"saved",prediction:structuredClone(prediction)};
  expect(reviewControls(view,false,true,false,false,false,100).confirmDisabled).toBe(false);
  expect(reviewControls(view,true,true,false,false,false,100).confirmReasons.join(" ")).toContain("Save your corrections");
  expect(reviewControls(view,false,false,false,false,false,100).confirmReasons.join(" ")).toContain("checkbox");
  for(const [busy,active,unavailable,remaining] of [[true,false,false,100],[false,true,false,100],[false,false,true,100],[false,false,false,0]] as const){
    const result=reviewControls(view,true,true,busy,active,unavailable,remaining);
    expect(result.saveDisabled).toBe(true);expect(result.confirmDisabled).toBe(true);expect(result.confirmReasons.length).toBeGreaterThan(0);
  }
  view.issues=["g1:region_outside_person"];
  const invalid=reviewControls(view,false,true,false,false,false,100);
  expect(invalid.confirmDisabled).toBe(true);expect(invalid.confirmReasons.join(" ")).toContain("Garment 1");
});

test("fast occasion refusal is visible beside feedback button and keeps confirmed clothing",async({page})=>{
  const fixture=await readyForFeedback(page);const confirmed=fixture.snapshot();let posts=0;
  await page.route("**/outfit-reviews/*/review",route=>{posts++;return route.fulfill({status:202,json:{...confirmed,state:"failed",error:{code:"OccasionClarification",message:"Clarify the occasion, participant role, dress code and requirements."}}});});
  await page.getByLabel("Occasion or purpose").fill("I'm wearing this outfit to play volleyball.");
  await page.getByRole("button",{name:"Review My Outfit",exact:true}).click();
  const region=page.getByRole("region",{name:"Occasion and feedback",exact:true});
  await expect(region.getByRole("alert")).toContainText("Edit the occasion before retrying");
  await expect(region.getByRole("alert")).toContainText("Your confirmed clothing is retained");
  await expect(region.getByRole("checkbox")).not.toBeChecked();
  await expect(region.getByRole("checkbox")).toBeEnabled();
  await expect(page.getByText("Outfit details confirmed. You can now describe the occasion.",{exact:true})).toBeVisible();
  expect(posts).toBe(1);
});

test("pending feedback locks duplicate clicks and keeps GPU acknowledgement until terminal status",async({page})=>{
  const fixture=await readyForFeedback(page);const confirmed=fixture.snapshot();let posts=0,finish=false;
  let release!:()=>void;const gate=new Promise<void>(resolve=>{release=resolve;});
  await page.route("**/outfit-reviews/*/review",async route=>{posts++;await gate;return route.fulfill({status:202,json:{...confirmed,state:"reviewing"}});});
  await page.route("**/outfit-reviews/temporary-fixture",route=>route.request().method()!=="GET"?route.fallback():route.fulfill({json:finish?{...confirmed,state:"failed",error:{code:"PreloadRamUnavailable",message:"AI did not start: 8 GiB RAM is required."}}:{...confirmed,state:"reviewing"}}));
  await page.getByRole("button",{name:"Review My Outfit",exact:true}).click();
  const region=page.getByRole("region",{name:"Occasion and feedback",exact:true});
  await expect(region.getByText(/Sending your request/)).toBeVisible();
  await page.getByRole("button",{name:"Review My Outfit",exact:true}).evaluate(button=>{button.dispatchEvent(new MouseEvent("click",{bubbles:true}));button.dispatchEvent(new MouseEvent("click",{bubbles:true}));});
  await expect(region.getByRole("checkbox")).toBeChecked();
  await expect(region.getByRole("checkbox")).toBeDisabled();
  release();await expect(region.getByText(/Checking the occasion and resources/)).toBeVisible();
  expect(posts).toBe(1);finish=true;
  await expect(region.getByRole("alert")).toContainText("8 GiB RAM is required");
  await expect(region.getByRole("checkbox")).not.toBeChecked();
  await expect(region.getByRole("checkbox")).toBeEnabled();expect(posts).toBe(1);
});

test("lost submission response permits only status checks until its outcome is established",async({page})=>{
  const fixture=await readyForFeedback(page);const confirmed=fixture.snapshot();let posts=0,polls=0;
  await page.route("**/outfit-reviews/*/review",route=>{posts++;return route.abort("failed");});
  await page.route("**/outfit-reviews/temporary-fixture",route=>{
    if(route.request().method()!=="GET")return route.fallback();
    polls++;return route.fulfill({json:polls<=3?confirmed:polls===4?{...confirmed,state:"reviewing"}:{...confirmed,state:"failed",error:{code:"OccasionClarification",message:"Clarify the occasion."}}});
  });
  await page.getByRole("button",{name:"Review My Outfit",exact:true}).click();
  const region=page.getByRole("region",{name:"Occasion and feedback",exact:true});
  await expect(region.getByRole("button",{name:"Check review status",exact:true})).toBeVisible({timeout:10000});
  await expect(region.getByRole("button",{name:"Review My Outfit",exact:true})).toBeDisabled();
  await expect(region.getByRole("checkbox")).toBeChecked();expect(posts).toBe(1);
  await region.getByRole("button",{name:"Check review status",exact:true}).click();
  await expect(region.getByRole("alert")).toContainText("Clarify the occasion");
  await expect(region.getByRole("checkbox")).toBeEnabled();expect(posts).toBe(1);
});

test("submission guard synchronously rejects duplicate and uncertain retries",()=>{
  const pending=new FeedbackSubmission(),view={...structuredClone(blank),state:"reviewing"};
  expect(pending.begin(view.id)).toBe(true);expect(pending.begin(view.id)).toBe(false);
  pending.acknowledge(view);expect(pending.pending(view.id)).toBe(true);
  pending.observe({...view,state:"failed"});expect(pending.pending(view.id)).toBe(false);
  expect(pending.begin(view.id)).toBe(true);pending.rejected();
  pending.observe({...view,state:"failed"});expect(pending.begin(view.id)).toBe(false);
  pending.observe(view);pending.observe({...view,state:"failed"});expect(pending.begin(view.id)).toBe(true);
  pending.rejected(422);expect(pending.pending(view.id)).toBe(false);
});
