"""E12 deterministic hypotheses are not independently validated fashion opinions."""
from copy import deepcopy
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys

from PIL import Image
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import outfit_review_styling_preview as e12
from tests.test_outfit_review_manual_visual_feedback import sample, new_synthetic_source, reapprove


@pytest.fixture(autouse=True)
def cpu_only(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("No model process, network or database for E12")
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(sqlite3, "connect", forbidden)


def test_supported_goal_is_qualified_and_facts_are_separate(sample):
    before = deepcopy(sample)
    result = e12.feedback(**sample)
    preview = result["styling_preview"]
    assert preview["supported_hypotheses"] == ["colour_connection", "style_goal"]
    assert "may help" in preview["text"] and "plausibly support" in preview["text"]
    assert "upper front and sleeves" in preview["text"] and "red lower-front area" in preview["text"]
    assert "pale graphic" in preview["text"] and "No specific clothing change" in preview["text"]
    assert preview["aesthetic_verdict"] is None and preview["reviewer_opinions"] == []
    assert not preview["independent_styling_validation"] and preview["human_opinion_needed_for_global_verdict"]
    assert result["scores"] is None and not result["production_activation"] and sample == before
    for statement in preview["statements"]:
        assert all(ref in result["source_references"] for ref in statement["evidence_ids"])
        assert set(statement["garment_ids"]) <= {"g1", "g3"} and statement["reviewer_opinion"] is False
        if statement["level"] == "subjective_interpretation":
            assert statement["provenance"] == "unvalidated_goal_dependent_hypothesis"
    assert result == e12.feedback(**sample)


def test_salience_and_pattern_competition_abstain_without_new_advice(sample):
    p = e12.feedback(**sample)["styling_preview"]
    assert {w["kind"] for w in p["withheld_judgments"]} == {"focal_point", "pattern_competition"}
    assert p["suggestion_state"] == "no_change_justified"
    for word in ("clashes", "too busy", "slimming", "comfortable", "replace", "perfect", "attractive", "dominates"):
        assert word not in p["text"].lower()


@pytest.mark.parametrize("requests", [("attractiveness",), ("colour_clash",), ("focal_point", "focal_point"), (), "style_goal"])
def test_unsupported_judgment_requests_refuse(sample, requests):
    with pytest.raises(ValueError, match="Unsupported"):
        e12.feedback(**sample, requested_assessments=requests)


def test_no_notes_preserve_exact_e6_fallback(sample):
    assert e12.feedback(sample["case"], sample["candidate"]) == e12.e11.e6.feedback(sample["case"], sample["candidate"])


@pytest.mark.parametrize("missing", ["both", "layout", "graphic"])
def test_unknown_details_are_not_filled(sample, missing):
    if missing in ("both", "layout"): sample["manual_notes"]["layout"] = dict(state="unknown")
    if missing in ("both", "graphic"): sample["manual_notes"]["graphic"] = dict(state="unknown")
    reapprove(sample)
    prior = e12.e11.feedback(**sample)
    result = e12.feedback(**sample)
    if missing in ("both", "layout"):
        assert result == prior and "styling_preview" not in result
    else:
        assert "graphic" not in result["styling_preview"]["text"]


def test_intentional_style_mix_is_not_automatically_penalized(sample):
    case = sample["case"]
    case["actual_goal_text"] = "Synthetic control: intentionally mix sporty and classic styles."
    case["goals"] = [g for g in case["goals"] if g["criterion"] == "style_goal_relationship"]
    case["goals"][0].update(direction="intentional_contrast", source_text=case["actual_goal_text"])
    case["garments"][1]["style"] = dict(state="observed", values=["classic"])
    new_synthetic_source(sample)
    p = e12.feedback(**sample)["styling_preview"]
    assert "intention to mix styles" in p["text"] and "needs your judgment" in p["text"]
    assert "colour_connection" not in p["supported_hypotheses"]
    assert p["suggestion_state"] == "no_change_justified"


def test_different_styles_under_continuity_goal_do_not_get_positive_verdict(sample):
    sample["case"]["garments"][1]["style"] = dict(state="observed", values=["classic"])
    new_synthetic_source(sample)
    p = e12.feedback(**sample)["styling_preview"]
    assert "style_goal" not in p["supported_hypotheses"]
    assert "does not establish the look" in p["text"] and p["aesthetic_verdict"] is None


def test_unknown_styles_abstain_but_keep_supported_colour_hypothesis(sample):
    sample["case"]["garments"][1]["style"] = dict(state="unknown", values=[])
    new_synthetic_source(sample)
    p = e12.feedback(**sample)["styling_preview"]
    assert p["supported_hypotheses"] == ["colour_connection"]
    assert "incomplete or unclear" in p["text"] and "shared sporty styles" not in p["text"]


def test_no_shared_colour_does_not_manufacture_a_clash(sample):
    sample["case"]["garments"][1]["colours"] = dict(state="observed", values=["blue"])
    new_synthetic_source(sample)
    p = e12.feedback(**sample)["styling_preview"]
    assert "colour_connection" not in p["supported_hypotheses"]
    assert "different colours need not clash" in p["text"]


def test_ambiguous_or_unsupported_goal_preserves_e11_without_verdict(sample):
    for goal in sample["case"]["goals"]: goal["direction"] = "ambiguous"
    new_synthetic_source(sample)
    assert e12.feedback(**sample) == e12.e11.feedback(**sample)


@pytest.mark.parametrize("which", ["image", "inventory", "unreviewed", "contradictory_colour"])
def test_stale_or_contradictory_sources_refuse(sample, which):
    if which == "image": Image.new("RGB", (608,1080), "red").save(sample["source"]["photo"])
    if which == "inventory": sample["case"]["garments"][0]["colours"]["values"] = ["white"]
    if which == "unreviewed": sample["review"]["operator_checked_transcription"] = False
    if which == "contradictory_colour":
        sample["manual_notes"]["layout"]["areas"][0]["colour"] = "white"; reapprove(sample)
    with pytest.raises(ValueError): e12.feedback(**sample)


def test_no_visual_rule_is_inferred_from_colour_count(sample):
    p = e12.feedback(**sample, requested_assessments=("focal_point", "pattern_competition"))["styling_preview"]
    assert p["supported_hypotheses"] == [] and p["aesthetic_verdict"] is None
    assert all(s["level"] != "subjective_interpretation" for s in p["statements"])


def test_original_e11_output_and_production_interfaces_unchanged(sample):
    prior = e12.e11.feedback(**sample)
    files = [sample["source"][k] for k in ("photo", "record", "draft")]
    raw = [p.read_bytes() for p in files]
    result = e12.feedback(**sample)
    assert result["sections"] == prior["sections"] and result["relationships"] == prior["relationships"]
    assert e12.e11.feedback(**sample) == prior and raw == [p.read_bytes() for p in files]
    backend = Path(__file__).parents[1]
    for file in ("app/api/outfit_review_routes.py", "app/api/outfit_review_pilot_routes.py", "app/development/outfit_review_pilot/store.py"):
        assert "outfit_review_styling_preview" not in (backend / file).read_text(encoding="utf-8")
