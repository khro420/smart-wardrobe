"""E9 uses disposable synthetic images, never inference or production storage."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import socket
import sqlite3
import subprocess
import sys

from PIL import Image
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import outfit_review_localization as e9


@pytest.fixture(autouse=True)
def cpu_isolation(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("E9 must not spawn workers, connect to a service or open a database")
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(sqlite3, "connect", forbidden)


@pytest.fixture
def source(tmp_path):
    photo = tmp_path / "photo.png"
    Image.new("RGB", (608, 1080), "white").save(photo)
    data = dict(captured_source=dict(sha256=sha256(photo.read_bytes()).hexdigest()),
                garments=[dict(id="g1", category="jersey", role="upper", colours={"state": "observed", "values": ["red", "black"]}),
                          dict(id="g3", category="shorts", role="lower", colours={"state": "observed", "values": ["black"]})])
    record = tmp_path / "record.json"
    record.write_text(json.dumps(dict(data=data, sha256=e9.digest(data), received_at="synthetic-test-only")), encoding="utf-8")
    return photo, record, sha256(photo.read_bytes()).hexdigest(), e9.digest(data)


def populated(subject):
    draft = e9.make_draft(subject)
    for region in draft["regions"]:
        region.update(state="proposed", xyxy=[100, 200, 800, 900], method="owner_manual_draft")
    for note in draft["observations"]:
        note.update(state="proposed", text="Synthetic scoped description, not a real observation.")
    e9.rebind_observations(draft)
    return draft


def test_exact_read_only_source_and_determinism(source):
    before = [p.read_bytes() for p in source[:2]]
    subject, png = e9.bind_source(*source)
    assert subject["image"]["width"] == 608 and subject["image"]["height"] == 1080
    assert subject["image"]["coordinates"] == "exif-oriented-full-image-1000-v1"
    assert e9.bind_source(*source) == (subject, png)
    assert before == [p.read_bytes() for p in source[:2]]
    assert e9.make_draft(subject) == e9.make_draft(subject)


@pytest.mark.parametrize("which", ["image", "inventory", "wrapper", "garment_identity", "captured_image"])
def test_source_changes_invalidate_existing_evidence(source, which):
    subject, _ = e9.bind_source(*source)
    old = populated(subject)
    photo, record, image_sha, record_sha = source
    if which == "image":
        Image.new("RGB", (608, 1080), "black").save(photo)
        with pytest.raises(ValueError, match="changed"):
            e9.bind_source(*source)
        return
    value = e9.read(record)
    if which == "inventory":
        value["data"]["garments"][0]["colours"]["values"] = ["white"]
    elif which == "wrapper":
        value["received_at"] = "changed-wrapper"
    elif which == "garment_identity":
        value["data"]["garments"][0]["id"] = "g3"
    else:
        value["data"]["captured_source"]["sha256"] = "0" * 64
    value["sha256"] = e9.digest(value["data"])
    record.write_text(json.dumps(value), encoding="utf-8")
    if which in ("garment_identity", "captured_image"):
        with pytest.raises(ValueError):
            e9.bind_source(photo, record, image_sha, value["sha256"])
    else:
        current, _ = e9.bind_source(photo, record, image_sha, value["sha256"])
        with pytest.raises(ValueError, match="binding"):
            e9.validate_draft(old, current)


def test_missing_regions_and_observations_stay_unknown(source):
    subject, _ = e9.bind_source(*source)
    draft = e9.make_draft(subject)
    result = e9.validate_draft(draft, subject)
    assert result["owner_confirmation"] == "pending" and not result["visually_verified"]
    assert all(r["state"] == "unknown" and r["xyxy"] is None for r in draft["regions"])
    assert all(n["state"] == "unknown" and n["text"] == "" for n in draft["observations"])


@pytest.mark.parametrize("box", [[-1, 0, 200, 300], [0, 0, 1001, 300], [20, 30, 20, 40],
                                [20, 30, 10, 40], [False, 0, 20, 40], [0.1, 0, 20, 40], [0, 0, 20], None])
def test_reuse_strict_region_contract(box):
    with pytest.raises(ValueError):
        e9.region_pixels(box, 608, 1080)


def test_orientation_and_coordinate_scale(tmp_path):
    # EXIF orientation 6 rotates a 128x256 source clockwise to 256x128.
    photo = tmp_path / "rotate.jpg"
    image = Image.new("RGB", (128, 256), "white")
    exif = image.getexif(); exif[274] = 6
    image.save(photo, exif=exif)
    identity, png = e9.prepare_image(photo.read_bytes())
    assert (identity.width, identity.height) == (256, 128)
    with Image.open(BytesIO(png)) as oriented:
        assert oriented.size == (256, 128) and oriented.getexif().get(274, 1) == 1
    assert e9.region_pixels([250, 250, 750, 750], 608, 1080) == [152, 270, 456, 810]


@pytest.mark.parametrize("mutation", ["id", "scope", "ref", "box", "method", "unknown_box", "new_attribute", "approval", "publication"])
def test_no_transfer_or_silent_promotion_and_no_repair(source, mutation):
    subject, _ = e9.bind_source(*source)
    draft = populated(subject)
    if mutation == "id": draft["regions"][0]["garment_id"] = "g3"
    if mutation == "scope": draft["observations"][1]["garment_ids"] = ["g3"]
    if mutation == "ref": draft["observations"][1]["region_refs"] = ["region-g3"]
    if mutation == "box": draft["regions"][0]["xyxy"][0] = 101
    if mutation == "method": draft["regions"][0]["method"] = "model_verified"
    if mutation == "unknown_box": draft["regions"][0]["state"] = "unknown"
    if mutation == "new_attribute": draft["regions"][0]["colour"] = "red"
    if mutation == "approval": draft["owner_confirmation"] = "confirmed"
    if mutation == "publication": draft["publication"] = True
    unchanged = deepcopy(draft)
    with pytest.raises(ValueError):
        e9.validate_draft(draft, subject)
    assert draft == unchanged


def test_operator_checkbox_does_not_confer_authority(source):
    subject, _ = e9.bind_source(*source)
    draft = populated(subject); draft["operator_reviewed"] = True
    result = e9.validate_draft(draft, subject)
    assert result["owner_confirmation"] == "pending" and result["publication"] is False
    assert result["visually_verified"] is False


def test_unknown_notes_cannot_assert_description(source):
    subject, _ = e9.bind_source(*source)
    draft = e9.make_draft(subject); draft["observations"][0]["text"] = "An asserted property"
    with pytest.raises(ValueError): e9.validate_draft(draft, subject)


def test_offline_render_is_private_and_escapes_untrusted_prose(source):
    subject, png = e9.bind_source(*source)
    draft = populated(subject); draft["observations"][0]["text"] = '</script><script>fetch("https://example.com")</script>'
    before = deepcopy(draft)
    html = e9.render_preview(draft, png)
    assert "</script><script>fetch" not in html
    assert "connect-src 'none'" in html and "data:image/png;base64," in html
    assert "__DRAFT__" not in html and "__IMAGE__" not in html and "new WebSocket" not in html
    assert draft == before and "owner_confirmation\": \"pending" in html


def test_no_duplicate_keys_in_imported_review(tmp_path):
    path = tmp_path / "duplicate.json"; path.write_text('{"a":1,"a":2}', encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        e9.read(path)
