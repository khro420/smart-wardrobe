"""Authenticated local-pilot presentation; synthetic demo is read-only/stateless.

This adapter adds explicit user confirmation, not free-text semantic inference.
It reuses E14's comparison; no production review, formal intake or wardrobe IO.
"""
from hashlib import sha256
from pathlib import Path
import json
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from .store import engine, PilotFailure

VERSION = "interactive-occasion-pilot-e14b-0.1.0"
DEMO_FOLDER = Path.home() / "Downloads/E13_Synthetic_Human_Outfit_Test"
DEMO_IMAGE_SHA = "8e86c6770da21e1794f421ad85c1f8d86d2f19b4867240bf7d43ac7de5793d77"
DEMO_PIXELS_SHA = "6047156ac2b2cb607f1e7dc23923efff3e09c845f7fd9b2b628943a28d460d89"
DEMO_MANIFEST_SHA = "85c3ac4848ec5a008fecd61ad48399799fac2e7b6cf9d72a63a3725290e5aaf6"


def core():
    engine()  # Existing CPU-only script discovery, no models.
    import outfit_review_occasion_preview
    return outfit_review_occasion_preview


class OccasionConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal_text: str = Field(min_length=1, max_length=600)
    occasion_text: str = Field(min_length=1, max_length=1600)
    requirements_text: str = Field(max_length=3000)
    intended_style: Literal["casual", "sporty", "smart_casual", "formal", "classic", "minimal", "streetwear", "vintage"] | None = None
    requirements_state: Literal["none_known", "code_only", "unresolved"]
    dress_code: Literal["casual", "smart_casual", "formal"] | None = None
    confirmed: StrictBool


class ReviewRequestConfirmation(OccasionConfirmation):
    """The versioned reviewer interprets the full goal; a separate event is optional.

    Empty stays empty. It is neither an occasion nor evidence of suitability.
    The historical pilot/formal DTO continues to use OccasionConfirmation.
    """
    goal_text: str = Field(max_length=600)
    occasion_text: str = Field(max_length=1600)


def validate_confirmation(data):
    value = data.get("occasion_review")
    if value is None:
        return None
    if data["mode"] != "quick":
        raise ValueError("Occasion review is Quick Preview only; formal intake is unchanged")
    reader = ReviewRequestConfirmation if data.get('review_request_version') in ('outfit-review-request-1.0.0','outfit-review-request-1.1.0','outfit-review-request-1.2.0','outfit-review-request-1.2.1','outfit-review-request-1.2.2','outfit-review-request-1.2.3','outfit-review-request-1.2.4','outfit-review-request-1.2.5','outfit-review-request-1.2.6','outfit-review-request-1.2.7','outfit-review-request-1.2.8','outfit-review-request-1.2.9','outfit-review-request-1.2.10','outfit-review-request-1.3.0','outfit-review-request-1.3.1','outfit-review-request-1.3.2','outfit-review-request-1.4.0','outfit-review-request-1.5.0') else OccasionConfirmation
    checked = reader.model_validate(value)
    if checked.confirmed is not True or (checked.goal_text, checked.occasion_text, checked.requirements_text) != (data["goal"], data["occasion"], data["requirements"]):
        raise ValueError("Confirm the occasion meaning again for the current goal and requirements")
    if checked.requirements_state == "none_known" and (checked.dress_code or checked.requirements_text.strip()):
        raise ValueError("Clear requirements if none are known, or mark unassessed requirements as unclear")
    if checked.requirements_state == "unresolved" and checked.dress_code:
        raise ValueError("Keep the dress code Unknown when requirements are unclear or conflicting")
    if checked.requirements_state == "code_only":
        raw = " ".join(re.sub(r"[_-]", " ", checked.requirements_text.casefold()).strip().rstrip(".!").split())
        if not checked.dress_code or raw != checked.dress_code.replace("_", " "):
            raise ValueError("For code-only confirmation, enter only the exact dress code (for example Smart casual). Keep additional, negated or conflicting requirements unresolved")
    return checked


