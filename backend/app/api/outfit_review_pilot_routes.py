"""Default-off loopback/authenticated local pilot, independent of AI review routes."""
import ipaddress
import json
from typing import Literal
from urllib.parse import urlsplit
from fastapi import APIRouter,Depends,Header,HTTPException,Request,Response,UploadFile,Form
from pydantic import BaseModel,ConfigDict,Field,StrictBool,model_validator
from starlette.concurrency import run_in_threadpool
from app.infrastructure.security import current_user_id
from app.development.outfit_review_pilot.store import enabled,instance,PilotFailure,MAX_IMAGE
from app.development.outfit_review_pilot.quick_feedback import VERSION
from app.development.outfit_review_pilot import occasion_view,analysis,student1_analysis
import os


def local(request:Request,response:Response):
    if os.getenv('SMART_WARDROBE_ENVIRONMENT','').lower()!='development':raise HTTPException(404,'Local development only')
    return local_transport(request,response)


def local_transport(request:Request,response:Response):
    response.headers['Cache-Control']='no-store';response.headers['X-Content-Type-Options']='nosniff'
    def loopback(value):
        try:
            address=ipaddress.ip_address(value)
            return (getattr(address,'ipv4_mapped',None) or address).is_loopback
        except ValueError:return False
    if not request.client or not loopback(request.client.host):raise HTTPException(404,'Local access only')
    if request.url.hostname not in ('localhost','127.0.0.1','::1'):raise HTTPException(404,'Local development only')
    if request.headers.get('forwarded'):raise HTTPException(403,'Unsupported forwarding')
    if any(not loopback(s.strip()) for s in request.headers.get('x-forwarded-for','').split(',') if s.strip()):raise HTTPException(403,'Remote forwarding is not allowed')
    for header in ('origin','x-forwarded-host'):
        value=request.headers.get(header)
        if value:
            try:
                parsed=urlsplit(value if header=='origin' else '//'+value)
                valid=(len(value)<=512 and ',' not in value and parsed.hostname in ('localhost','127.0.0.1','::1')
                    and parsed.username is None and not parsed.path and not parsed.query and not parsed.fragment
                    and (header!='origin' or parsed.scheme in ('http','https')))
                parsed.port  # Also validate malformed/non-numeric ports.
            except ValueError:valid=False
            if not valid:raise HTTPException(403,'Local origin required')


async def owner(authorization:str|None=Header(default=None)):
    if not authorization:raise HTTPException(401,'Sign in to use this private pilot')
    return await current_user_id(authorization=authorization,x_user_id=None)


def service():
    if not enabled():raise HTTPException(503,'Local outfit pilot is disabled; enable its separate development opt-in')
    return instance()


def invoke(fn,*args):
    try:return fn(*args)
    except PilotFailure as error:raise HTTPException(error.status,str(error)) from None
    except (ValueError,KeyError,TypeError) as error:raise HTTPException(422,str(error)[:450]) from None
    except OSError:raise HTTPException(409,'Private pilot input is missing or unavailable; check the current study') from None


class Strict(BaseModel):model_config=ConfigDict(extra='forbid')
class Fact(Strict):
    state:Literal['observed','uncertain','unknown'];values:list[str]=Field(max_length=4)
class Garment(Strict):
    id:str=Field(min_length=1,max_length=64);category:str=Field(max_length=30);role:str=Field(max_length=30)
    colours:Fact;pattern:Fact;style:Fact
    sleeve_length:Fact|None=None;sleeve_state:Fact|None=None
    @model_validator(mode='after')
    def sleeve_values(self):
        from app.application.outfit_review.contract import SLEEVES,ROLL,Fact as Value
        for field,allowed in [('sleeve_length',SLEEVES),('sleeve_state',ROLL)]:
            item=getattr(self,field)
            if item is None:continue
            Value.model_validate_json(item.model_dump_json())
            if not set(item.values)<=allowed or item.state=='observed' and len(item.values)!=1:
                raise ValueError('Use supported sleeve values and preserve uncertain alternatives')
            if self.role not in ('upper','outerwear','one_piece') and item.state!='unknown':
                raise ValueError('Sleeve details are not applicable to this garment role')
        return self
class Layer(Strict):
    over:str=Field(max_length=64);under:str=Field(max_length=64);wearer_confirmed:bool
class PreviewOptions(Strict):
    intentional_colour_difference:bool=False
    occasion_use:Literal['unspecified','informal_physical_activity']='unspecified'
    occasion_use_source:str|None=Field(default=None,max_length=1600)
    footwear_outside_review:bool=False
