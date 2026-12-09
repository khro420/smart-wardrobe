"""Portable public configuration; never copies source-machine credentials."""
from pathlib import Path
import argparse,json,secrets
from configure_portable_development import parse,write,ROOT

def destination(explicit=None):
    old=parse(ROOT/'backend/.env')
    value=explicit or old.get('SMART_WARDROBE_DATA_DIR') or str(ROOT/'storage/finalized-development')
    path=Path(value)
    return (path if path.is_absolute() else ROOT/'backend'/path).resolve()

def configure(storage=None,mode='GPU',port=8000):
    storage=destination(storage);old=parse(ROOT/'backend/.env')
    values=parse(ROOT/'backend/.env.portable')
    # Preserve an explicit stable rollback during subsequent setup runs.
    semantic=old.get('SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE',values.get('SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE','stable_source_v1'))
    if semantic not in ('stable_source_v1','active_minilm_v1','active_minilm_v2','occasion_expansion_v1','shared_occasion_v1','manual_corrections_v1','activity_category_v1','attribute_cleanup_v1','shopping_purpose_v1','consolidated_v1','formal_corrections_v1'):raise ValueError('Unknown Assistant semantic profile')
    values['SMART_WARDROBE_ASSISTANT_SEMANTIC_PROFILE']=semantic
    reviewer=old.get('SMART_WARDROBE_REVIEWER_REQUEST_VERSION',values['SMART_WARDROBE_REVIEWER_REQUEST_VERSION'])
    # Preserve explicit per-feature rollback across subsequent setup runs.
    allowed={f'outfit-review-request-1.2.{i}' for i in range(11)}|{'outfit-review-request-1.0.0','outfit-review-request-1.1.0','outfit-review-request-1.3.0','outfit-review-request-1.3.1','outfit-review-request-1.3.2','outfit-review-request-1.4.0','outfit-review-request-1.5.0'}
    if reviewer not in allowed:raise ValueError('Unknown Reviewer request version')
    values['SMART_WARDROBE_REVIEWER_REQUEST_VERSION']=reviewer
    feedback=old.get('SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK',values.get('SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK','1.7.1'))
    if feedback not in ('1.7.0','1.7.1'):raise ValueError('Unknown consolidated Reviewer feedback version')
    values['SMART_WARDROBE_REVIEWER_CONSOLIDATED_FEEDBACK']=feedback
    retention=old.get('SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION',values['SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION'])
    if retention not in ('disabled','account_completed_100_v1'):raise ValueError('Unknown history retention profile')
    values['SMART_WARDROBE_RECOMMENDATION_HISTORY_RETENTION']=retention
    token=old.get('SMART_WARDROBE_TOKEN_SECRET','')
    if len(token)<32 or token.startswith(('GENERATE','change-','replace-')):token=secrets.token_hex(32)
    database=old.get('SMART_WARDROBE_DATABASE') if storage==destination() else None
    values.update(SMART_WARDROBE_TOKEN_SECRET=token,SMART_WARDROBE_DATA_DIR=str(storage),
      SMART_WARDROBE_DATABASE=database or str(storage/'smart_wardrobe.db'),
      SMART_WARDROBE_MAIN_FIXTURE_CONFIG=str(storage/'phase2nd/runtime.private.json'))
    if mode=='CPU':
        # Deliberate core-only mode; never describe this as full CUDA parity.
        values.update(SMART_WARDROBE_AI_MODE='development',SMART_WARDROBE_VTOFF_ENABLED='false',
          SMART_WARDROBE_VTON_ENABLED='false',SMART_WARDROBE_EMBEDDING_ENABLED='false',
          SMART_WARDROBE_FASHIONPEDIA_ATTRIBUTES_ENABLED='false')
    write(ROOT/'backend/.env',values)
    write(ROOT/'frontend/.env.local',dict(NEXT_PUBLIC_API_URL='/api/v1',
      SMART_WARDROBE_BACKEND_URL='http://127.0.0.1:'+str(port),SMART_WARDROBE_LOCAL_PROXY_PROFILE='verified_mixed_v1'))
    print(json.dumps(dict(storage=str(storage),mode=mode,local_secret='preserved or generated; never printed',
      assistant={'formal_corrections_v1':'registered-wardrobe-quality-1.7.1','consolidated_v1':'registered-wardrobe-quality-1.7.0','shopping_purpose_v1':'registered-wardrobe-quality-1.6.2','attribute_cleanup_v1':'registered-wardrobe-quality-1.6.1','activity_category_v1':'registered-wardrobe-quality-1.6.0','manual_corrections_v1':'registered-wardrobe-quality-1.5.1','shared_occasion_v1':'registered-wardrobe-quality-1.5.0','occasion_expansion_v1':'registered-wardrobe-quality-1.4.0','active_minilm_v2':'registered-wardrobe-quality-1.3.1','active_minilm_v1':'registered-wardrobe-quality-1.3.0','stable_source_v1':'registered-wardrobe-quality-1.2.1'}[semantic],reviewer_request=reviewer)))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--storage');ap.add_argument('--mode',choices=('CPU','GPU'),default='GPU');ap.add_argument('--backend-port',type=int,default=8000);ap.add_argument('--show-storage',action='store_true');a=ap.parse_args()
    if a.show_storage:print(destination(a.storage))
    else:configure(a.storage,a.mode,a.backend_port)
