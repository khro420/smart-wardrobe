"""E9 offline localization drafts. No model, server, DB or confirmation authority.

Reuse the review's EXIF-oriented image identity and Box contract. Browser exports
are untrusted drafts, even when the operator says they reviewed them. Geometric
validity cannot establish that a box encloses the named garment.
"""
import argparse
from base64 import b64encode
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json

from app.application.outfit_review.contract import Box
from app.application.outfit_review.images import prepare_image

VERSION = "offline-garment-localization-e9-0.1.0"
IMAGE_SHA = "c7937f0d389e5f15660841965729b7ab26630af9a95b564df214e8256daed336"
RECORD_SHA = "31d30299664d6e2c464ef80f4b9050ebd9959ceaf76647f7f559142c4842dafe"
SCOPES = {"colour_placement": ["g1", "g3"], "graphic_concentration": ["g1"]}


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def bind_source(photo, record_path, image_sha, record_sha):
    """Fresh read-only binding; changed bytes, revision or identities fail closed."""
    payload = Path(photo).read_bytes()
    raw_record = Path(record_path).read_bytes()
    record = read(record_path)
    if sha256(payload).hexdigest() != image_sha or digest(record["data"]) != record_sha or record["sha256"] != record_sha:
        raise ValueError("Image or inventory revision changed")
    data = record["data"]
    if data["captured_source"]["sha256"] != image_sha:
        raise ValueError("Inventory belongs to another photograph")
    garments = data["garments"]
    if [(g["id"], g["category"], g["role"]) for g in garments] != [("g1", "jersey", "upper"), ("g3", "shorts", "lower")]:
        raise ValueError("Wrong or duplicate garment identities")
    identity, png = prepare_image(payload)
    subject = dict(image=identity.model_dump(mode="json"), record_sha256=record_sha,
                   record_file_sha256=sha256(raw_record).hexdigest(), garments=deepcopy(garments))
    subject["subject_sha256"] = digest(subject)
    return subject, png


def region_pixels(xyxy, width, height):
    """Display rectangle only; never a segmentation mask or coverage measure."""
    box = Box.model_validate_json(json.dumps({"xyxy": xyxy}))
    return [box.xyxy[0] * width / 1000, box.xyxy[1] * height / 1000,
            box.xyxy[2] * width / 1000, box.xyxy[3] * height / 1000]


def make_draft(subject):
    return dict(version=VERSION, subject=deepcopy(subject), owner_confirmation="pending",
                research_only=True, publication=False, operator_reviewed=False,
                regions=[dict(id="region-" + g["id"], garment_id=g["id"], state="unknown", xyxy=None,
                              method="unlocalized") for g in subject["garments"]],
                observations=[dict(type=kind, garment_ids=ids[:], state="unknown", text="",
                                   region_refs=[], region_bindings_sha256=digest([]),
                                   provenance="manual_inspection_draft_not_model") for kind, ids in SCOPES.items()])


def observation_regions(draft, kind):
    return [r for r in draft["regions"] if r["garment_id"] in SCOPES[kind] and r["state"] == "proposed"]


def rebind_observations(draft):
    """Only used while editing; validation NEVER repairs stale imported drafts."""
    for note in draft["observations"]:
        regions = observation_regions(draft, note["type"])
        note["region_refs"] = [r["id"] for r in regions]
        note["region_bindings_sha256"] = digest(regions)


def validate_draft(draft, current_subject):
    base = make_draft(current_subject)
    if set(draft) != set(base) or draft["version"] != VERSION or digest(draft["subject"]) != digest(current_subject):
        raise ValueError("Stale or mismatched image/inventory binding")
    if draft["owner_confirmation"] != "pending" or draft["research_only"] is not True or draft["publication"] is not False:
        raise ValueError("Offline drafts cannot confer owner authority or publication")
    if type(draft["operator_reviewed"]) is not bool:
        raise ValueError("Invalid unverified operator assertion")
    if not isinstance(draft["regions"], list) or len(draft["regions"]) != 2:
        raise ValueError("Require exact garment region slots")
    for region, expected in zip(draft["regions"], base["regions"]):
        if set(region) != set(expected) or any(region[k] != expected[k] for k in ("id", "garment_id")):
            raise ValueError("Cross-garment region binding")
        if region["state"] == "unknown":
            if region["xyxy"] is not None or region["method"] != "unlocalized":
                raise ValueError("Unknown region must remain unlocalized")
        elif region["state"] == "proposed" and region["method"] in ("assistant_manual_photo_inspection", "owner_manual_draft"):
            region_pixels(region["xyxy"], current_subject["image"]["width"], current_subject["image"]["height"])
        else:
            raise ValueError("No verified region authority in this offline tool")
    if not isinstance(draft["observations"], list) or len(draft["observations"]) != 2:
        raise ValueError("Require exactly the two scoped observations")
    for note, expected in zip(draft["observations"], base["observations"]):
        if set(note) != set(expected) or any(note[k] != expected[k] for k in ("type", "garment_ids", "provenance")):
            raise ValueError("Cross-garment observation scope or provenance")
        if note["state"] not in ("proposed", "unknown") or not isinstance(note["text"], str) or len(note["text"]) > 600:
            raise ValueError("Invalid observation draft")
        if (note["state"] == "unknown" and note["text"]) or (note["state"] == "proposed" and not note["text"].strip()):
            raise ValueError("Unknown has no asserted description; proposals require text")
        regions = observation_regions(draft, note["type"])
        if note["region_refs"] != [r["id"] for r in regions] or note["region_bindings_sha256"] != digest(regions):
            raise ValueError("Changed or wrong region references; explicitly review dependent observations")
    return dict(structural_binding_valid=True, visually_verified=False, owner_confirmation="pending",
                publication=False, note="Operator assertions, IDs and boxes do not prove semantic support or identity.")


def render_preview(draft, png):
    validate_draft(draft, draft["subject"])
    template = Path(__file__).with_name("outfit_review_localization.html").read_text(encoding="utf-8")
    embedded = json.dumps(draft, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return template.replace("__IMAGE__", b64encode(png).decode()).replace("__DRAFT__", embedded)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--e8-source", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--draft", type=Path, help="Validate an untrusted browser export; never confirms it")
    args = parser.parse_args()
    source = read(args.e8_source)
    if source["image_sha256"] != IMAGE_SHA or source["record_sha256"] != RECORD_SHA:
        raise ValueError("Not the frozen E8 source")
    subject, png = bind_source(source["photo"], source["record"], IMAGE_SHA, RECORD_SHA)
    if args.draft:
        print(json.dumps(validate_draft(read(args.draft), subject), indent=2))
    elif args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        draft = make_draft(subject)
        (args.output / "DRAFT.json").write_text(json.dumps(draft, indent=2), encoding="utf-8")
        (args.output / "OWNER_REVIEW.html").write_text(render_preview(draft, png), encoding="utf-8")
        print("Created private offline drafts; no owner confirmation or production admission.")


if __name__ == "__main__":
    main()
