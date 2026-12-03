"""ReviewService owns candidate corrections and preferred-media decisions."""

import json
from typing import Literal
from fastapi import HTTPException
from app.application.ports.workflow_runtime import connection, media_path_for_owner, runtime, utcnow
from app.application.wardrobe import owner_style_confirmation as style_confirmation, owner_colour_family
from app.application.wardrobe import description_projector as description

from app.domain.value_objects.garment_attributes import GARMENT_STRUCTURE
from app.application.garment_processing.processing_job_service import get_job
from app.application.garment_processing import automatic_garment_finalization as automatic
from app.domain.value_objects.saved_attribute_evidence import KEY as SOURCE_KEY, source_record
from app.application.ports.workflow_runtime import reconstruct_mirrored_garment_png


def confirm_reviewed_candidates(job_id: str, user_id: str, profile_id: str, item_ids: list[str], save_mode: str, outfit_name: str | None, admission_mode: str = automatic.MANUAL) -> dict:
    if admission_mode == automatic.MODE:
        if save_mode != 'garments':
            raise HTTPException(422, 'Automatic saving creates garments only.')
        result = runtime().confirmed_writer.save_automatically_processed_candidates(job_id, user_id, item_ids, profile_id=profile_id)
        if result['admission']['state'] != 'saved':
            raise HTTPException(409, {'code': result['admission']['reason'], 'message': 'Automatic saving could not finish. Check the processing details.', 'admission': result['admission']})
        return result
    if admission_mode != automatic.MANUAL:
        raise HTTPException(422, 'Unapproved admission mode.')
    return runtime().confirmed_writer.save_confirmed_candidates(job_id, user_id, item_ids, save_mode, outfit_name, profile_id=profile_id)


def create_mirrored_reconstruction(job_id: str, item_id: str, user_id: str, profile_id: str, replace: bool = False, mirrored_side: Literal["left", "right"] = "right") -> dict:
    """Create an owner-requested, review-only mirror alternative from the crop."""
    with connection() as conn:
        job = conn.execute("SELECT status FROM processing_jobs WHERE id=? AND user_id=? AND profile_id=?", (job_id, user_id, profile_id)).fetchone()
        if not job:
            raise HTTPException(404, "Processing job was not found.")
        if job["status"] != "review_required":
            raise HTTPException(409, "Only review-required jobs can create a mirrored preview.")
        item = conn.execute("SELECT * FROM processing_items WHERE id=? AND job_id=?", (item_id, job_id)).fetchone()
        if not item:
            raise HTTPException(404, "Processing candidate was not found.")
        if item["mirror_media_id"] and not replace:
            return get_job(job_id, user_id, profile_id)
        crop_media_id = item["crop_media_id"]

    crop_path, _ = media_path_for_owner(crop_media_id, user_id)
    mirrored = reconstruct_mirrored_garment_png(crop_path.read_bytes(), mirrored_side)
    if not mirrored:
        raise HTTPException(422, "This segmentation crop does not clearly contain one mirrored half of a garment.")
    mirror_media_id = runtime().media.store_bytes(mirrored.png_bytes, user_id, "mirrored_garment_reconstruction")
    metadata = {
        "generated": True,
        "method": "horizontal_mirror_from_observed_half_v1",
        "mirrored_side": mirrored_side,
        "seam_side": mirrored.seam_side,
        "edge_coverage": mirrored.edge_coverage,
        "source_size": list(mirrored.source_size),
        "requires_review": True,
    }
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        item = conn.execute("SELECT attributes_json,mirror_media_id FROM processing_items WHERE id=? AND job_id=?", (item_id, job_id)).fetchone()
        if not item:
            raise HTTPException(404, "Processing candidate was not found.")
        if not item["mirror_media_id"] or replace:
            attrs = json.loads(item["attributes_json"])
            attrs["mirrored_reconstruction"] = metadata
            conn.execute("UPDATE processing_items SET mirror_media_id=?, attributes_json=? WHERE id=?", (mirror_media_id, json.dumps(attrs, allow_nan=False), item_id))
    return get_job(job_id, user_id, profile_id)


