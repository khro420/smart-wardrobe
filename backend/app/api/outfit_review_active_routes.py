"""Active Student 1 reviewer; same account/authentication and existing evaluator."""
from functools import lru_cache
import os
from pathlib import Path
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,UploadFile,Form,Response
from starlette.concurrency import run_in_threadpool
from pydantic import Field,field_validator

from app.api.outfit_review_routes import owner
from app.api.outfit_review_pilot_routes import ExtractPhoto,Evaluate,local_transport,invoke
from app.application.outfit_review.active_store import ActiveStore,VERSION
from app.application.outfit_review.runtime import enabled
from app.development.outfit_review_pilot import store,student1_analysis as source,student1_runtime
from app.development.outfit_review_pilot.occasion_view import VERSION as OCCASION_VERSION
from app.development.outfit_review_pilot.quick_feedback import VERSION as FEEDBACK_VERSION
from app.development.outfit_review_pilot.occasion_view import ReviewRequestConfirmation


class ActiveEvaluate(Evaluate):
    # The store retains historical confirmation validation for requests without
    # the structured-review version; Formal E4 keeps its original DTO as well.
    goal:str=Field(max_length=600)
    occasion_review:ReviewRequestConfirmation|None=None
    review_request_version:Literal['outfit-review-request-1.0.0','outfit-review-request-1.1.0','outfit-review-request-1.2.0','outfit-review-request-1.2.1','outfit-review-request-1.2.2','outfit-review-request-1.2.3','outfit-review-request-1.2.4','outfit-review-request-1.2.5','outfit-review-request-1.2.6','outfit-review-request-1.2.7','outfit-review-request-1.2.8','outfit-review-request-1.2.9','outfit-review-request-1.2.10','outfit-review-request-1.3.0','outfit-review-request-1.3.1','outfit-review-request-1.3.2','outfit-review-request-1.4.0','outfit-review-request-1.5.0']|None=None

    @field_validator('review_request_version')
    @classmethod
    def selected_candidate(cls,value):
        from app.application.outfit_review import review_dispatch
        if value==review_dispatch.CANDIDATE and review_dispatch.selected()!=value:
            if review_dispatch.selected() not in (review_dispatch.PRACTICAL,review_dispatch.DIVERSE,review_dispatch.COLOUR,review_dispatch.PATTERN,review_dispatch.STABLE,review_dispatch.SCENARIO,review_dispatch.CONVERSATION,review_dispatch.OCCASION,review_dispatch.SHARED,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer candidate is inactive; refresh the page')
        if value==review_dispatch.PRACTICAL and review_dispatch.selected() not in (value,review_dispatch.DIVERSE,review_dispatch.COLOUR,review_dispatch.PATTERN,review_dispatch.STABLE,review_dispatch.SCENARIO,review_dispatch.CONVERSATION,review_dispatch.OCCASION,review_dispatch.SHARED,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.DIVERSE and review_dispatch.selected() not in (value,review_dispatch.COLOUR,review_dispatch.PATTERN,review_dispatch.STABLE,review_dispatch.SCENARIO,review_dispatch.CONVERSATION,review_dispatch.OCCASION,review_dispatch.SHARED,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.COLOUR and review_dispatch.selected() not in (value,review_dispatch.PATTERN,review_dispatch.STABLE,review_dispatch.SCENARIO,review_dispatch.CONVERSATION,review_dispatch.OCCASION,review_dispatch.SHARED,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.PATTERN and review_dispatch.selected() not in (value,review_dispatch.STABLE,review_dispatch.SCENARIO,review_dispatch.CONVERSATION,review_dispatch.OCCASION,review_dispatch.SHARED,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.STABLE and review_dispatch.selected() not in (value,review_dispatch.SCENARIO,review_dispatch.CONVERSATION,review_dispatch.OCCASION,review_dispatch.SHARED,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.SCENARIO and review_dispatch.selected() not in (value,review_dispatch.CONVERSATION,review_dispatch.OCCASION,review_dispatch.SHARED,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.CONVERSATION and review_dispatch.selected() not in (value,review_dispatch.OCCASION,review_dispatch.SHARED,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.OCCASION and review_dispatch.selected() not in (value,review_dispatch.SHARED,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.SHARED and review_dispatch.selected() not in (value,review_dispatch.MANUAL,review_dispatch.CATEGORY,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.MANUAL and review_dispatch.selected() not in (value,review_dispatch.CATEGORY):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.CATEGORY and review_dispatch.selected() not in (value,review_dispatch.MULTI,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.MULTI and review_dispatch.selected() not in (value,review_dispatch.SHOPPING,review_dispatch.INTENT,review_dispatch.CONSOLIDATED):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.INTENT and review_dispatch.selected()!=value:raise ValueError('This reviewer version is inactive')
        if value==review_dispatch.SHOPPING and review_dispatch.selected() not in (value,review_dispatch.INTENT):raise ValueError('This reviewer version is inactive; refresh the page')
        if value==review_dispatch.CONSOLIDATED and review_dispatch.selected()!=value:raise ValueError('This reviewer version is inactive')
        return value

router=APIRouter(prefix='/outfit-reviews/clothes',tags=['outfit-review'],dependencies=[Depends(local_transport)])


@lru_cache(maxsize=1)
def instance():
    from app.application.outfit_review.temporary_store import TemporaryStore
    root=Path(os.getenv('LOCALAPPDATA',Path.home()/'.cache'))/'SmartWardrobe/active-outfit-review-temporary-v2'
    return TemporaryStore(root,store.instance())


def service():
    if not enabled():raise HTTPException(503,'Outfit Review is disabled on this backend')
    return instance()


@router.get('/capabilities')
def capabilities(user:str=Depends(owner)):
    from app.application.outfit_review.student1_review_execution import enabled as desktop_enabled
    from app.application.outfit_review.review_dispatch import capabilities as request_capabilities
    return dict(enabled=enabled(),session_version=VERSION,recognition_source='Student 1',
        student1_extraction_version=source.VERSION,student1_extraction_enabled=enabled() and student1_runtime.available(),
        analysis_enabled=False,quick_feedback_version=FEEDBACK_VERSION,occasion_feedback_version=OCCASION_VERSION,
        photo_ttl_seconds=ActiveStore.TTL,automatic_recognition='student1_only',feedback_version='existing_e14c_e15',
        operational_storage='temporary-review-storage-2.0.0',request_cache_capacity=16,request_rate_per_minute=12,absolute_photo_expiry=True,numeric_scoring=False,device_policy='student1_as_configured',partial_appearance_version=ActiveStore.occasion_feedback_version,
        **request_capabilities(),
        extraction_admission_profile='monitored_desktop_v1' if desktop_enabled() else 'strict_quiet_v1')


@router.get('/readiness')
def readiness(user:str=Depends(owner)):
    if not enabled():raise HTTPException(503,'Outfit Review is disabled on this backend')
    from app.application.outfit_review.student1_review_execution import enabled as desktop_enabled,readiness as desktop_readiness
    if desktop_enabled():return desktop_readiness()
    from app.application.outfit_review.readiness import check
    return check()  # No store instance, upload, attempt or worker is created.


@router.post('/photos',status_code=201)
async def upload(file:UploadFile,permission:bool=Form(),user:str=Depends(owner),app=Depends(service)):
    try:return await run_in_threadpool(invoke,app.upload,user,await file.read(store.MAX_IMAGE+1),file.content_type,permission)
    finally:await file.close()


@router.post('/sessions/manual',status_code=201)
def manual_session(user:str=Depends(owner),app=Depends(service)):
    return invoke(app.create_manual,user)


@router.get('/photos/{id}')
def photo(id:str,user:str=Depends(owner),app=Depends(service)):
    return Response(invoke(app.photo_bytes,user,id),media_type='image/png',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})


@router.post('/photos/{id}/extract')
async def extract(id:str,body:ExtractPhoto,user:str=Depends(owner),app=Depends(service)):
    return await run_in_threadpool(invoke,app.extract,user,id,body.model_dump(mode='json'))


@router.get('/photos/{id}/extraction')
def latest(id:str,user:str=Depends(owner),app=Depends(service)):
    value=invoke(source.latest,app,user,id)
    return app.with_expiry(user,id,value)


@router.get('/photos/{id}/extraction/{request_id}')
def status(id:str,request_id:str,user:str=Depends(owner),app=Depends(service)):
    value=invoke(source.status,app,user,id,request_id)
    return app.with_expiry(user,id,value)


@router.post('/photos/{id}/extraction/{request_id}/cancel')
def cancel(id:str,request_id:str,user:str=Depends(owner),app=Depends(service)):
    return invoke(source.cancel,app,user,id,request_id)


@router.get('/photos/{id}/extraction/{request_id}/items/{item}/{kind}')
def asset(id:str,request_id:str,item:str,kind:str,user:str=Depends(owner),app=Depends(service)):
    return Response(invoke(source.asset,app,user,id,request_id,item,kind),media_type='image/png',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})


@router.post('/photos/{id}/evaluate')
def evaluate(id:str,body:ActiveEvaluate,user:str=Depends(owner),app=Depends(service)):
    if body.mode!='quick' or body.analysis_source:raise HTTPException(422,'Use Student 1/manual confirmation in the active reviewer')
    return invoke(app.evaluate,user,id,body.model_dump(mode='json'))


@router.get('/history')
def history(user:str=Depends(owner),app=Depends(service)):
    return invoke(app.history,user)


@router.get('/legacy')
def legacy(user:str=Depends(owner)):
    from app.api.outfit_review_routes import service as old_service
    app=old_service()
    with app.lock:
        app.prune()
        return dict(items=[dict(id=e.id,state=e.state,confirmed=e.confirmation is not None)
            for e in app.entries.values() if e.owner==user])