class CategoryReview(Strict):
    id:str=Field(min_length=1,max_length=64)
    category:str=Field(min_length=1,max_length=30)
class AnalysisSource(Strict):
    request_id:str=Field(pattern='^[0-9a-f]{32}$')
    observation_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    reviewed:StrictBool
    projection_version:Literal['quick-photo-partial-proposals-e16b-0.1.0']|None=None
    category_reviews:list[CategoryReview]|None=Field(default=None,max_length=24)
class AnalyzePhoto(Strict):
    mode:Literal['quick']
    request_id:str=Field(pattern='^[0-9a-f]{32}$')
    gpu_available:StrictBool;games_closed:StrictBool;real_photo_confirmed:StrictBool
    initial_draft:list[Garment]=Field(default_factory=list,max_length=24)
    initial_layers:list[Layer]=Field(default_factory=list,max_length=24)
class ExtractPhoto(Strict):
    mode:Literal['quick'];request_id:str=Field(pattern='^[0-9a-f]{32}$')
    execution_permitted:StrictBool;games_closed:StrictBool;jobs_idle:StrictBool;real_photo_confirmed:StrictBool
    desktop_activity_permitted:StrictBool=False
    initial_draft:list[Garment]=Field(default_factory=list,max_length=24)
    initial_layers:list[Layer]=Field(default_factory=list,max_length=24)
class GarmentSelection(Strict):
    id:str=Field(min_length=1,max_length=64)
    decision:Literal['keep','wrong_person','false_detection','duplicate','removed_by_user']
class Student1Source(Strict):
    request_id:str=Field(pattern='^[0-9a-f]{32}$');capture_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    reviewed:StrictBool;garment_reviews:list[GarmentSelection]=Field(max_length=24)
class Evaluate(Strict):
    mode:Literal['quick','formal'];case_id:Literal['REAL-DEV-01','REAL-DEV-02','REAL-DEV-03','REAL-DEV-04']='REAL-DEV-01'
    goal:str=Field(min_length=1,max_length=600);occasion:str=Field(max_length=1600);requirements:str=Field(max_length=3000)
    palette_goal:Literal['not_requested','coordination','ambiguous','out_of_scope']
    style_goal:Literal['not_requested','continuity','intentional_contrast','ambiguous','out_of_scope']
    garments:list[Garment]=Field(min_length=1,max_length=24);layers:list[Layer]=Field(max_length=24)
    manual_confirmed:bool;goal_confirmed:bool;real_photo_confirmed:bool;not_previously_exposed:bool=False
    preview_options:PreviewOptions|None=None
    occasion_review:occasion_view.OccasionConfirmation|None=None
    analysis_source:AnalysisSource|None=None
    student1_source:Student1Source|None=None
    review_request_version:Literal['outfit-review-request-1.0.0']|None=None
class DemoEvaluate(Strict):
    scenario_id:Literal['A','B']
class Reviewer(Strict):
    reviewer_id:str=Field(min_length=1,max_length=64);person_ref:str=Field(min_length=1,max_length=64)
    actual_human:bool;consent_to_review:bool;source_reference:str=Field(min_length=1,max_length=500)
class Submission(Strict):
    phase:Literal['A','B'];reviewer_id:str=Field(min_length=1,max_length=64)
    actual_independent_response:bool;seen_system_outputs:bool
    authorship_statement:str=Field(min_length=1,max_length=1000);answers:dict


router=APIRouter(prefix='/outfit-review-pilot',tags=['local-development-pilot'],dependencies=[Depends(local)])
@router.get('/capabilities')
def capabilities(user:str=Depends(owner)):
    return dict(enabled=enabled(),cpu_only=not analysis.available(),feedback_cpu_only=True,experimental=True,human_validation_credit=0,production_activation=False,quick_feedback_version=VERSION,occasion_feedback_version=occasion_view.VERSION,
        analysis_version=analysis.VERSION,analysis_enabled=analysis.available(),gpu_confirmation_required=True,
        student1_extraction_version=student1_analysis.VERSION,student1_extraction_enabled=student1_analysis.available(),student1_device='cpu')

def demo_gate():
    if not enabled():raise HTTPException(503,'Local outfit pilot is disabled')

@router.get('/occasion-demo')
def demo(user:str=Depends(owner),gate=Depends(demo_gate)):
    return invoke(occasion_view.demo_catalog)
