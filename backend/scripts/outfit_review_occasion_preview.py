"""E13-S/E14 offline synthetic occasion comparison, not production admission.

Manifest facts and manually annotated scenario meanings are test declarations.
No image classifier/NLP is executed. Reuse the existing typed Occasion and pure
three-valued requirement comparator; never turn their results into venue truth.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from typing import Literal
import json
import re

from PIL import Image
from app.application.outfit_review.contract import Frozen, Digest, Short, COLOURS
from app.application.outfit_review.occasion import Occasion
from app.application.outfit_review import requirement_coverage as requirements
from app.development.outfit_review_pilot import quick_feedback as e6

VERSION = "synthetic-occasion-styling-preview-0.1.0"
Style = Literal["casual", "smart_casual", "formal", "classic", "sporty", "minimal", "streetwear", "vintage"]


def display(category):
    return {"t_shirt":"T-shirt", "cargo_pants":"cargo trousers"}.get(category, category.replace("_", " "))


class ScenarioAnnotation(Frozen):
    scenario_sha256: Digest
    source: Literal["checked_developer_synthetic_scenario_annotation", "explicit_user_confirmed_pilot_annotation"]
    operator_checked_complete: Literal[True]
    setting_style: Style | None = None
    dress_code: Style | None = None
    palette_goal: Literal["coordination"] | None = None
    unresolved_requirements: tuple[Short, ...] = ()


def load_fixture(folder):
    folder = Path(folder).resolve()
    raw = (folder / "CASE_MANIFEST.json").read_bytes()
    manifest = json.loads(raw.decode("utf-8-sig"))
    if (manifest.get("synthetic") is not True or manifest.get("genuine_wearer_submission") is not False
            or manifest.get("independent_human_validation") is not False):
        raise ValueError("This adapter accepts labelled synthetic controls only")
    path = (folder / manifest["image"]["file"]).resolve()
    if not path.is_relative_to(folder) or path.suffix.lower() != ".png":
        raise ValueError("Invalid synthetic image reference")
    data = path.read_bytes()
    if sha256(data).hexdigest() != manifest["image"]["sha256"]:
        raise ValueError("Synthetic image identity changed")
    with Image.open(path) as image:
        if list(image.size) != manifest["image"]["dimensions_px"]:
            raise ValueError("Synthetic image dimensions changed")
        image.verify()
    return manifest, sha256(raw).hexdigest()


def _fact(values=(), state="observed"):
    return dict(state=state if values else "unknown", values=list(values))


def project(manifest, scenario, annotation):
    """Bounded fixture vocabulary transcription, not image recognition.

    Preserve raw source alongside aliases. Beige/khaki stays uncertain; minimal
    detailing is not silently turned into a definite plain pattern. No material,
    physical fit or comfort facts are projected from the fixture descriptions.
    """
    aliases = {"t_shirt": "t_shirt", "cargo_pants": "trousers", "sneakers": "footwear",
               "shirt": "shirt", "trousers": "trousers", "footwear": "footwear", "unknown": "unknown"}
    garments = []
    refs = {}
    rows = manifest["visual_descriptions_as_test_fixture_not_owner_confirmations"]
    if not 1 <= len(rows) <= 24 or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Invalid synthetic garment identities")
    for n, row in enumerate(rows, 1):
        category = aliases.get(row["category"], "unknown")
        if row["role"] not in ("upper", "lower", "footwear", "unknown"):
            raise ValueError("Unsupported fixture garment role")
        colour = row.get("primary_colour")
        colours = _fact([colour]) if colour in COLOURS else _fact()
        if colour == "light beige/khaki": colours = _fact(["beige", "khaki"], "uncertain")
        if row.get("secondary_detail") == "small white chest marking/logo" and colours["state"] == "observed":
            colours = _fact(list(dict.fromkeys([*colours["values"], "white"])))
        pattern = row.get("pattern")
        pattern = "graphic" if pattern == "small graphic/logo, not a large all-over pattern" else pattern
        style = row.get("style")
        g = dict(id=row["id"], category=category, role=row["role"], colours=colours,
                 pattern=_fact([pattern]) if pattern in ("plain", "graphic", "striped", "checked", "floral", "patterned") else _fact(),
                 style=_fact([style]) if style in ("casual", "smart_casual", "formal", "classic", "sporty", "minimal", "streetwear", "vintage") else _fact())
        garments.append(g)
        for field in ("category", "role", "colours", "pattern", "style"):
            value = g[field]
            state = ("unknown" if value == "unknown" else "confirmed") if isinstance(value, str) else ("confirmed" if value["state"] == "observed" else value["state"])
            values = ([] if value == "unknown" else [value]) if isinstance(value, str) else value["values"]
            refs[f'item{n}.{field}'] = dict(kind="visual", state=state, value=values, garment_ids=[g["id"]],
                origin="developer_declared_synthetic_fixture_not_owner_or_model", source=f"/visual_descriptions_as_test_fixture_not_owner_confirmations/{n-1}", raw_fixture=deepcopy(row))
    goals = []
    if annotation.palette_goal:
        goals.append(dict(criterion="palette_goal_cohesion", direction=annotation.palette_goal,
            scope=[g["id"] for g in garments], source_ref="Exact hypothetical manifest scenario goal", source_text=scenario["goal"],
            origin="developer_defined_synthetic_scenario_not_wearer_goal"))
    case = dict(source_class="synthetic_development_control", garments=garments, goals=goals,
        actual_goal_text=scenario["goal"], occasion_text=scenario["occasion"],
        known_requirements=[scenario["known_requirements"]] if annotation.dress_code or annotation.unresolved_requirements else [],
        original_requirement_declaration=scenario["known_requirements"], layers=[])
    candidate = dict(source_sha256=e6.digest(case),
        confirmed_facts={k:v for k,v in refs.items() if v["state"] == "confirmed"},
        unconfirmed_details={k:v for k,v in refs.items() if v["state"] != "confirmed"})
    return case, candidate, refs


def evaluate(folder, scenario_id, annotation):
    manifest, manifest_sha = load_fixture(folder)
    scenarios = [s for s in manifest["scenarios"] if s["id"] == scenario_id]
    if len(scenarios) != 1:
        raise ValueError("Exact unique hypothetical scenario required")
    scenario = scenarios[0]
    typed = ScenarioAnnotation.model_validate_json(json.dumps(annotation))
    if typed.scenario_sha256 != e6.digest(scenario):
        raise ValueError("Stale scenario annotation")
    for value in (typed.setting_style, typed.dress_code):
        if value and not re.search(r"(?<![a-z])" + re.escape(value.replace("_", " ")) + r"(?![a-z])", scenario["known_requirements"].casefold()):
            raise ValueError("Typed style lacks a literal source reference; this tool does not infer dress codes")
    case, candidate, refs = project(manifest, scenario, typed)
    return assess_inventory(case, candidate, manifest["visual_descriptions_as_test_fixture_not_owner_confirmations"],
                            scenario, typed, manifest_sha=manifest_sha, image_sha=manifest["image"]["sha256"], annotation_payload=annotation)


def assess_inventory(case, candidate, raw_rows, scenario, typed, *, manifest_sha=None, image_sha=None, synthetic=True, baseline=None, annotation_payload=None):
    """Reuse the same comparison/presentation on source-bound pilot declarations.

    Only the authenticated development adapter may supply real pilot sources.
    This function confers no image, wearer or wardrobe confirmation authority.
    """
    baseline = e6.feedback(case, candidate) if baseline is None else baseline
    refs = {**candidate["confirmed_facts"], **candidate["unconfirmed_details"]}
    original = scenario["goal"] + "\n" + scenario["occasion"] + "\n" + scenario["known_requirements"]
    occasion = Occasion(original_text=original, context="developer_declared_occasion" if synthetic else "user_declared_occasion", role="unspecified",
        dress_code=typed.dress_code, formality=None, grammar="manual_synthetic_annotation_not_nlp" if synthetic else "manual_pilot_confirmation_not_nlp",
        interpretation_sha256=e6.digest(dict(scenario=scenario, annotation=typed.model_dump(mode="json") if annotation_payload is None else annotation_payload)), requirements=tuple(typed.unresolved_requirements))
    target = occasion.dress_code or typed.setting_style
    facts = {key: value["value"] for key,value in refs.items() if value["state"] == "confirmed"}
    ids = [g["id"] for g in case["garments"]]
    aliases = [f"item{n}" for n in range(1, len(ids)+1)]
    entry = dict(role="all_reviewed", quantifier="all_present", applicable_items=aliases,
        scope_uncertain=any(a+".role" not in facts for a in aliases),
        predicates=[dict(attribute="style", operator="contains_any", values=[target])] if target else [],
        evidence_refs=[a+"."+f for a in aliases for f in ("role", "style") if a+"."+f in facts])
    truth, reason = requirements.comparison(entry, facts)
    names = [display(r["category"]) for r in raw_rows]
    pieces = e6.join(names)
    suggestions = []
    if typed.unresolved_requirements:
        status = "unresolved_stated_requirements"
        text = ("The declared styles align with the stated appearance target." if truth is True else
                "The declared styles do not align with the stated appearance target." if truth is False else
                "The style comparison remains unresolved.")
        text += " Additional stated requirements remain unassessed, so I cannot give a complete suitability judgment or a clothing-change suggestion. Clarify those requirements first."
    elif truth is True and not occasion.dress_code:
        status = "plausible_declared_context_style"
        text = "For the " + target.replace("_", " ") + " look you describe, this is a plausible appearance choice: the " + pieces + " share that direction."
        text += " No specific clothing change is justified by that stated setting. Venue requirements remain unverified."
    elif truth is True:
        status = "recorded_style_alignment_not_compliance"
        text = "The declared styles align with the stated " + target.replace("_", " ") + " request in this appearance comparison. That does not certify the outfit for the venue, and no clothing change is established as necessary."
    elif truth is False and occasion.dress_code:
        status = "recorded_requirement_mismatch"
        known_styles = sorted({s for g in case["garments"] if g["style"]["state"] == "observed" for s in g["style"]["values"]})
        text = ("The invitation asks for " if synthetic else "You stated an appearance requirement of ") + target.replace("_", " ") + "; the known style labels for the " + pieces + " are " + e6.join(s.replace("_", " ") for s in known_styles) + ". This flags a possible styling mismatch, not proof that the venue would reject the outfit."
        # One illustrative option, not an optimal-change algorithm or a rule that
        # all shirts/any one garment guarantee a dress-code match.
        mismatch = next((g for a,g in zip(aliases, case["garments"]) if requirements.comparison(
            {**entry, "applicable_items":[a], "scope_uncertain":a+".role" not in facts}, facts)[0] is False), None)
        if mismatch:
            category = {"upper":"shirt", "lower":"trousers", "footwear":"footwear"}.get(mismatch["role"])
            if category:
                action = "One option to explore is " + ("a " if category == "shirt" else "") + category + " with a " + target.replace("_", " ") + " appearance, instead of the " + display(mismatch["category"]) + "; then reassess it with the remaining pieces."
                suggestions.append(dict(kind="hypothetical_category_level_style_option", text=action, garment_id=mismatch["id"],
                    requirement_style=target, source_evidence=[aliases[ids.index(mismatch["id"])]+".style"],
                    reason="A known style label differs from the explicit requested appearance. This hypothetical option targets that difference; its actual appearance still needs checking.",
                    owned_alternative=False, verified_alternative=None, guarantee=False, purchase_recommendation=False))
                text += " " + action + " No replacement has been verified, and one change may not resolve the whole outfit's style gap."
        text += " Clarify the organizer's interpretation if needed." if synthetic else " Clarify the required appearance if needed."
    else:
        status = "unresolved" if truth is None else "declared_context_style_not_established"
        text = "I cannot establish the styling match from these declarations. Clarify the intended appearance and any unresolved requirements before choosing a clothing change."
    if any(g["style"]["state"] != "observed" for g in case["garments"]):
        text += " Some style labels remain unknown, so those pieces have not been assessed."
    colour_note = None
    if typed.palette_goal:
        repeated = next((r for r in baseline["relationships"] if r["kind"] == "colours"), None)
        if repeated:
            raw_by_id = {r["id"]:r for r in raw_rows}
            labels = []
            for id in repeated["garment_ids"]:
                row = raw_by_id[id]; label = display(row["category"])
                if repeated["value"] == "white" and row.get("secondary_detail") == "small white chest marking/logo":
                    label = "small chest marking on the " + label
                labels.append(label)
            colour_note = repeated["value"].capitalize() + " repeats between the " + e6.join(labels) + ", which may connect those pieces; repetition alone does not establish overall colour harmony."
        else:
            colour_note = "No supported repeated-colour link is established; different colours are not automatically a clash."
        uncertain = [g for g in case["garments"] if g["colours"]["state"] != "observed"]
        if uncertain:
            colour_note += " Exact colours remain uncertain for the " + e6.join(g["category"].replace("_", " ") for g in uncertain) + "; a whole-palette judgment remains open."
        text += " " + colour_note
    text += " This is appearance guidance only; materials, physical fit, comfort and function are not established."
    return dict(version=VERSION, source_class="synthetic_development_only" if synthetic else "authenticated_pilot_manual_declarations", synthetic=synthetic,
        genuine_wearer_submission=not synthetic, independent_human_validation=False, production_activation=False, scores=None,
        manifest_sha256=manifest_sha, image_sha256=image_sha,
        scenario=deepcopy(scenario), typed_annotation=typed.model_dump(mode="json"), typed_occasion=occasion.model_dump(mode="json"),
        inventory=case["garments"], inventory_sha256=e6.digest(case["garments"]), fixture_references=deepcopy({**candidate["confirmed_facts"],**candidate["unconfirmed_details"]}),
        e6=baseline, e12_compatibility=dict(available=False, reason="Existing E9/E11 binder requires the original jersey/shorts revision; this three-garment synthetic fixture has no reviewed localization. Do not forge it." if synthetic else "This view uses confirmed pilot declarations, not E12 visual-localization authority."),
        styling_assessment=status, overall_suitability_verdict=None, text=text, suggestions=suggestions, colour_note=colour_note,
        appearance_comparison=dict(target_style=target, source_kind="explicit_hypothetical_dress_requirement" if occasion.dress_code else "explicitly_declared_context_intent_not_dress_code" if typed.setting_style else "unspecified",
            truth=truth, reason=reason, entry=entry, unresolved_additional_requirements=list(typed.unresolved_requirements), comparator_version=requirements.VERSION),
        limitations=["Manual source-grounded scenario annotation, not semantic model understanding.",
            "Style-label comparison is not a holistic fashion judgment or proof of venue compliance.",
            "Hypothetical alternatives are not owned inventory, and one replacement may not resolve all style differences.",
            "No synthetic output changes the genuine E13 trial or real wardrobe evidence." if synthetic else "Pilot declarations do not qualify wardrobe attributes or establish independently validated styling accuracy."])
