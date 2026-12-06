"""Synthetic, model-free controls; not fresh language-model validation."""
from copy import deepcopy
import pytest
from spacy.lang.en import English
from spacy.tokens import Doc
from app.development.mixed_wardrobe import semantic_consolidated_source as source
from app.application.outfit_review import review_feedback_v152 as feedback
from app.application.recommendation.shared_occasion_policy import appearance
from tests.test_reviewer_comprehensive_feedback import fixture, setup


def interview_doc(specialist=False):
    words=['i','need','an']+(['visa'] if specialist else [])+['interview','outfit','.']
    root=1; outfit=len(words)-2; interview=outfit-1
    return Doc(English().vocab,words=words,spaces=[True]*(len(words)-2)+[False,False],
        heads=[root,root,interview]+([interview] if specialist else [])+[outfit,root,root],
        deps=['nsubj','ROOT','det']+(['compound'] if specialist else [])+['compound','dobj','punct'],
        pos=['PRON','VERB','DET']+(['NOUN'] if specialist else [])+['NOUN','NOUN','PUNCT'],
        lemmas=['i','need','an']+(['visa'] if specialist else [])+['interview','outfit','.'])


def test_general_interview_no_longer_requires_job_or_role(monkeypatch):
    doc=interview_doc();monkeypatch.setattr(source.semantic_model,'ready',lambda:None)
    monkeypatch.setattr(source.semantic_model,'load',lambda:(lambda text:doc,None,None))
    def resolved(raw,doc,mapping,context,anchors,*args):
        return dict(context=context,event_token_indices=[t.i for t in anchors],covered_token_indices=[],
                    provenance='deterministic',fallback_invoked=False,reason='synthetic_control')
    result=source.analyze(doc.text,resolver=resolved,parsed_doc=doc)
    assert result['context']=='professional.job_interview' and result['role']=='unspecified'
    assert result['context_details']==[dict(kind='provisional_interview_convention',
        value='ordinary_interview_type_unspecified',used_for_ranking=True)]


@pytest.mark.parametrize('styles,expected',[
    (['smart_casual','smart_casual'],'positive'),(['casual','casual'],'tension'),
    (['formal','formal'],'tension'),(['sporty','sporty'],'tension'),
    (['smart_casual','sporty'],'tension'),(['smart_casual',None],'context_dependent')])
def test_ordinary_interview_confirmed_style_matrix(styles,expected):
    case=deepcopy(fixture('smart_casual'))
    for g,s in zip(case['garments'],styles):
        g['style']=dict(state='observed' if s else 'unknown',values=[s] if s else [])
    event=dict(context='professional.job_interview',role='unspecified',
        original_text='an interview',appearance_policy=appearance('professional.job_interview'),
        inferred_dress_code=False,interview_type='unspecified')
    value=feedback.evaluate(*setup(case,'occasion_appearance',event))
    row=next(r for r in value['dimensions'] if r['dimension']=='occasion')
    assert row['state']==expected
    assert 'No organiser dress code or event compliance has been verified.' in row['text']
    assert value['scores'] is None