@router.get('/occasion-demo/image')
def demo_image(user:str=Depends(owner),gate=Depends(demo_gate)):
    return Response(invoke(occasion_view.demo_image),media_type='image/png',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
@router.post('/occasion-demo/evaluate')
def demo_evaluate(body:DemoEvaluate,user:str=Depends(owner),gate=Depends(demo_gate)):
    return invoke(occasion_view.demo_evaluate,body.scenario_id)
@router.post('/photos',status_code=201)
async def upload(file:UploadFile,permission:bool=Form(),user:str=Depends(owner),app=Depends(service)):
    try:return await run_in_threadpool(invoke,app.upload,user,await file.read(MAX_IMAGE+1),file.content_type,permission)
    finally:await file.close()
@router.get('/photos/{id}')
def photo(id:str,user:str=Depends(owner),app=Depends(service)):
    return Response(invoke(app.photo_bytes,user,id),media_type='image/png',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
@router.post('/photos/{id}/analyze')
async def analyze_photo(id:str,body:AnalyzePhoto,user:str=Depends(owner),app=Depends(service)):
    return await run_in_threadpool(invoke,analysis.analyze,app,user,id,body.model_dump(mode='json'))
@router.get('/photos/{id}/analysis/{request_id}')
def analysis_status(id:str,request_id:str,user:str=Depends(owner),app=Depends(service)):
    return invoke(analysis.status,app,user,id,request_id)
@router.post('/photos/{id}/extract')
async def extract_photo(id:str,body:ExtractPhoto,user:str=Depends(owner),app=Depends(service)):
    return await run_in_threadpool(invoke,student1_analysis.extract,app,user,id,body.model_dump(mode='json'))
@router.get('/photos/{id}/extraction/{request_id}')
def extraction_status(id:str,request_id:str,user:str=Depends(owner),app=Depends(service)):
    return invoke(student1_analysis.status,app,user,id,request_id)
@router.get('/photos/{id}/extraction')
def latest_extraction(id:str,user:str=Depends(owner),app=Depends(service)):
    return invoke(student1_analysis.latest,app,user,id)
@router.get('/photos/{id}/extraction/{request_id}/items/{item}/{kind}')
def extraction_asset(id:str,request_id:str,item:str,kind:str,user:str=Depends(owner),app=Depends(service)):
    return Response(invoke(student1_analysis.asset,app,user,id,request_id,item,kind),media_type='image/png',
        headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
@router.post('/photos/{id}/evaluate')
def evaluate(id:str,body:Evaluate,user:str=Depends(owner),app=Depends(service)):
    if body.review_request_version is not None:raise HTTPException(422,'Structured review requests are available only in the active Outfit Reviewer')
    if body.mode=='formal' and {'occasion_review','analysis_source','student1_source'} & body.model_fields_set:
        raise HTTPException(422,'Occasion/AI annotations are not part of the formal E4 protocol')
    if body.mode=='formal' and any({'sleeve_length','sleeve_state'} & g.model_fields_set for g in body.garments):
        raise HTTPException(422,'Additional attribute annotations are not part of Formal E4')
    return invoke(app.evaluate,user,id,body.model_dump(mode='json'))
@router.get('/formal')
def status(user:str=Depends(owner),app=Depends(service)):return invoke(app.status,user)
@router.post('/formal/reviewers')
def reviewer(body:Reviewer,user:str=Depends(owner),app=Depends(service)):return invoke(app.reviewer,user,body.model_dump())
@router.post('/formal/{case}/submissions')
def submission(case:str,body:Submission,user:str=Depends(owner),app=Depends(service)):
    if not body.actual_independent_response:raise HTTPException(422,'Record only a response actually provided independently by this person')
    if body.seen_system_outputs!=(body.phase=='B'):raise HTTPException(422,'Part A must be blind; Part B follows viewing the released comparison')
    if len(json.dumps(body.answers).encode())>32_000:raise HTTPException(422,'Submission is too large')
    return invoke(app.submit,user,case,body.reviewer_id,body.phase,body.answers,body.authorship_statement,body.seen_system_outputs)
@router.get('/formal/{case}/intake')
def intake(case:str,user:str=Depends(owner),app=Depends(service)):return invoke(app.intake,user,case)
@router.post('/formal/{case}/release')
def release(case:str,user:str=Depends(owner),app=Depends(service)):return invoke(app.release,user,case)
@router.get('/formal/{case}/packets/{reviewer}')
def packet(case:str,reviewer:str,user:str=Depends(owner),app=Depends(service)):return invoke(app.packet,user,case,reviewer)
