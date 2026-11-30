"""E11 offline manual-notes adapter around the unchanged E6 Quick Preview.

No endpoint, AI generation, production admission or free-prose publication.
Typed notes are an operator transcription of an explicitly reviewed source,
not machine-verified visual truth. Review receipts are offline declarations,
not authenticated authority or independent human validation.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from typing import Literal
import json

from pydantic import Field, model_validator

from app.application.outfit_review.contract import Frozen, Short, Digest
from app.development.outfit_review_pilot import quick_feedback as e6
import outfit_review_localization as localization

VERSION = "manual-visual-quick-preview-e11-0.1.0"
LOCATIONS = {
    "upper_front": "upper front", "lower_front": "lower front",
    "sleeves": "sleeves", "trim": "trim",
}
GRAPHIC_LOCATIONS = {"central_front": "centre of the front",
                     "central_upper_to_middle_front": "centre of the upper-to-middle front",
                     "upper_front": "upper front", "lower_front": "lower front"}


class Area(Frozen):
    colour: Short
    locations: tuple[Literal["upper_front", "lower_front", "sleeves", "trim"], ...] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def unique_locations(self):
        if len(set(self.locations)) != len(self.locations):
            raise ValueError("Duplicate visual positions")
        return self


class Layout(Frozen):
    state: Literal["reviewed_source", "unknown"] = "unknown"
    garment_id: Short | None = None
    areas: tuple[Area, ...] = Field(default=(), max_length=4)
    below_garment_id: Short | None = None

    @model_validator(mode="after")
    def fields(self):
        if self.state == "unknown" and (self.garment_id or self.areas or self.below_garment_id):
            raise ValueError("Unknown layout cannot assert spatial facts")
        if self.state == "reviewed_source" and (not self.garment_id or not self.areas or not self.below_garment_id):
            raise ValueError("Reviewed layout requires exact garment scope and relative position")
        if len({a.colour for a in self.areas}) != len(self.areas):
            raise ValueError("Repeated colour areas")
        return self


class Graphic(Frozen):
    state: Literal["reviewed_source", "unknown"] = "unknown"
    garment_id: Short | None = None
    location: Literal["central_front", "central_upper_to_middle_front", "upper_front", "lower_front"] | None = None
    tone: Literal["pale", "dark", "not_recorded"] = "not_recorded"

    @model_validator(mode="after")
    def fields(self):
        if self.state == "unknown" and (self.garment_id or self.location or self.tone != "not_recorded"):
            raise ValueError("Unknown graphic cannot assert visual details")
        if self.state == "reviewed_source" and (not self.garment_id or not self.location):
            raise ValueError("Reviewed graphic needs garment and location")
        return self


class ManualNotes(Frozen):
    version: Literal["manual-visual-quick-preview-e11-0.1.0"] = VERSION
    provenance: Literal["operator_transcription_of_owner_reviewed_manual_source"]
    subject_sha256: Digest
    draft_sha256: Digest
    layout: Layout = Field(default_factory=Layout)
    graphic: Graphic = Field(default_factory=Graphic)


def feedback(case, candidate, options=None, *, manual_notes=None, source=None, review=None, independent_fixture=None):
    """Optional development-only rendering; no/missing notes return exact E6.

    source contains photo, record, draft paths plus expected image/record hashes.
    Re-read them on every call. A reviewed-note receipt binds the operator's
    transcription and the separate owner declaration; it cannot authenticate a
    person or automatically verify that a spatial assertion is visually true.
    """
    baseline = e6.feedback(case, candidate, options, independent_fixture=independent_fixture)
    if manual_notes is None:
        return baseline
    notes = ManualNotes.model_validate_json(json.dumps(manual_notes))
    if notes.layout.state == notes.graphic.state == "unknown":
        return baseline
    if not isinstance(source, dict) or set(source) != {"photo", "record", "draft", "image_sha256", "record_sha256"}:
        raise ValueError("Exact fresh visual-note sources required")
    subject, _ = localization.bind_source(source["photo"], source["record"], source["image_sha256"], source["record_sha256"])
    record = localization.read(source["record"])
    if case != record["data"] or notes.subject_sha256 != subject["subject_sha256"]:
        raise ValueError("Stale image, inventory, wearer goal or garment identity")
    raw_draft = Path(source["draft"]).read_bytes()
    if sha256(raw_draft).hexdigest() != notes.draft_sha256:
        raise ValueError("Reviewed draft bytes changed")
    draft = localization.read(source["draft"])
    localization.validate_draft(draft, subject)
    expected_review_keys = {"kind", "draft_sha256", "accepted_observation_types", "statement_reference",
                            "operator_transcription_sha256", "operator_checked_transcription"}
    if (not isinstance(review, dict) or set(review) != expected_review_keys
            or review["kind"] != "separately_reported_owner_confirmation"
            or review["draft_sha256"] != notes.draft_sha256
            or review["operator_transcription_sha256"] != e6.digest(manual_notes)
            or review["operator_checked_transcription"] is not True
            or not isinstance(review["statement_reference"], str) or not 1 <= len(review["statement_reference"]) <= 500
            or draft["operator_reviewed"] is not True):
        raise ValueError("Explicit separate owner review and checked transcription required")
    accepted = review["accepted_observation_types"]
    if not isinstance(accepted, list) or len(accepted) != len(set(accepted)) or not set(accepted) <= set(localization.SCOPES):
        raise ValueError("Invalid review scope")
    original_notes = {n["type"]: n for n in draft["observations"]}
    garments = {g["id"]: g for g in case["garments"]}
    regions = {r["garment_id"]: r for r in draft["regions"]}
    names = {id: e6.words(g["category"]) for id, g in garments.items()}

    def reviewed(kind):
        note = original_notes[kind]
        if kind not in accepted or note["state"] != "proposed" or not note["text"].strip():
            raise ValueError("Unreviewed or Unknown source observation")
        if any(regions[id]["state"] != "proposed" for id in note["garment_ids"]):
            raise ValueError("Missing reviewed garment localization")
        return note

    layout = notes.layout
    graphic = notes.graphic
    if layout.state == "reviewed_source":
        original = reviewed("colour_placement")
        if [layout.garment_id, layout.below_garment_id] != original["garment_ids"]:
            raise ValueError("Cross-garment colour placement")
        anchor = garments[layout.garment_id]
        if anchor["role"] not in ("upper", "one_piece", "outerwear") or garments[layout.below_garment_id]["role"] != "lower":
            raise ValueError("Unsupported spatial garment roles")
        known = anchor["colours"]
        if known["state"] != "observed" or any(a.colour not in known["values"] or a.colour == "multicoloured" for a in layout.areas):
            raise ValueError("Unknown or contradictory garment colour")
    if graphic.state == "reviewed_source":
        original = reviewed("graphic_concentration")
        if [graphic.garment_id] != original["garment_ids"]:
            raise ValueError("Cross-garment graphic observation")
        pattern = garments[graphic.garment_id]["pattern"]
        if pattern["state"] != "observed" or "graphic" not in pattern["values"]:
            raise ValueError("Unknown or contradictory graphic pattern")

    enhanced = deepcopy(baseline)
    enhanced["version"] = VERSION
    refs = enhanced["source_references"]
    active = []
    for kind, note in (("colour_placement", layout), ("graphic_concentration", graphic)):
        if note.state != "reviewed_source":
            continue
        key = "visual.manual." + kind
        active.append(key)
        refs[key] = dict(kind="owner_reviewed_manual_declaration_operator_transcribed", garment_ids=original_notes[kind]["garment_ids"],
                         source_sha256=subject["subject_sha256"], original_description=original_notes[kind]["text"],
                         region_refs=original_notes[kind]["region_refs"], region_bindings_sha256=original_notes[kind]["region_bindings_sha256"],
                         typed_transcription=note.model_dump(mode="json"), review=deepcopy(review),
                         original_pending_field=draft["owner_confirmation"], authenticated_application_approval=False,
                         independent_human_validation=False, model_prediction=False)
    if layout.state == "reviewed_source":
        additions = ["On the " + names[layout.garment_id] + ", " + area.colour + " appears at the " +
                     e6.join(LOCATIONS[p] for p in area.locations) + "." for area in layout.areas]
        lower_colours = garments[layout.below_garment_id]["colours"]
        lower_name = names[layout.below_garment_id]
        if lower_colours["state"] == "observed" and len(lower_colours["values"]) == 1 and lower_colours["values"] != ["multicoloured"]:
            lower_name = lower_colours["values"][0] + " " + lower_name
        additions.append("In the photo, the " + lower_name + " appear directly below the " + names[layout.garment_id] + ".")
        # No universal harmony rule: relate recorded repetition to the actual
        # explicit goal while keeping the aesthetic decision personal.
        goal = next((g for g in case["goals"] if g["criterion"] == "palette_goal_cohesion"), None)
        if goal and goal["direction"] == "coordination" and not goal.get("unresolved_modifiers"):
            lower = garments[layout.below_garment_id]["colours"]
            shared = [a for a in layout.areas if lower["state"] == "observed" and a.colour in lower["values"]]
            if shared and {layout.garment_id, layout.below_garment_id} <= set(goal["scope"]):
                additions.append("This locates the shared " + e6.join(a.colour for a in shared) +
                    " rather than only listing it in both pieces. That visible connection may support your coordination goal; whether you like the arrangement remains a personal judgment.")
        section = next(s for s in enhanced["sections"] if s["id"] == "colour")
        if section["status"] != "provisional":
            additions.append(section["text"])  # Retain missing facts, ambiguity and goal limitations.
        else:
            section["status"] = "owner_reviewed_layout_provisional_interpretation"
        section["text"] = " ".join(additions)
        section["evidence_ids"].append("visual.manual.colour_placement")
    if graphic.state == "reviewed_source":
        tone = "" if graphic.tone == "not_recorded" else graphic.tone + " "
        text = "The " + names[graphic.garment_id] + "'s main " + tone + "graphic appears at the " + GRAPHIC_LOCATIONS[graphic.location] + "."
        text += " This adds a visible location to the saved graphic label; it does not independently establish sporty style."
        enhanced["sections"].insert(1, dict(id="visual_detail", title="Reviewed visual detail", status="owner_reviewed_manual_observation",
            text=text, evidence_ids=["visual.manual.graphic_concentration"], garment_ids=[graphic.garment_id]))
    improvement = next(s for s in enhanced["sections"] if s["id"] == "improvements")
    occasion = next(s for s in enhanced["sections"] if s["id"] == "occasion")
    if occasion["status"] != "verified_requirement_conflict" and "No specific clothing change is justified" not in improvement["text"]:
        improvement["text"] += " No specific clothing change is justified by these visual notes."
    enhanced["manual_visual_evidence"] = dict(subject_sha256=subject["subject_sha256"], draft_sha256=notes.draft_sha256,
        review_provenance="Separate reported owner confirmation; operator checked structured transcription",
        original_pending_fields_unchanged=True, model_observations_included=False,
        active_note_references=active, authenticated_application_approval=False,
        scope="Offline Quick Preview adapter only; original E6 renderer, formal pilot and production routes unchanged")
    enhanced["limitations"] += ["Visual notes are owner-reviewed offline declarations, not independently verified model accuracy or authenticated wardrobe evidence.",
        "Structured transcription needs manual semantic checking against the reviewed description; hashes and valid regions alone do not establish visual truth."]
    return enhanced
