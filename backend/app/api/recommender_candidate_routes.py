"""Local opt-in candidate testing; same bearer authentication and wearer owner."""
from typing import Literal
import logging
from fastapi import APIRouter,Depends,Request,HTTPException
from pydantic import BaseModel,ConfigDict,Field,model_validator
from app.infrastructure.security import current_user_id
from app.application.wardrobe.profile_service import active_profile_id
from app.application.recommendation import candidate_pilot as pilot

router=APIRouter(prefix='/candidate',tags=['local recommender candidate'])

class CandidateRequest(BaseModel):
 model_config=ConfigDict(extra='forbid',strict=True)
 action:Literal['start','message','confirm_context']='start'
 request_text:str|None=Field(default=None,min_length=1,max_length=500)
 session_id:str|None=Field(default=None,min_length=36,max_length=36)
 revision:str|None=Field(default=None,pattern='^[0-9a-f]{64}$')
 context:str|None=Field(default=None,max_length=80)
 submission_key:str=Field(min_length=1,max_length=100,pattern='^[A-Za-z0-9][A-Za-z0-9._:-]*$')
 @model_validator(mode='after')
 def valid_action(self):
  if self.action=='start' and (self.session_id is not None or self.revision is not None or self.context is not None):raise ValueError('Start a new candidate session without prior bindings.')
  if self.action!='start' and (self.session_id is None or self.revision is None):raise ValueError('The exact candidate session and revision are required.')
  if self.action=='confirm_context':
   if not self.context or self.request_text is not None:raise ValueError('Supply only an offered context choice.')
  elif not self.request_text or not self.request_text.strip() or self.context is not None:raise ValueError('Supply a nonblank recommendation request.')
  return self

def local(request):
 if request.client is None or request.client.host not in ('127.0.0.1','::1'):raise HTTPException(404,'Not found')

@router.get('/capabilities')
def capabilities(request:Request,owner:str=Depends(current_user_id)):
 local(request)
 return pilot.capabilities()

@router.post('')
def submit(body:CandidateRequest,request:Request,owner:str=Depends(current_user_id),wearer:str=Depends(active_profile_id)):
 local(request)
 try:return pilot.submit(owner,wearer,body.model_dump())
 except HTTPException:raise
 except pilot.stable.FixtureError as error:
  status=503 if error.code=='SemanticResourceUnavailable' else error.status
  raise HTTPException(status,'Not enough available RAM for CPU language processing. Free optional memory and retry manually.' if error.code=='SemanticResourceUnavailable' else error.code) from error
 except (LookupError,ValueError) as error:
  raise HTTPException(409,'Candidate processing could not verify this request or conversation. No recommendation was accepted. Start a new candidate conversation or use the stable recommender.') from error
 except Exception:
  logging.getLogger(__name__).exception('Candidate preview failed; no result accepted')
  raise HTTPException(503,'The candidate request could not finish. Your stable recommender is unchanged. No automatic retry will run.') from None

@router.delete('/{session_id}',status_code=204)
def discard(session_id:str,request:Request,owner:str=Depends(current_user_id),wearer:str=Depends(active_profile_id)):
 """Explicitly close only this wearer's temporary testing conversation."""
 local(request)
 if not pilot.enabled():raise HTTPException(404,'Candidate testing is disabled.')
 if not pilot.LOCK.acquire(blocking=False):raise HTTPException(409,'A candidate request is still running. Wait for it to finish.')
 try:
  store=pilot.stable.RegisteredStore()
  with store.connection() as c:store.require_owner(c,owner,wearer)
  state=pilot.SESSIONS.get(session_id)
  if state and (state['owner']!=owner or state['wearer']!=wearer):raise HTTPException(404,'Candidate conversation unavailable.')
  pilot.SESSIONS.pop(session_id,None)
 finally:pilot.LOCK.release()
