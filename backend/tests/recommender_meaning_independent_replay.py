"""Exposed recorded syntax/NLI replay; no pretrained execution."""
import json
from pathlib import Path
from functools import lru_cache
from spacy.lang.en import English
from spacy.tokens import Doc
from app.development.recommender_language import meaning_dialogue,evaluation

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_meaning_independent_retained.json').read_text(encoding='utf-8'))
CASES=BANK['cases'];BY_ID={r['id']:r for r in CASES}

@lru_cache(None)
def documents():
    vocab=English().vocab;out={}
    for row in CASES:
        ts=row['tokens'];out[row['id']]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
    return out


def run(catalog,owner='owner',wearer='wearer'):
    def start(row):
        session=meaning_dialogue.Conversation()
        view=session.open(row['raw'],documents()[row['id']],evidence=row['evidence'],owner=owner,wearer=wearer,catalog=catalog)
        return dict(session=session,view=view,value=view['understanding'],functional=dict(result=view['result'],kind='synthetic_cpu_wardrobe'))
    def follow(parent,row):
        s=parent['session'];p=parent['view'];before=s.view(p['id'])
        v=s.submit(p['id'],row['raw'],documents()[row['id']],evidence=row['evidence'],owner=owner,wearer=wearer,revision=p['revision'],catalog=catalog)
        assert s.view(p['id'])==before
        return dict(session=s,view=v,value=v['understanding'],functional=dict(result=v['result'],operation=v['operation'],alternative_requested=v['alternative_requested'],parent_preserved=True,kind='synthetic_cpu_wardrobe'))
    result=evaluation.replay(CASES,start=start,follow=follow,available=lambda n:n['view']['id'] in n['session'].states)
    prior={}
    for row in result['rows']:
        expected=BY_ID[row['id']]['expected'];functional=row['functional'] or {};grade=row['evaluation']
        if expected.get('operation') and functional.get('operation')!=expected['operation']:grade['errors'].append('refinement_operation')
        if expected.get('alternative') and not functional.get('alternative_requested'):grade['errors'].append('alternative_intent')
        grade['exact']=not grade['errors'];grade['end_to_end']=grade['exact'] and (not row['parent'] or prior[row['parent']]['end_to_end']);prior[row['id']]=grade
    result['counts'].update(exact_turns=sum(r['evaluation']['exact'] for r in result['rows']),end_to_end=sum(r['evaluation']['end_to_end'] for r in result['rows']))
    return result
