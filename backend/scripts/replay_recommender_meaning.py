"""CPU-only retained evidence replay. Never loads pretrained models.

Writes technical evidence to an explicitly chosen private output directory;
does not overwrite the original batch or grant activation/inference approval.
"""
from copy import deepcopy
from pathlib import Path
import argparse,hashlib,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.development.mixed_wardrobe import semantic_model,core


def forbidden(*a,**k):raise AssertionError('New model execution is not authorized')
semantic_model.load=semantic_model.ready=forbidden
from app.development.recommender_language import meaning,meaning_dialogue,evaluation,partial,turn_execution
from tests.recommender_meaning_replay import CASES,LEDGER,BANK,documents
from tests.test_fashion_compatibility_v2 import scope,frozen


def replay_new():
    def start(case):
        session=meaning_dialogue.Conversation()
        v=session.open(case['raw'],documents()[case['id']],evidence=case['evidence'],owner='owner',wearer='wearer',catalog=scope())
        return dict(session=session,view=v,value=v['understanding'],functional=dict(result=v['result'],source_kind='synthetic_cpu_wardrobe',native_session=True))
    def follow(parent,case):
        p=parent['view'];s=parent['session']
        v=s.submit(p['id'],case['raw'],documents()[case['id']],evidence=case['evidence'],owner='owner',wearer='wearer',revision=p['revision'],catalog=scope())
        return dict(session=s,view=v,value=v['understanding'],functional=dict(result=v['result'],operation=v['operation'],parent_preserved=v['parent_preserved'],source_kind='synthetic_cpu_wardrobe',native_session=True))
    return evaluation.replay(CASES,start=start,follow=follow,available=lambda n:n['view']['id'] in n['session'].states)


def replay_historical(original):
    saved={r['id']:r for r in original['results']}
    def start(case):
        value=deepcopy(saved[case['id']]['candidate']['value'])
        if value is None:raise ValueError('No retained native interpretation')
        entry=dict(value=value)
        if value['status']=='ready':
            started=turn_execution.start(scope(),value['document'],'wearer');entry['state']=started['state'];entry['functional']=dict(result=started['result'],source_kind='synthetic_cpu_wardrobe')
        elif any(q.get('field')=='role' for q in value['issues']):
            session=partial.Conversation()
            entry['view']=session.open(case['raw'],documents()[case['id']],evidence=case['legacy_evidence'],owner='owner',wearer='wearer',catalog=scope())
            entry['session']=session
        return entry
    def follow(parent,case):
        if 'session' in parent:
            p=parent['view'];s=parent['session']
            v=s.answer(p['id'],case['raw'],documents()[case['id']],evidence=case['legacy_evidence'],owner='owner',wearer='wearer',revision=p['revision'],catalog=scope())
            value=v['understanding']
            return dict(value=value,state=turn_execution.start(scope(),value['document'],'wearer')['state'])
        state=parent['state']
        out=partial.refine(scope(),state,case['raw'],documents()[case['id']],owner='owner',wearer='wearer',parent_id=state['parent_id'],evidence=case['legacy_evidence'])
        return dict(state=out['state'],value=dict(status='ready',selection_permitted=True,document=out['state']['document'],issues=[]),functional=dict(result=out['result'],operation=out['operation'],source_kind='synthetic_cpu_wardrobe'))
    return evaluation.replay(CASES,start=start,follow=follow,available=lambda n:'state' in n or 'session' in n)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--original',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();source=args.original.read_bytes()
    if hashlib.sha256(source).hexdigest()!=BANK['original_results_sha256']:raise ValueError('Changed original batch')
    target=args.output.resolve();repo=Path(__file__).resolve().parents[2]
    if target.is_relative_to(repo):raise ValueError('Private replay evidence must remain outside Git')
    if target.exists():raise FileExistsError('Preserve earlier replay output; select a new directory')
    target.mkdir(parents=True)
    inputs=[*Path(meaning.__file__).parent.glob('*.py'),Path(__file__),Path(__file__).parents[1]/'tests/fixtures/recommender_meaning_retained.json',Path(__file__).parents[1]/'tests/fixtures/recommender_measurement_repairs.json']
    hashes=lambda:{str(p.relative_to(repo)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    source_fingerprint=hashes();candidate_identity=meaning.identity()
    original=json.loads(source);old=core.rows_from_catalog
    try:
        # Explicitly synthetic CPU wardrobe, never registered/live wardrobe data.
        core.rows_from_catalog=lambda *_:frozen()
        new=replay_new();historical=replay_historical(original)
    finally:core.rows_from_catalog=old
    if hashes()!=source_fingerprint:raise RuntimeError('Replay source changed during execution; preserve the directory and rerun only after reviewing the source change')
    for name,value in [('CANDIDATE',new),('HISTORICAL_REMEASURED',historical)]:
        (target/f'{name}.json').write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding='utf-8')
    manifest=dict(candidate_version=meaning.VERSION,candidate_identity=candidate_identity,measurement_version=evaluation.VERSION,source_at_start=source_fingerprint,source_unchanged_during_replay=True,
                  original_sha256=hashlib.sha256(source).hexdigest(),original_unchanged=source==args.original.read_bytes(),annotation_repairs=LEDGER,
                  frozen_historical_reader_identity='8b2c7a1569fa403f2b547adcbb054b6b13f2e2984d875c38bfb55b7cf95b2c7e',
                  replay_historical_composite_identity=partial.identity(),
                  source_only_historical_interpreter_unchanged=True,additive_wish_group_negation_changes_composite_identity=True,
                  model_execution=False,fixture_kind='synthetic_cpu_wardrobe_retained_real_language_evidence',candidate=new['counts'],historical=historical['counts'])
    (target/'IDENTITIES.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps(manifest,indent=2))


if __name__=='__main__':main()
