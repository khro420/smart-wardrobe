"""CPU-only E11 declaration/source controls, not human fashion validation."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import socket
import sqlite3
import subprocess
import sys

from PIL import Image
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import outfit_review_manual_visual_feedback as e11
import outfit_review_localization as loc
from app.development.outfit_review_pilot.store import engine
from tests.test_outfit_review_quick_feedback import example, control_case


@pytest.fixture(autouse=True)
def cpu_only(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("No worker, network, GPU model or database in E11")
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(sqlite3, "connect", forbidden)


@pytest.fixture
def sample(tmp_path):
    # Development-only source declarations and a synthetic blank image. These
    # fixtures prove binding/logic, not that this image contains the outfit.
    case = example()
    image = tmp_path / "synthetic-control.png"
    Image.new("RGB", (608, 1080), "white").save(image)
    image_sha = sha256(image.read_bytes()).hexdigest()
    case["captured_source"] = dict(sha256=image_sha)
    path = tmp_path / "record.json"
    path.write_text(json.dumps(dict(data=case, sha256=loc.digest(case))), encoding="utf-8")
    subject, _ = loc.bind_source(image, path, image_sha, loc.digest(case))
    draft = loc.make_draft(subject)
    for region, box in zip(draft["regions"], ([301,418,691,704], [336,694,628,766])):
        region.update(state="proposed", xyxy=box, method="owner_manual_draft")
    for note in draft["observations"]:
        note.update(state="proposed", text="Synthetic test source, not a genuine human review.")
    loc.rebind_observations(draft)
    draft["operator_reviewed"] = True
    draft_path = tmp_path / "draft.json"
    draft_path.write_text(json.dumps(draft), encoding="utf-8")
    notes = dict(version=e11.VERSION, provenance="operator_transcription_of_owner_reviewed_manual_source",
                 subject_sha256=subject["subject_sha256"], draft_sha256=sha256(draft_path.read_bytes()).hexdigest(),
                 layout=dict(state="reviewed_source", garment_id="g1", below_garment_id="g3",
                             areas=[dict(colour="black", locations=["upper_front", "sleeves"]),
                                    dict(colour="red", locations=["lower_front", "trim"])]),
                 graphic=dict(state="reviewed_source", garment_id="g1", location="central_upper_to_middle_front", tone="pale"))
    review = dict(kind="separately_reported_owner_confirmation", draft_sha256=notes["draft_sha256"],
                  accepted_observation_types=["colour_placement", "graphic_concentration"],
                  statement_reference="Synthetic test declaration only; no human submission created",
                  operator_transcription_sha256=e11.e6.digest(notes), operator_checked_transcription=True)
    source = dict(photo=image, record=path, draft=draft_path, image_sha256=image_sha, record_sha256=loc.digest(case))
    _, candidate = engine().assess_real(case)
    return dict(case=case, candidate=candidate, manual_notes=notes, source=source, review=review)


def section(result, id):
    return next(s for s in result["sections"] if s["id"] == id)


def reapprove(sample):
    sample["review"]["operator_transcription_sha256"] = e11.e6.digest(sample["manual_notes"])


def new_synthetic_source(sample):
    """Prepare another labelled test control, never alter a genuine review."""
    source = sample["source"]; case = sample["case"]
    source["record_sha256"] = loc.digest(case)
    source["record"].write_text(json.dumps(dict(data=case, sha256=source["record_sha256"])), encoding="utf-8")
    subject, _ = loc.bind_source(source["photo"], source["record"], source["image_sha256"], source["record_sha256"])
    draft = loc.read(source["draft"]); draft["subject"] = subject
    source["draft"].write_text(json.dumps(draft), encoding="utf-8")
    sample["manual_notes"].update(subject_sha256=subject["subject_sha256"], draft_sha256=sha256(source["draft"].read_bytes()).hexdigest())
    sample["review"]["draft_sha256"] = sample["manual_notes"]["draft_sha256"]
    reapprove(sample)
    _, sample["candidate"] = engine().assess_real(case)


def test_missing_notes_return_exact_e6_and_frozen_conflict_unchanged(sample):
    expected = e11.e6.feedback(sample["case"], sample["candidate"])
    assert e11.feedback(sample["case"], sample["candidate"]) == expected
    case = control_case(); _, candidate = engine().assess_real(case)
    old = e11.e6.feedback(case, candidate, independent_fixture="R01")
    assert e11.feedback(case, candidate, independent_fixture="R01") == old
    assert section(old, "occasion")["status"] == "verified_requirement_conflict"


def test_unknown_notes_preserve_exact_fallback_without_new_authority(sample):
    sample["manual_notes"]["layout"] = dict(state="unknown")
    sample["manual_notes"]["graphic"] = dict(state="unknown")
    # No active note, so no visual provenance or change to the result is admitted.
    sample["source"] = sample["review"] = None
    assert e11.feedback(**sample) == e11.e6.feedback(sample["case"], sample["candidate"])


def test_reviewed_notes_are_specific_but_preserve_original_sections_and_data(sample):
    before = deepcopy(sample)
    base = e11.e6.feedback(sample["case"], sample["candidate"])
    result = e11.feedback(**sample)
    assert result == e11.feedback(**sample) and sample == before
    assert "upper front and sleeves" in section(result, "colour")["text"]
    assert "red appears at the lower front and trim" in section(result, "colour")["text"]
    assert "black shorts appear directly below the jersey" in section(result, "colour")["text"]
    assert "personal judgment" in section(result, "colour")["text"]
    assert "pale graphic" in section(result, "visual_detail")["text"]
    assert "upper-to-middle front" in section(result, "visual_detail")["text"]
    assert section(result, "style") == section(base, "style")
    assert section(result, "occasion") == section(base, "occasion")
    assert "No specific clothing change" in section(result, "improvements")["text"]
    assert result["relationships"] == base["relationships"]
    assert result["scores"] is None and result["human_validation_credit"] == 0 and not result["production_activation"]
    for entry in result["sections"]:
        assert all(id in result["source_references"] for id in entry["evidence_ids"])
    refs = [v for k,v in result["source_references"].items() if k.startswith("visual.manual.")]
    assert refs and all(v["original_pending_field"] == "pending" and not v["model_prediction"] for v in refs)
    assert all(not v["authenticated_application_approval"] and not v["independent_human_validation"] for v in refs)


@pytest.mark.parametrize("change", ["review_missing", "false_review", "ai_origin", "wrong_scope", "wrong_transcription", "changed_colour", "cross_graphic", "cross_layout", "fit_claim", "unknown_has_values"])
def test_unreviewed_contradictory_or_cross_garment_notes_refuse(sample, change):
    notes = sample["manual_notes"]
    if change == "review_missing": sample["review"] = None
    if change == "false_review": sample["review"]["operator_checked_transcription"] = False
    if change == "ai_origin": notes["provenance"] = "ai_prediction"
    if change == "wrong_scope": sample["review"]["accepted_observation_types"] = ["colour_placement"]
    if change == "wrong_transcription": notes["graphic"]["tone"] = "dark"
    if change == "changed_colour": notes["layout"]["areas"][0]["colour"] = "white"; reapprove(sample)
    if change == "cross_graphic": notes["graphic"]["garment_id"] = "g3"; reapprove(sample)
    if change == "cross_layout": notes["layout"].update(garment_id="g3", below_garment_id="g1"); reapprove(sample)
    if change == "fit_claim": notes["graphic"]["fit"] = "slimming"; reapprove(sample)
    if change == "unknown_has_values": notes["graphic"]["state"] = "unknown"; reapprove(sample)
    with pytest.raises(ValueError):
        e11.feedback(**sample)


@pytest.mark.parametrize("change", ["image", "inventory", "goal", "draft", "subject", "region", "unknown_source_note", "missing_region"])
def test_stale_or_uncertain_source_binding_refuses(sample, change):
    source = sample["source"]
    if change == "image": Image.new("RGB", (608,1080), "black").save(source["photo"])
    if change == "inventory":
        record = loc.read(source["record"]); record["data"]["garments"][0]["colours"]["values"] = ["blue"]
        source["record"].write_text(json.dumps(record), encoding="utf-8")
    if change == "goal": sample["case"]["actual_goal_text"] = "A different goal"
    if change == "draft": source["draft"].write_text("{}", encoding="utf-8")
    if change == "subject": sample["manual_notes"]["subject_sha256"] = "0"*64; reapprove(sample)
    if change in ("region", "unknown_source_note", "missing_region"):
        draft = loc.read(source["draft"])
        if change == "region": draft["regions"][0]["xyxy"][0] += 1
        if change == "unknown_source_note": draft["observations"][1].update(state="unknown", text="")
        if change == "missing_region": draft["regions"][0].update(state="unknown", xyxy=None, method="unlocalized")
        loc.rebind_observations(draft)
        source["draft"].write_text(json.dumps(draft), encoding="utf-8")
        # Even a newly declared hash cannot promote Unknown/missing source notes.
        if change != "region":
            sample["manual_notes"]["draft_sha256"] = sha256(source["draft"].read_bytes()).hexdigest()
            sample["review"]["draft_sha256"] = sample["manual_notes"]["draft_sha256"]; reapprove(sample)
    with pytest.raises(ValueError):
        e11.feedback(**sample)


def test_partial_notes_keep_e6_colour_section(sample):
    sample["manual_notes"]["layout"] = dict(state="unknown"); reapprove(sample)
    base = e11.e6.feedback(sample["case"], sample["candidate"])
    result = e11.feedback(**sample)
    assert section(result, "colour") == section(base, "colour")
    assert section(result, "visual_detail")["garment_ids"] == ["g1"]


def test_unknown_lower_colour_is_not_filled_by_the_layout_note(sample):
    sample["case"]["garments"][1]["colours"] = dict(state="unknown", values=[])
    new_synthetic_source(sample)
    result = e11.feedback(**sample)
    colour = section(result, "colour")
    assert colour["status"] == "unresolved"
    assert "not enough confirmed garment colours" in colour["text"]
    assert "black shorts" not in colour["text"] and "visible connection may support" not in colour["text"]


def test_saved_plain_pattern_cannot_become_a_confirmed_graphic(sample):
    sample["case"]["garments"][0]["pattern"] = dict(state="observed", values=["plain"])
    new_synthetic_source(sample)
    with pytest.raises(ValueError, match="contradictory graphic"):
        e11.feedback(**sample)


def test_ambiguous_goal_keeps_clarification_without_positive_goal_claim(sample):
    sample["case"]["goals"][0]["direction"] = "ambiguous"
    new_synthetic_source(sample)
    colour = section(e11.feedback(**sample), "colour")
    assert colour["status"] == "unresolved" and "Clarify your colour goal" in colour["text"]
    assert "visible connection may support" not in colour["text"]


def test_fresh_source_rechecked_and_no_original_files_changed(sample):
    paths = [sample["source"][k] for k in ("photo", "record", "draft")]
    before = [p.read_bytes() for p in paths]
    e11.feedback(**sample)
    assert before == [p.read_bytes() for p in paths]
    assert "outfit_review_manual_visual_feedback" not in (Path(__file__).parents[1]/"app/api/outfit_review_pilot_routes.py").read_text()
