"""Default-off, owner-authenticated loopback research control, never normal extraction."""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, Form
from pydantic import BaseModel, ConfigDict, StrictBool, Field
from app.api.outfit_review_routes import owner
from app.api.outfit_review_pilot_routes import local_transport
from app.development.student1_desktop_experiment import Store, require_enabled, digest, STORE_DIRECTORY


def gate():
    try:require_enabled()
    except PermissionError:raise HTTPException(404,'Private research control is disabled') from None


router=APIRouter(prefix='/development/student1-desktop',tags=['private-development'],
    dependencies=[Depends(local_transport),Depends(gate)],include_in_schema=False)


@lru_cache(maxsize=1)
def instance():
    return Store(Path(os.getenv('LOCALAPPDATA',Path.home()/'.cache'))/'SmartWardrobe'/STORE_DIRECTORY)


def call(fn,*args):
    try:return fn(*args)
    except PermissionError:raise HTTPException(403,'Private research authorization or coordination refused') from None
    except (ValueError,FileNotFoundError,FileExistsError):raise HTTPException(409,'Research input, identity, authorization or one-use state is unavailable; inspect private evidence') from None
    except Exception:raise HTTPException(503,'Private research preparation or monitoring failed; no automatic retry') from None


class Strict(BaseModel):model_config=ConfigDict(extra='forbid')
class Consent(Strict):
    plan_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    snapshot_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    execution_permitted:StrictBool;games_closed:StrictBool;jobs_idle:StrictBool;accept_desktop_risk:StrictBool
class Invocation(Strict):
    experiment_id:str=Field(pattern='^[A-Za-z0-9]{1,64}$')
    token:str=Field(pattern='^[0-9a-f]{64}$')


@router.get('/plan')
def plan(user:str=Depends(owner)):
    value=call(instance().plan,user)
    path=instance().root/'source.png'
    source_ready=path.is_file() and sha256(path.read_bytes()).hexdigest()==value['source']['stored_png_sha256']
    return dict(plan=value,plan_sha256=digest(value),source_ready=source_ready,authorized=False)


@router.post('/source')
async def source(file:UploadFile,permission:bool=Form(),user:str=Depends(owner)):
    try:return call(instance().restore_source,user,await file.read(20*1024**2+1),permission)
    finally:await file.close()


@router.post('/prepare')
def prepare(user:str=Depends(owner)):return call(instance().prepare,user)


@router.post('/authorize')
def authorize(body:Consent,user:str=Depends(owner)):
    data=body.model_dump();return call(instance().authorize,user,data.pop('plan_sha256'),data.pop('snapshot_sha256'),data)


@router.post('/start',status_code=202)
def start(body:Invocation,user:str=Depends(owner)):return call(instance().start,user,body.experiment_id,body.token)


@router.get('/status/{experiment}')
def status(experiment:str,user:str=Depends(owner)):return call(instance().status,user,experiment)


@router.post('/cancel')
def cancel(body:Invocation,user:str=Depends(owner)):return call(instance().cancel,user,body.experiment_id,body.token)