def presentation(result):
    status = result["styling_assessment"]
    target = (result["appearance_comparison"]["target_style"] or "").replace("_", " ")
    headings = {
        "plausible_declared_context_style": "A plausible choice for your stated " + target + " look",
        "recorded_style_alignment_not_compliance": "The declared styles align with your " + target + " request",
        "recorded_requirement_mismatch": "Possible mismatch with your " + target + " requirement",
    }
    explanation = result["text"].partition(". ")[0] + "."
    suggestions = result["suggestions"]
    improvement = (suggestions[0]["text"] + " No alternative has been verified, and one change may not resolve the whole outfit.") if suggestions else (
        "No clothing change is indicated by the styling direction you confirmed." if status in headings and status != "recorded_requirement_mismatch" else
        "Clarify the required appearance before choosing a clothing change.")
    uncertain = ["Venue acceptance, safety and function are not verified."]
    if any(g["style"]["state"] != "observed" for g in result["inventory"]):
        uncertain.append("Some garment styles are still unknown.")
    if result["appearance_comparison"]["unresolved_additional_requirements"]:
        uncertain.append("Additional or conflicting requirements remain unassessed.")
    return dict(summary=headings.get(status, "More information is needed"), explanation=explanation,
                improvement=improvement, uncertainties=uncertain, colour_note=result["colour_note"],
                appearance_only=True, synthetic=result["synthetic"])


def real_feedback(record, candidate, baseline, data, image_sha):
    checked = validate_confirmation(data)
    if checked is None:
        return None
    module = core()
    scenario = dict(goal=data["goal"], occasion=data["occasion"], known_requirements=data["requirements"])
    typed = module.ScenarioAnnotation(scenario_sha256=module.e6.digest(scenario), source="explicit_user_confirmed_pilot_annotation",
        operator_checked_complete=True, setting_style=checked.intended_style, dress_code=checked.dress_code,
        palette_goal="coordination" if data["palette_goal"] == "coordination" else None,
        unresolved_requirements=(data["requirements"] or "Requirements are unclear or conflicting",) if checked.requirements_state == "unresolved" else ())
    raw_rows = [dict(id=g["id"], category=g["category"]) for g in record["data"]["garments"]]
    manual_source = record["data"]["source"]["kind"] == "manual_garment_declaration"
    result = module.assess_inventory(record["data"], candidate, raw_rows, scenario, typed,
        image_sha=None if manual_source else image_sha, synthetic=False, baseline=baseline)
    result["source_binding"] = dict(**({"manual_declaration_sha256":image_sha} if manual_source else {"image_sha256":image_sha}), inventory_record_sha256=record["sha256"],
        goal=data["goal"], occasion=data["occasion"], requirements=data["requirements"], confirmation=checked.model_dump(mode="json"))
    return dict(version=VERSION, presentation=presentation(result), assessment=result)


def demo_source():
    module = core()
    manifest, digest = module.load_fixture(DEMO_FOLDER)
    if digest != DEMO_MANIFEST_SHA or manifest["image"]["sha256"] != DEMO_IMAGE_SHA:
        raise ValueError("The synthetic demo differs from the approved image/manifest")
    return module, manifest


def demo_catalog():
    module, manifest = demo_source()
    return dict(version=VERSION, synthetic=True, label="Synthetic development example â€” not a real wearer submission.",
        image_sha256=DEMO_IMAGE_SHA, manifest_sha256=DEMO_MANIFEST_SHA,
        inventory=manifest["visual_descriptions_as_test_fixture_not_owner_confirmations"], scenarios=manifest["scenarios"],
        image_endpoint="/occasion-demo/image", records_saved=False)


def demo_image():
    _, manifest = demo_source()
    return (DEMO_FOLDER / manifest["image"]["file"]).read_bytes()


def demo_evaluate(scenario_id):
    module, manifest = demo_source()
    # Fixed source meanings of the two approved hypothetical scenarios; only
    # selection is accepted from the client, never substituted fixture facts.
    annotations = {"A": dict(setting_style="casual", dress_code=None, palette_goal="coordination"),
                   "B": dict(setting_style=None, dress_code="smart_casual", palette_goal=None)}
    scenario = next((s for s in manifest["scenarios"] if s["id"] == scenario_id), None)
    if scenario is None or scenario_id not in annotations:
        raise ValueError("Choose an approved synthetic scenario")
    annotation = dict(scenario_sha256=module.e6.digest(scenario), source="checked_developer_synthetic_scenario_annotation",
        operator_checked_complete=True, unresolved_requirements=[], **annotations[scenario_id])
    result = module.evaluate(DEMO_FOLDER, scenario_id, annotation)
    return dict(version=VERSION, presentation=presentation(result), assessment=result, records_saved=False)


def reject_demo_as_real(payload, identity):
    # Prevent the newly known synthetic demonstration from entering the genuine
    # intake even when re-encoded. No existing real/formal confirmation relaxed.
    if sha256(payload).hexdigest() == DEMO_IMAGE_SHA or identity.oriented_pixels_sha256 == DEMO_PIXELS_SHA:
        raise PilotFailure("Use the synthetic demonstration view for this image; it is not a real wearer photograph")
