"""Three preserved interpreters, identical authored registered garments.

Real retained language evidence + authenticated disposable SQL/API. No new
model execution, private wardrobe, fashion validation or production bypass.
"""
from pathlib import Path
import json,os
import pytest
from spacy.tokens import Doc
from spacy.lang.en import English
from app.application.recommendation import registered_recommendations as dispatch
from app.development.mixed_wardrobe import semantic_model as models,semantic_structured as typed
from tests.test_active_minilm_registered import (mixed,bank,composition_boundary,category_api,language_api,palette_api,p2_api,attribute_api,refinement_api,expanded_api,relative_api,automatic_api,everyday_api,release,lifecycle,post)
from tests.test_attribute_persistence import qualify

BANK=json.loads((Path(__file__).with_name('fixtures')/'recommender_correction_replay.json').read_text())


def install(monkeypatch,profile):
    vocab=English().vocab;docs={}
    for text,ts in BANK['syntax'].items():
        docs[text]=Doc(vocab,words=[t['text'] for t in ts],spaces=[t['space'] for t in ts],heads=[t['head'] for t in ts],
            deps=[t['dep'] for t in ts],pos=[t['pos'] for t in ts],tags=[t['tag'] for t in ts],lemmas=[t['lemma'] for t in ts],sent_starts=[t['sent_start'] for t in ts])
        assert docs[text].text==text
    def parsed(text):
        assert text in docs,'Missing retained syntax; model execution forbidden: '+text
        return docs[text]
    monkeypatch.setattr(models,'ready',lambda:True)
    monkeypatch.setattr(models,'load',lambda:(parsed,None,None))
    monkeypatch.setattr(typed,'select',lambda a:BANK['stable_selections'][a['normalization']['normalized_text']])
    module=dispatch.active()
    if profile!='stable_source_v1':
        def score(text):
            assert text in BANK['scores'][profile],'Missing retained NLI; new model execution forbidden'
            return BANK['scores'][profile][text]
        monkeypatch.setattr(module.language,'score',score)
    # This software replay mocks only CPU model admission; source/HMAC/typed
    # validation and the complete registered SQL/filtering path stay real.
    monkeypatch.setattr(module,'_guarded_cpu',lambda f,*args:f(*args))


def confirmed_control(client,ids):
    from tests.test_automatic_admission_integration import legacy
    # Three explicitly authored controls supply distinct contextual/style
    # choices. These are disposable registered test rows, not real inventory.
    for name,category,style in [('Control casual trousers','trousers','casual'),('Control formal trousers','trousers','formal'),('Control formal shirt','long_sleeve_top','formal')]:
        gid=legacy(client,style,category);ids[name]=gid
        qualify(client,gid,primary_colour='blue' if name=='Control formal trousers' else 'black',material=['cotton'],style=[style])
    qualify(client,ids['Blue T-shirt'],primary_colour='black',material=['cotton'],sleeve_length='short',style=['casual'])
    qualify(client,ids['White Shirt'],primary_colour='black',material=['cotton'],sleeve_length='wrist-length',style=['smart casual'])
    qualify(client,ids['Blue Jeans'],primary_colour='blue',material=['denim'],style=['casual'])
    qualify(client,ids['Black Trousers'],material=['cotton'],style=['smart casual'])
    qualify(client,ids['Navy Dress'],style=['formal'])
    from tests.test_owner_style_confirmation import edit
    styles={'Blue T-shirt':'casual','White Shirt':'smart casual','Blue Jeans':'casual','Black Trousers':'smart casual',
        'Navy Dress':'formal','Control casual trousers':'casual','Control formal trousers':'formal','Control formal shirt':'formal',
        'Beige Shorts':'casual','Grey Jacket':'smart casual','Green Sweatshirt':'casual'}
    # B0 field qualification is not the independent contextual-style review.
    # Supply both explicitly in this authored sufficient-evidence control.
    for name,gid in ids.items():
        response=edit(client,gid,styles[name]);assert response.status_code==200,response.text


@pytest.mark.parametrize('profile',['stable_source_v1','active_minilm_v1','active_minilm_v2'])
def test_all_manual_requests_through_registered_api_with_qualified_controls(mixed,monkeypatch,profile):
    client,old,wearer,ids,_,_=mixed
    monkeypatch.setenv(dispatch.ENV,dispatch.PROFILE);monkeypatch.setenv(dispatch.PRACTICAL_ENV,'true');monkeypatch.setenv(dispatch.SEMANTIC_ENV,profile)
    install(monkeypatch,profile);confirmed_control(client,ids)
    results=[]
    for case in BANK['cases']:
        observed=case['observed'][profile];response=post(client,wearer,case['raw']);body=response.json()
        results.append({'id':case['id'],'raw':case['raw'],'http':response.status_code,'body':body})
        if observed['status']=='refused':
            assert response.status_code==422,(case['id'],response.text)
            assert body['context_reason']==observed['reason']
        else:
            assert response.status_code==201,(case['id'],response.text)
            proof=body['provenance']['registered_wardrobe_selection']
            assert proof['semantic_proposal']['slots']['context']==observed['context']
            assert body['registered_wardrobe_display']['scope']=='owned_confirmed_registered_only'
            assert {i['garment_id'] for i in body['items']}<=set(ids.values())
            assert body['score_metadata']['weights']==[{'numerator':3,'denominator':5},{'numerator':1,'denominator':5},{'numerator':1,'denominator':5}]
    destination=os.getenv('SMART_WARDROBE_CORRECTION_API_EVIDENCE')
    if destination:
        path=Path(destination);path.mkdir(parents=True,exist_ok=True)
        (path/(profile+'.json')).write_text(json.dumps(results,indent=2))
