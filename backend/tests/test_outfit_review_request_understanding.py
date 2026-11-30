"""Independent dependency/typed-document controls, not real model accuracy."""
from copy import deepcopy
from types import SimpleNamespace
import re
import pytest
from app.application.outfit_review import review_request as request


class Token:
    def __init__(self,text,index,offset,pos,lemma,dep):
        self.text=text;self.i=index;self.idx=offset;self.pos_=pos;self.lemma_=lemma;self.dep_=dep
        self.lower_=text.lower();self.tag_='';self.is_space=False;self.is_punct=pos=='PUNCT';self.head=self;self.nodes=[]
    def __len__(self):return len(self.text)
    @property
    def children(self):return [t for t in self.nodes if t.head is self and t is not self]
    @property
    def subtree(self):
        result=[self]
        for t in self.children:result.extend(t.subtree)
        return sorted(result,key=lambda t:t.i)


def parsed(text,annotations,root):
    # Explicit independently supplied grammatical annotations; no production
    # parser, tokenizer, model execution or lexical heuristic is being tested.
    words=list(re.finditer(r"\w+(?:'\w+)?|[^\w\s]",text))
    assert len(words)==len(annotations)
    tokens=[Token(m.group(),i,m.start(),*annotations[i][:3]) for i,m in enumerate(words)]
    for i,t in enumerate(tokens):t.nodes=tokens;t.head=tokens[annotations[i][3]]
    class Sentence(list):pass
    class Doc(list):pass
    sentence=Sentence(tokens);sentence.root=tokens[root]
    doc=Doc(tokens);doc.sents=[sentence]
    return doc


QUESTION="Does this outfit look appropriate for playing volleyball?"
ANNOTATIONS=[('AUX','do','aux',3),('DET','this','det',2),('NOUN','outfit','nsubj',3),
 ('VERB','look','ROOT',3),('ADJ','appropriate','acomp',3),('ADP','for','prep',4),
 ('VERB','play','pcomp',5),('NOUN','volleyball','dobj',6),('PUNCT','?','punct',3)]


def event(text):
    return dict(version='outfit-review-occasion-1.0.0',original_text=text,context='review.athletic_activity',role='participant',dress_code=None,formality=None,grammar='CPU_DEPENDENCY_CONTROL',interpretation_sha256='a'*64,requirements=[])


def forbidden(*args):raise AssertionError('No model execution or unexpected compilation')


def test_actual_review_question_has_exact_source_coverage_without_legacy_generation_reparse():
    calls=[]
    def read(raw):calls.append(raw);return event(raw)
    value=request.interpret(QUESTION,'','',parser=lambda text:parsed(text,ANNOTATIONS,3),compiler=forbidden,occasion_reader=read)
    assert value['fully_interpreted'] and value['clauses']==[] and value['unresolved']==[]
    assert value['intents'][0]['kind']=='occasion_appearance'
    span=value['occasions'][0]['source'];assert span==dict(field='goal',start=38,end=56,text='playing volleyball')
    assert QUESTION[span['start']:span['end']]==span['text'] and calls==['playing volleyball']
    assert value['sources']['goal']==QUESTION
    assert request.validate(value,value['sources'])==value
    replaced=deepcopy(value);replaced['occasions'][0]['source']['text']='playing badminton'
    replaced['identity_sha256']=request.digest({k:v for k,v in replaced.items() if k!='identity_sha256'})
    with pytest.raises(ValueError,match='source span'):request.validate(replaced,value['sources'])
    with pytest.raises(ValueError,match='another request'):request.validate(value,{**value['sources'],'goal':'Different request'})


def test_meaningful_unrepresentable_modifier_is_retained_not_silently_dropped():
    text='Does this waterproof outfit look appropriate?'
    rows=[('AUX','do','aux',4),('DET','this','det',3),('ADJ','waterproof','amod',3),('NOUN','outfit','nsubj',4),('VERB','look','ROOT',4),('ADJ','appropriate','acomp',4),('PUNCT','?','punct',4)]
    value=request.interpret(text,'','',parser=lambda text:parsed(text,rows,4),compiler=forbidden,occasion_reader=forbidden)
    assert not value['fully_interpreted']
    assert value['unresolved'][0]['source']['text']=='waterproof'
    assert value['intents'][0]['covered'] is False


def test_comparison_without_a_reference_is_not_relabelled_as_ordinary_review():
    text='Does this outfit look better?'
    rows=[('AUX','do','aux',3),('DET','this','det',2),('NOUN','outfit','nsubj',3),('VERB','look','ROOT',3),('ADJ','good','acomp',3),('PUNCT','?','punct',3)]
    doc=parsed(text,rows,3);doc[4].tag_='JJR'
    value=request.interpret(text,'','',parser=lambda raw:doc,compiler=forbidden)
    assert not value['fully_interpreted'] and 'comparative' in value['unresolved'][0]['reason']


def test_assistant_directed_purchase_cannot_become_an_occasion():
    text='Buy this outfit.'
    rows=[('VERB','buy','ROOT',0),('DET','this','det',2),('NOUN','outfit','dobj',0),('PUNCT','.','punct',0)]
    def rejected(raw):raise ValueError('Unsupported assistant action')
    value=request.interpret(text,'','',parser=lambda raw:parsed(raw,rows,0),compiler=rejected,occasion_reader=forbidden)
    assert not value['fully_interpreted'] and value['occasions']==[]