def review_job(job_id: str, user_id: str, profile_id: str, updates: list[dict]) -> dict:
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        job = conn.execute("SELECT status FROM processing_jobs WHERE id=? AND user_id=? AND profile_id=?", (job_id, user_id, profile_id)).fetchone()
        if not job:
            raise HTTPException(404, "Processing job was not found.")
        if job["status"] != "review_required":
            raise HTTPException(409, "Only review-required jobs can be updated.")
        from app.domain.value_objects.garment_description_evidence import encode
        typed_actions = [u['description_update'] for u in updates if u.get('description_update') is not None]
        if typed_actions and len(encode(typed_actions)) > 262144:
            raise HTTPException(422, 'Typed review batch exceeds encoding limit.')
        for update in updates:
            item = conn.execute("SELECT * FROM processing_items WHERE id=? AND job_id=?", (update["item_id"], job_id)).fetchone()
            if not item:
                raise HTTPException(404, "Processing candidate was not found.")
            from app.application.wardrobe import verified_subtype_service as subtype
            subtype_update=update.pop('subtype_update',None)
            if subtype.enabled() and ('category' in update or 'preferred_media' in update):
                prior=subtype.source(conn,user_id,item)
                if any(e['subtype']=='blouse' for e in prior['events']):
                    from app.application.wardrobe.wearer_category_service import require_categories
                    require_categories(conn,user_id,profile_id,[item])
            attrs = json.loads(item["attributes_json"])
            if {style_confirmation.KEY, owner_colour_family.KEY, SOURCE_KEY, automatic.KEY, description.KEY, description.RAW_KEY, 'wearer_category_eligibility','verified_subtype','verified_subtype_evidence','garment_subtype_events_v1'}.intersection(update.get('attributes') or {}):
                raise HTTPException(422, 'Style confirmation metadata is server-owned.')
            try:
                update, description_plan = description.prepare_update(item, user_id, update, runtime().description_policy, candidate=True)
            except description.DescriptionUpdateError as exc:
                raise HTTPException(exc.status, str(exc)) from exc
            attrs.update(update.get("attributes") or {})
            if update.get("name"):
                attrs["name"] = update["name"]
            if update.get("category"):
                # Retain detected_category/confidence as model evidence; the
                # reviewed category becomes Garment.category on confirmation.
                attrs["reviewed_category"] = update["category"]
                role, layering = GARMENT_STRUCTURE.get(update["category"], ("garment", None))
                attrs.update(garment_type=role, layering_index=layering)
            if "primary_colour" in update:
                attrs["primary_colour"] = update["primary_colour"]
                attrs["primary_color"] = update["primary_colour"]
            if "pattern" in update:
                attrs["pattern"] = update["pattern"]
            preferred_id = item["preferred_media_id"]
            if update.get("preferred_media"):
                preferred_id = {
                    "crop": item["crop_media_id"],
                    "vtoff": item["vtoff_media_id"],
                    "mirror": item["mirror_media_id"],
                }.get(update["preferred_media"])
                if not preferred_id:
                    raise HTTPException(422, "That garment representation is unavailable.")
            media_path_for_owner(preferred_id, user_id)
            action = update.get('style_confirmation')
            if action is not None:
                if update['decision'] != 'accepted' or 'style' not in (update.get('attributes') or {}):
                    raise HTTPException(422, 'Explicitly select a style when accepting the candidate.')
                category = attrs.get('reviewed_category') or item['detected_category']
                style = style_confirmation.validate_action(action, style_confirmation.candidate_revision(item, user_id), attrs, category)
                attrs[style_confirmation.KEY] = style_confirmation.event(user_id, item['id'], job_id,
                    category, preferred_id, style, utcnow(), 'candidate_accept')
            elif update['decision'] != 'accepted' or not style_confirmation.pending_current(attrs.get(style_confirmation.KEY), item, user_id, attrs, preferred_id):
                attrs.pop(style_confirmation.KEY, None)
            if 'category' in update or 'preferred_media' in update or 'style' in (update.get('attributes') or {}):
                previous = attrs.get(SOURCE_KEY)
                origin, contributor = 'unknown', 'unrecorded_prior_style'
                if isinstance(previous, dict) and isinstance(previous.get('style'), dict):
                    origin = previous['style'].get('origin', 'unknown')
                    contributor = previous['style'].get('contributor', 'unrecorded_prior_style')
                if 'style' in (update.get('attributes') or {}):
                    origin, contributor = 'owner_supplied', 'authenticated_candidate_correction'
                attrs[SOURCE_KEY] = source_record(attrs, user_id, attrs.get('reviewed_category') or item['detected_category'], preferred_id, utcnow(), origin, contributor)
            try:
                description.finish_update(item, user_id, attrs, attrs.get('reviewed_category') or item['detected_category'], preferred_id, description_plan, runtime().description_policy, utcnow(), candidate=True,
                                          name=attrs.get('name'), primary_colour=attrs.get('primary_colour'), pattern=attrs.get('pattern'))
            except description.DescriptionUpdateError as exc:
                raise HTTPException(exc.status, str(exc)) from exc
            if update.get('colour_family_confirmation') is not None and update['decision']!='accepted':raise HTTPException(422,'Confirm a colour family only when accepting a candidate.')
            owner_colour_family.apply(item,user_id,attrs,attrs.get('reviewed_category') or item['detected_category'],preferred_id,attrs.get('primary_colour'),update.get('colour_family_confirmation'),utcnow(),candidate=True)
            from app.application.wardrobe import wearer_category_service as categories
            attrs.pop('wearer_category_eligibility',None)
            if subtype_update is not None:
                subtype.review(conn,user_id,profile_id,{**dict(item),'attributes_json':json.dumps(attrs),'preferred_media_id':preferred_id},subtype_update)
            if update['decision']=='accepted' or 'category' in update:
                categories.require_categories(conn,user_id,profile_id,[{**dict(item),'attributes_json':json.dumps(attrs),'preferred_media_id':preferred_id}])
            conn.execute("UPDATE processing_items SET review_status=?, attributes_json=?, preferred_media_id=? WHERE id=?", (
                update["decision"], json.dumps(attrs, allow_nan=False), preferred_id, item["id"]
            ))
    result = get_job(job_id, user_id, profile_id)
    if result['admission']['mode'] == automatic.MODE:
        runtime().confirmed_writer.save_automatically_processed_candidates(job_id, user_id, profile_id=profile_id)
        result = get_job(job_id, user_id, profile_id)
    return result
