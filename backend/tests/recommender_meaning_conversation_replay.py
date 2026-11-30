"""Exposed native-dialogue replay, never pretrained execution or gold parents."""
from pathlib import Path
from functools import lru_cache
import json
from spacy.lang.en import English
from spacy.tokens import Doc
from app.development.recommender_language import meaning_dialogue,evaluation

BANK=json.loads((Path(__file__).parent/'fixtures/recommender_meaning_conversation_retained.json').read_text())
CASES=BANK['cases'];BY_ID={r['id']:r for r in CASES}

@lru_cache(None)
def documents():
    vocab=English().vocab
    return {r['id']:Doc(vocab,words=[t['text'] for t in r['tokens']],spaces=[t['space'] for t in r['tokens']],heads=[t['head'] for t in r['tokens']],deps=[t['dep'] for t in r['tokens']],pos=[t['pos'] for t in r['tokens']],tags=[t['tag'] for t in r['tokens']],lemmas=[t['lemma'] for t in r['tokens']],sent_starts=[t['sent_start'] for t in r['tokens']]) for r in CASES}

def run(catalog):
    def start(r):
        s=meaning_dialogue.Conversation();v=s.open(r['raw'],documents()[r['id']],evidence=r['evidence'],owner='owner',wearer='wearer',catalog=catalog)
        return dict(session=s,view=v,value=v['understanding'],functional=dict(result=v['result']))
    def follow(parent,r):
        s=parent['session'];p=parent['view'];before=s.view(p['id'])
        v=s.submit(p['id'],r['raw'],documents()[r['id']],evidence=r['evidence'],owner='owner',wearer='wearer',revision=p['revision'],catalog=catalog)
        assert s.view(p['id'])==before
        return dict(session=s,view=v,value=v['understanding'],functional=dict(result=v['result'],operation=v['operation'],alternative_requested=v['alternative_requested'],parent_preserved=True))
    result=evaluation.replay(CASES,start=start,follow=follow,available=lambda n:n['view']['id'] in n['session'].states)
    prior={}
    for r in result['rows']:
        e=BY_ID[r['id']]['expected'];f=r['functional'] or {};g=r['evaluation']
        if e.get('alternative') and not f.get('alternative_requested'):g['errors'].append('alternative_intent')
        g['exact']=not g['errors'];g['end_to_end']=g['exact'] and (not r['parent'] or prior[r['parent']]['end_to_end']);prior[r['id']]=g
    result['counts'].update(exact_turns=sum(r['evaluation']['exact'] for r in result['rows']),end_to_end=sum(r['evaluation']['end_to_end'] for r in result['rows']))
    evaluation.annotate_dependencies(result['rows'],CASES)
    return result
