"""Synthetic source/occasion controls, not actual wearer or fashion validation."""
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
import outfit_review_occasion_preview as preview


@pytest.fixture(autouse=True)
def no_execution(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("No model, GPU worker, network or database in synthetic trial")
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(sqlite3, "connect", forbidden)


@pytest.fixture
def package(tmp_path):
    # Clearly synthetic test pixel control; no human photograph or consent.
    path = tmp_path / "image.png"
    Image.new("RGB", (128,128), "white").save(path)
    value = dict(case_id="UNIT-SYNTHETIC", synthetic=True, genuine_wearer_submission=False, independent_human_validation=False,
        image=dict(file=path.name, sha256=sha256(path.read_bytes()).hexdigest(), dimensions_px=[128,128]),
        visual_descriptions_as_test_fixture_not_owner_confirmations=[
            dict(id="g1", category="t_shirt", role="upper", primary_colour="black", secondary_detail="small white chest marking/logo", pattern="small graphic/logo, not a large all-over pattern", style="casual"),
            dict(id="g3", category="cargo_pants", role="lower", primary_colour="light beige/khaki", pattern="plain", style="casual"),
            dict(id="g5", category="sneakers", role="footwear", primary_colour="white", pattern="plain or minimal detailing", style="casual")],
        scenarios=[dict(id="social", goal="Synthetic goal: do these pieces look coordinated for a casual outing?", occasion="Cafe meetup with friends", known_requirements="No explicit dress code; casual social setting is the stated intention"),
                   dict(id="business", goal="Synthetic goal: suitable for smart casual, and what could change?", occasion="Company networking dinner", known_requirements="The hypothetical invitation explicitly requires smart casual")])
    write(tmp_path, value)
    return tmp_path


def write(folder, value):
    (folder / "CASE_MANIFEST.json").write_text(json.dumps(value), encoding="utf-8")


def annotate(value, index):
    return dict(scenario_sha256=preview.e6.digest(value["scenarios"][index]), source="checked_developer_synthetic_scenario_annotation",
                operator_checked_complete=True, setting_style="casual" if index == 0 else None,
                dress_code=None if index == 0 else "smart_casual", palette_goal="coordination" if index == 0 else None,
                unresolved_requirements=[])


def run(folder, index):
    value, _ = preview.load_fixture(folder)
    return preview.evaluate(folder, value["scenarios"][index]["id"], annotate(value,index))


def test_same_outfit_different_declared_contexts_have_bounded_distinct_results(package):
    a, b = run(package,0), run(package,1)
    assert a["inventory"] == b["inventory"] and a["inventory_sha256"] == b["inventory_sha256"]
    assert a["styling_assessment"] == "plausible_declared_context_style" and a["suggestions"] == []
    assert a["typed_occasion"]["dress_code"] is None
    assert b["styling_assessment"] == "recorded_requirement_mismatch" and b["appearance_comparison"]["truth"] is False
    assert b["typed_occasion"]["dress_code"] == "smart_casual"
    assert b["suggestions"] and all(not s["owned_alternative"] and not s["guarantee"] and not s["purchase_recommendation"] for s in b["suggestions"])
    assert a["overall_suitability_verdict"] is b["overall_suitability_verdict"] is None
    assert a["synthetic"] and not a["genuine_wearer_submission"] and not b["independent_human_validation"]


def test_ids_and_occasion_names_do_not_decide_the_conclusion(package):
    value, _ = preview.load_fixture(package)
    expected = [run(package,i)["styling_assessment"] for i in (0,1)]
    value["scenarios"][0].update(id="renamed-29", occasion="Company dinner")
    value["scenarios"][1].update(id="renamed-84", occasion="Cafe meetup")
    write(package,value)
    assert [run(package,i)["styling_assessment"] for i in (0,1)] == expected


def test_smart_casual_label_alignment_does_not_ban_categories(package):
    value, _ = preview.load_fixture(package)
    for g in value["visual_descriptions_as_test_fixture_not_owner_confirmations"]: g["style"]="smart_casual"
    write(package,value)
    result = run(package,1)
    assert result["styling_assessment"] == "recorded_style_alignment_not_compliance"
    assert result["suggestions"] == [] and result["overall_suitability_verdict"] is None
    assert result["inventory"][0]["category"] == "t_shirt"


def test_unknown_code_is_not_inferred_from_networking_dinner(package):
    value, _ = preview.load_fixture(package)
    value["scenarios"][1]["known_requirements"]="No explicit dress code"
    write(package,value)
    annotation=annotate(value,1);annotation["dress_code"]=None
    result=preview.evaluate(package,"business",annotation)
    assert result["styling_assessment"]=="unresolved" and not result["suggestions"]
    assert result["typed_occasion"]["dress_code"] is None
    assert result["appearance_comparison"]["source_kind"] == "unspecified"


def test_explicit_requirement_takes_priority_over_general_casual_intent(package):
    value, _ = preview.load_fixture(package)
    value["scenarios"][1]["known_requirements"] += "; a casual social appearance is otherwise intended"
    write(package,value)
    annotation=annotate(value,1);annotation["setting_style"]="casual"
    result=preview.evaluate(package,"business",annotation)
    assert result["appearance_comparison"]["target_style"]=="smart_casual"
    assert result["appearance_comparison"]["truth"] is False


def test_unknown_styles_abstain_without_replacement(package):
    value, _ = preview.load_fixture(package)
    for g in value["visual_descriptions_as_test_fixture_not_owner_confirmations"]:g["style"]="unknown"
    write(package,value)
    b=run(package,1)
    assert b["appearance_comparison"]["truth"] is None and not b["suggestions"]
    assert "Some style labels remain unknown" in b["text"]


def test_known_mismatch_not_dropped_when_extra_requirements_unresolved(package):
    value, _ = preview.load_fixture(package)
    annotation=annotate(value,1);annotation["unresolved_requirements"]=["Unverified rain protection"]
    result=preview.evaluate(package,"business",annotation)
    assert result["appearance_comparison"]["truth"] is False
    assert result["styling_assessment"]=="unresolved_stated_requirements" and not result["suggestions"]
    assert "do not align" in result["text"] and "Additional stated requirements" in result["text"]


def test_fixture_unknowns_provenance_and_e6_fallback_preserved(package):
    value, _ = preview.load_fixture(package);annotation=annotate(value,0)
    typed=preview.ScenarioAnnotation.model_validate_json(json.dumps(annotation))
    case,candidate,_=preview.project(value,value["scenarios"][0],typed)
    result=run(package,0)
    assert result["e6"]==preview.e6.feedback(case,candidate)
    assert result["inventory"][1]["colours"]==dict(state="uncertain",values=["beige","khaki"])
    assert result["inventory"][2]["pattern"]==dict(state="unknown",values=[])
    assert "small chest marking" in result["colour_note"] and "whole-palette judgment remains open" in result["colour_note"]
    assert all(r["origin"]=="developer_declared_synthetic_fixture_not_owner_or_model" for r in result["fixture_references"].values())
    assert result["e12_compatibility"]["available"] is False
    assert not result["production_activation"] and result["scores"] is None
    assert all("material" not in g and "fit" not in g and "comfort" not in g for g in result["inventory"])


@pytest.mark.parametrize("change",["verdict","unsupported_code","wrong_source","unreviewed"])
def test_unapproved_or_unsupported_judgments_refuse(package,change):
    value, _=preview.load_fixture(package);annotation=annotate(value,1)
    if change=="verdict":annotation["verdict"]="appropriate"
    if change=="unsupported_code":annotation["dress_code"]="business_evening"
    if change=="wrong_source":annotation["dress_code"]="formal"
    if change=="unreviewed":annotation["operator_checked_complete"]=False
    with pytest.raises(ValueError):preview.evaluate(package,"business",annotation)


@pytest.mark.parametrize("change",["image","scenario","real_flag","path"])
def test_stale_or_nonsynthetic_package_rejected(package,change):
    value, _=preview.load_fixture(package);annotation=annotate(value,0)
    if change=="image":Image.new("RGB",(128,128),"black").save(package/"image.png")
    if change=="scenario":value["scenarios"][0]["goal"]="Changed source"
    if change=="real_flag":value["synthetic"]=False
    if change=="path":value["image"]["file"]="../other.png"
    write(package,value)
    with pytest.raises(ValueError):preview.evaluate(package,"social",annotation)


def test_no_production_routes_or_source_mutation(package):
    before={p.name:p.read_bytes() for p in package.iterdir()};result=run(package,0)
    assert result==run(package,0) and before=={p.name:p.read_bytes() for p in package.iterdir()}
    for name in ("outfit_review_routes.py","outfit_review_pilot_routes.py"):
        assert "outfit_review_occasion_preview" not in (Path(__file__).parents[1]/"app/api"/name).read_text(encoding="utf-8")