@pytest.mark.parametrize('noun,kind',[('colours','colour_coordination'),('styles','style_relationship')])
def test_review_relationship_questions_are_distinct_from_clothing_requirements(noun,kind):
    text=f'Do these {noun} work together?'
    rows=[('AUX','do','aux',3),('DET','these','det',2),('NOUN',noun[:-1],'nsubj',3),('VERB','work','ROOT',3),('ADV','together','advmod',3),('PUNCT','?','punct',3)]
    value=request.interpret(text,'','',parser=lambda text:parsed(text,rows,3),compiler=forbidden)
    assert value['fully_interpreted'] and kind in [i['kind'] for i in value['intents']]
    assert value['clauses']==[]


def test_improvement_question_does_not_fabricate_a_weakness():
    text='How can I improve this outfit?'
    rows=[('ADV','how','advmod',3),('AUX','can','aux',3),('PRON','I','nsubj',3),('VERB','improve','ROOT',3),('DET','this','det',5),('NOUN','outfit','dobj',3),('PUNCT','?','punct',3)]
    value=request.interpret(text,'','',parser=lambda text:parsed(text,rows,3),compiler=forbidden)
    assert value['fully_interpreted'] and value['intents'][0]['kind']=='improvement'
    assert value['clauses']==[]


@pytest.mark.parametrize('raw', ['I need a formal outfit.','I need a black shirt or a striped shirt.','Do not include shorts.','I would prefer a black top.'])
def test_clothing_clauses_delegate_exact_text_and_preserve_typed_output(raw):
    # Fixed compiled-document sentinel proves no flattening/rewrite of OR,
    # negation or optional conditions by the review-intent acquisition layer.
    document=dict(request={},hard_intent={'conditions':{'groups':[{'sentinel':raw}]}},optional={'source':raw} if 'prefer' in raw else None)
    doc=SimpleNamespace(sents=[SimpleNamespace(root=SimpleNamespace(lemma_='need'))])
    # Use complete fake tokens, then force non-review root; exact source is used.
    tokens=[Token(raw,0,0,'VERB','need','ROOT')]
    class Sentence(list):pass
    sentence=Sentence(tokens);sentence.root=tokens[0]
    class Doc(list):pass
    doc=Doc(tokens);doc.sents=[sentence]
    calls=[]
    def compile(text):calls.append(text);return deepcopy(document)
    result=request.interpret(raw,'','',parser=lambda text:doc,compiler=compile)
    assert calls==[raw] and result['clauses'][0]['document']==document
    assert result['clauses'][0]['source']['text']==raw


def test_unavailable_models_and_unsupported_conditions_remain_explicit():
    def unavailable(text):raise ValueError('Unavailable')
    value=request.interpret('Review my outfit.','An ambiguous event','I need protection',parser=unavailable,compiler=forbidden,occasion_reader=unavailable)
    assert not value['fully_interpreted'] and len(value['unresolved'])==3
    assert value['sources']['requirements']=='I need protection'


def test_missing_model_manifest_refuses_before_model_loading(monkeypatch):
    from app.development.mixed_wardrobe import semantic_model
    def missing():raise FileNotFoundError('Private asset path')
    monkeypatch.setattr(semantic_model,'identity',missing)
    monkeypatch.setattr(request,'parse',forbidden)
    result=request.interpret('Review this outfit.','','')
    assert not result['fully_interpreted'] and result['syntax_identity']['unavailable']
    assert 'Private asset path' not in str(result)


@pytest.mark.parametrize('verb,optional',[('prefer',True),('need',False)])
def test_whole_outfit_style_slot_retains_preference_strength_without_assigning_facts(monkeypatch,verb,optional):
    text=f'I {verb} sporty styling.'
    rows=[('PRON','I','nsubj',1),('VERB',verb,'ROOT',1),('ADJ','sporty','amod',3),('NOUN','style','dobj',1),('PUNCT','.','punct',1)]
    monkeypatch.setattr(request,'style_descriptors',lambda raw:[(raw.index('sporty'),raw.index('sporty')+6,'sporty')])
    def cannot_compile(raw):raise ValueError('Unsupported preference in generation grammar')
    result=request.interpret(text,'','',parser=lambda raw:parsed(raw,rows,1),compiler=cannot_compile)
    assert result['fully_interpreted'] and result['clauses'][0]['optional']==optional
    assert result['clauses'][0]['document']['optional'] is not None if optional else result['clauses'][0]['document']['hard_intent'] is not None
    assert result['sources']['goal']==text


def test_garment_scoped_style_cannot_be_promoted_to_whole_outfit(monkeypatch):
    text='I prefer a sporty shirt.'
    rows=[('PRON','I','nsubj',1),('VERB','prefer','ROOT',1),('DET','a','det',4),('ADJ','sporty','amod',4),('NOUN','shirt','dobj',1),('PUNCT','.','punct',1)]
    monkeypatch.setattr(request,'style_descriptors',lambda raw:[(11,17,'sporty')])
    def refused(raw):raise ValueError('Unrepresentable scoped preference')
    result=request.interpret(text,'','',parser=lambda raw:parsed(raw,rows,1),compiler=refused)
    assert not result['fully_interpreted'] and result['clauses']==[]


def test_different_named_activities_cannot_be_equated_by_broad_family():
    # Independent event parses share a broad class but have distinct objects.
    def parser(text):
        if text==QUESTION:return parsed(text,ANNOTATIONS,3)
        words=text.split()
        class Doc(list):pass
        return Doc([Token(w,i,text.index(w),'VERB' if i==0 else 'NOUN','play' if i==0 else w,'ROOT') for i,w in enumerate(words)])
    def read(raw):return {**event(raw),'activity':{'text':raw},'version':'synthetic_activity_control'}
    result=request.interpret(QUESTION,'playing badminton','',parser=parser,compiler=forbidden,occasion_reader=read)
    assert not result['fully_interpreted']
    assert any('different' in row['reason'] for row in result['unresolved'])
