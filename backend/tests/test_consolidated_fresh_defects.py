"""Synthetic dependency controls reproducing the mechanisms in fresh run v1.

These are software replays, not corrected fresh-model accuracy.
"""
import pytest
from spacy.lang.en import English
from spacy.tokens import Doc
from app.development.mixed_wardrobe import semantic_consolidated_source as source
from app.application.outfit_review import shared_occasion_adapter_consolidated as adapter


def parser_doc(kind,subject='i',modal='must'):
    if kind=='style':
        return Doc(English().vocab,words=['i','want','to','look','smart','casual','.'],spaces=[True]*5+[False,False],
            heads=[1,1,3,1,5,3,1],deps=['nsubj','ROOT','aux','xcomp','amod','acomp','punct'],
            pos=['PRON','VERB','PART','VERB','ADJ','ADJ','PUNCT'],lemmas=['i','want','to','look','smart','casual','.'])
    return Doc(English().vocab,words=[subject,modal,'not','wear','shorts','.'],spaces=[True]*4+[False,False],
        heads=[3,3,3,3,3,3],deps=['nsubj','aux','neg','ROOT','dobj','punct'],
        pos=['PRON','AUX','PART','VERB','NOUN','PUNCT'],lemmas=[subject,modal,'not','wear','shorts','.'])


@pytest.mark.parametrize('kind',['style','negative'])
def test_complete_attribute_spans_and_mandatory_negation_are_source_bound(monkeypatch,kind):
    doc=parser_doc(kind)
    monkeypatch.setattr(source.semantic_model,'ready',lambda:None)
    monkeypatch.setattr(source.semantic_model,'load',lambda:(lambda text:doc,None,None))
    def resolved(raw,doc,mapping,context,anchors,*args):
        return dict(context=context,event_token_indices=[],covered_token_indices=[],provenance='none',fallback_invoked=False,reason='synthetic_control')
    value=source.analyze(doc.text,resolver=resolved,parsed_doc=doc)
    groups=value['hard']['groups']
    assert len(groups)==1
    assert groups[0]['quantifier']==('none' if kind=='negative' else 'all_present')
    assert groups[0]['conditions'][0]['values']==(['shorts'] if kind=='negative' else ['smart casual'])
    assert all(doc.text[s['start']:s['end']]==s['text'] for s in value['hard_spans'])
    if kind=='negative':
        assert any(u['kind']=='mandatory_prohibition_frame' for u in value['units'])
        assert value['normalization']['original_text']==doc.text


@pytest.mark.parametrize('subject,modal',[('she','must'),('i','should'),('i','could'),('they','must')])
def test_nonowned_or_nonmandatory_frames_are_not_licensed(subject,modal):
    doc=parser_doc('negative',subject,modal)
    text,coverage,units=source.mandatory_negation_projection(doc.text,doc)
    assert text==doc.text and coverage==[] and units==[]


@pytest.mark.parametrize('specialist',sorted(source.INTERVIEW_SPECIALISTS))
def test_specialist_interview_cannot_take_generic_interview_fallback(monkeypatch,specialist):
    doc=Doc(English().vocab,words=['a',specialist,'interview'],spaces=[True,True,False],
        heads=[2,2,2],deps=['det','compound','ROOT'],pos=['DET','NOUN','NOUN'],lemmas=['a',specialist,'interview'])
    monkeypatch.setattr(adapter,'activity_source',lambda raw,tokens:(raw,0,len(raw)))
    monkeypatch.setattr(adapter.shared,'propose',lambda *a,**k:(_ for _ in ()).throw(AssertionError('No model execution')))
    with pytest.raises(ValueError,match='specialist interview'):
        adapter.events(doc.text,list(doc))
