"""E4: file-based, offline development intake. No application/database integration.

Human/source declarations need actual operator checking; JSON and hashes do not
prove identity, consent or truth. No state means human validation has passed.
"""
import argparse
from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import secrets

from pydantic import TypeAdapter
import outfit_review_goal_evaluation as e3
from app.application.outfit_review.observation_v11 import Category,Role,ColourFact,PatternFact,StyleFact

VERSION='real-outfit-development-pilot-0.1.0'
REPO=Path(__file__).resolve().parents[2]
JUDGMENTS={'supports','possible_tension','unresolved','not_requested'}


def digest(value):return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def ident(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',value):raise ValueError('Invalid local identifier')
    if value in ('SIM_A','SIM_B') or value.startswith('DEV-PRACTICE'):raise ValueError('Reserved simulated identity')
    return value
def text(value):
    if not isinstance(value,str) or not value.strip():raise ValueError('A real source/reason must be supplied')
    return value
def real_only(value):
    if (value.get('simulation_only') is True or value.get('actual_human_reviewer') is False
        or value.get('human_validation_passed') is True
        or value.get('independently_submitted') is False or value.get('review_type','HUMAN')!='HUMAN'
        or value.get('reviewer_kind','HUMAN')!='HUMAN'
        or value.get('source_kind','real_photo') not in ('real_photo','independently_verified_information')):
        raise ValueError('Known simulated metadata cannot be promoted to a human/real record')
def write_new(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)


class RealGoal(e3.ResearchGoal):
    # A separate E4 input type; the E3 simulation entry points remain untouched.
    origin: str='wearer_explicit_offline_declaration'


class Pilot:
    def __init__(self,path):
        self.root=Path(path).resolve()
        if self.root.is_relative_to(REPO):raise ValueError('Pilot must be outside the application checkout/storage')
        self.manifest=read(self.root/'manifest.json')
        if self.manifest.get('version')!=VERSION:raise ValueError('Not an E4 development pilot')
        if self.manifest['pilot_implementation_sha256']!=sha256(Path(__file__).read_bytes()).hexdigest():raise ValueError('Pilot implementation changed; preserve the old study')
        if self.manifest['e3_kernel_sha256']!=sha256(Path(e3.__file__).read_bytes()).hexdigest():raise ValueError('Pinned E3 changed; do not silently change this pilot')
        if self.manifest['source_bank_sha256']!=sha256(e3.BANK.read_bytes()).hexdigest():raise ValueError('Pinned criteria/source bank changed')
        if self.manifest['e2_form_sha256']!=sha256((self.root/'E2_REVIEWER_FORM.txt').read_bytes()).hexdigest():raise ValueError('Pinned reviewer form changed')

    @classmethod
    def create(cls,path,form):
        root=Path(path).resolve()
        if root.is_relative_to(REPO):raise ValueError('Pilot must be outside the application checkout/storage')
        form=Path(form).read_bytes()
        if b'PART A' not in form or b'PART B' not in form:raise ValueError('Expected existing E2 form')
        root.mkdir(parents=True,exist_ok=False)
        (root/'E2_REVIEWER_FORM.txt').write_bytes(form)
        write_new(root/'manifest.json',dict(version=VERSION,scope='four_real_development_examples_only',
            pilot_implementation_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
            e3_kernel_sha256=sha256(Path(e3.__file__).read_bytes()).hexdigest(),source_bank_sha256=sha256(e3.BANK.read_bytes()).hexdigest(),
            e2_form_sha256=sha256(form).hexdigest(),human_validation_passed=False,production_activation=False))
        for n in range(1,5):write_new(root/'templates'/f'REAL-DEV-{n:02}.json',blank_example(f'REAL-DEV-{n:02}'))
        write_new(root/'templates/reviewer.json',dict(reviewer_id=None,person_ref=None,actual_human=None,
            consent_to_review=None,source_reference=None,self_reported_experience=None))
        write_new(root/'templates/garment.json',dict(id=None,category=None,role=None,
            colours=dict(state='unknown',values=[]),pattern=dict(state='unknown',values=[]),style=dict(state='unknown',values=[])))
        write_new(root/'templates/goal.json',dict(criterion=None,direction=None,scope=[],source_text=None,
            source_ref=None,origin='wearer_explicit_offline_declaration',unresolved_modifiers=[]))
        (root/'REAL_OUTFIT_INTAKE.txt').write_text(
            'REAL DEVELOPMENT INTAKE -- blank; no example or consent implied\n'
            'Slot REAL-DEV-01/02/03/04: ____\nWearer/requester pseudonym: ____\n'
            'Real photo file OR independently verified information file: ____\n'
            'Permission/consent to use and share with these two reviewers: ____\n'
            'Exact full wearer goal (including all meaningful conditions): ____\n'
            'Occasion and exact known requirements; say Unknown if unknown: ____\n'
            'For each actual garment: local ID, category, wearing role, colours, pattern, saved style label, source.\n'
            'Mark each attribute observed/confirmed by you, uncertain with possible values, or Unknown.\n'
            'Do not infer material, fit or hidden attributes from a name/photo.\n'
            'Explicit worn layers (over ID / under ID), or Unknown: ____\n'
            'Who personally confirmed these facts and where is that statement recorded? ____\n'
            'Goal direction: colour coordination / saved-style continuity / intentional contrast / ambiguous / none.\n'
            'Wearer confirms this annotation represents their full actual goal: ____\n'
            'No wardrobe registration, ownership verification, model inference or criterion approval occurs here.\n',encoding='utf-8')
        return cls(root)

    def _path(self,kind,id):return self.root/kind/(ident(id)+'.json')
    def _get(self,kind,id):
        if not self._path(kind,id).is_file():raise ValueError('Missing '+kind+' record '+id+'; pilot data is incomplete')
        record=read(self._path(kind,id))
        if digest(record['data'])!=record['sha256']:raise ValueError('Changed pilot record')
        if kind in ('part_a','part_b') and record['data'].get('captured_submission_source'):
            source=record['data']['captured_submission_source'];path=(self.root/source['local_reference']).resolve()
            if not path.is_relative_to(self.root/'sources') or sha256(path.read_bytes()).hexdigest()!=source['sha256']:raise ValueError('Changed original reviewer source')
        return record
    def _put(self,kind,id,data):
        path=self._path(kind,id);record=dict(data=data,sha256=digest(data),received_at=datetime.now(timezone.utc).isoformat())
        if path.exists():
            existing=self._get(kind,id)
            if existing['data']!=data:raise ValueError('Immutable pilot record conflict; no overwrite')
            return existing
        write_new(path,record);return record
    def _records(self,kind):return [self._get(kind,p.stem) for p in sorted((self.root/kind).glob('*.json'))]
    def _example(self,id):
        record=self._get('examples',id)
        for field in ('captured_source','captured_wearer_statement'):
            source=record['data'][field];path=(self.root/source['local_reference']).resolve()
            if not path.is_relative_to(self.root/'sources') or sha256(path.read_bytes()).hexdigest()!=source['sha256']:raise ValueError('Changed captured example evidence')
        return record
    def _asset(self,path):
        data=Path(path).read_bytes()
        if not data or len(data)>25_000_000:raise ValueError('Empty or oversized supplied evidence')
        hash=sha256(data).hexdigest();target=self.root/'sources'/hash
        if not target.exists():target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        return dict(sha256=hash,local_reference='sources/'+hash),data

    def reviewer(self,value):
        real_only(value);value=deepcopy(value);id=ident(value['reviewer_id']);person=ident(value['person_ref'])
        if value.get('actual_human') is not True or value.get('consent_to_review') is not True:raise ValueError('Actual human reviewer consent is required; an offer to participate is not enrollment')
        text(value.get('source_reference'))
        for other in self._records('reviewers'):
            if other['data']['reviewer_id']!=id and other['data']['person_ref']==person:raise ValueError('Two aliases do not make two independent people')
        if not self._path('reviewers',id).exists() and len(self._records('reviewers'))>=2:raise ValueError('Pilot supports two actual reviewers')
        return self._put('reviewers',id,value)

    def example(self,value,*,allow_manual=False):
        real_only(value);value=deepcopy(value);id=ident(value['example_id'])
        if id not in {f'REAL-DEV-{n:02}' for n in range(1,5)}:raise ValueError('Use one of four real-development slots')
        if value.get('source_class')!='real_development' or value.get('operator_checked_real_source') is not True:raise ValueError('Synthetic/practice data cannot enter the real pilot')
        ident(value['wearer_ref']);source=value['source']
        if source['kind'] not in (('real_photo','independently_verified_information','manual_garment_declaration') if allow_manual else ('real_photo','independently_verified_information')) or source['consent_granted'] is not True:raise ValueError('Real source and permission required')
        text(source['permission_reference']);text(value['human_confirmation_reference'])
        if value['occasion_text'] is not None:text(value['occasion_text'])
        if not isinstance(value['known_requirements'],list):raise ValueError('Retain requirements as a list of exact statements')
        for requirement in value['known_requirements']:text(requirement)
        statement=Path(value['wearer_statement_file']).read_text(encoding='utf-8-sig')
        if not statement.strip():raise ValueError('Actual wearer statement required')
        if value['actual_goal_text'] is not None:
            text(value['actual_goal_text'])
            if value['actual_goal_text'] not in statement:raise ValueError('Actual full goal must occur in the supplied wearer statement')
        ids=[ident(g['id']) for g in value['garments']]
        if not 1<=len(ids)<=24 or len(set(ids))!=len(ids):raise ValueError('Garment identities must be unique and bounded')
        for g in value['garments']:
            TypeAdapter(Category).validate_python(g['category']);TypeAdapter(Role).validate_python(g['role'])
            for field,model in [('colours',ColourFact),('pattern',PatternFact),('style',StyleFact)]:
                model.model_validate_json(json.dumps(g[field]))
        seen=set()
        for goal in value['goals']:
            parsed=RealGoal.model_validate_json(json.dumps(goal))
            if parsed.origin!='wearer_explicit_offline_declaration' or parsed.source_text!=value['actual_goal_text']:raise ValueError('Goal annotation must preserve the complete actual goal, not a dropped-condition excerpt')
            if parsed.criterion in seen or len(set(parsed.scope))!=len(parsed.scope) or not set(parsed.scope)<=set(ids):raise ValueError('Goal identity/scope mismatch')
            if not goal.get('source_ref') or value.get('wearer_confirmed_goal_annotations') is not True:raise ValueError('Wearer must confirm manual goal annotations; no NLP inference')
            # Reuse E3 typed-scope checks without disguising the real goal as a simulation.
            controlled=e3.research_goal(parsed.criterion,parsed.direction,parsed.scope,colour=parsed.named_repetition_colour,
                members=parsed.repetition_members,unresolved_modifiers=parsed.unresolved_modifiers)
            e3._goals([controlled],[dict(id=x) for x in ids]);seen.add(parsed.criterion)
        edges={}
        for layer in value['layers']:
            if layer['over'] not in ids or layer['under'] not in ids or layer['over']==layer['under'] or layer.get('wearer_confirmed') is not True:raise ValueError('Layer order requires explicit wearer evidence')
            text(layer['source_reference']);edges.setdefault(layer['over'],[]).append(layer['under'])
        def visit(node,path):
            if node in path:raise ValueError('Cyclic layer order')
            for other in edges.get(node,[]):visit(other,path|{node})
        for node in edges:visit(node,set())
        # Source checks precede writes. These are declared offline confirmations,
        # never B0/model attestations or authenticated wardrobe ownership.
        if source['kind']=='independently_verified_information':
            if ident(source['verified_by'])==value['wearer_ref']:raise ValueError('Independent information needs a separate actual verifier')
            text(source['verification_reference'])
        source_hash=sha256(Path(source['file']).read_bytes()).hexdigest()
        bank=e3.sources();sheets=json.loads(bank['files']['CASE_FACT_SHEETS.json']['raw_utf8'])
        known_simulated={r['image_sha256'] for r in sheets['cases']}|{s['sha256'] for s in bank['files'].values()}
        if source_hash in known_simulated:raise ValueError('Known synthetic/practice source cannot enter the real pilot')
        if source['kind']=='real_photo':
            from PIL import Image
            with Image.open(source['file']) as image:image.verify()
        asset,_=self._asset(source['file']);statement_asset,_=self._asset(value['wearer_statement_file'])
        value['captured_source']=asset;value['captured_wearer_statement']=statement_asset
        return self._put('examples',id,value)

    def form(self,example,reviewer,phase):
        row=self._example(example);self._get('reviewers',reviewer)
        base=dict(example_id=example,example_sha256=row['sha256'],reviewer_id=reviewer,submission_kind='human',
            actual_human=True,independently_completed=None,authorship_statement=None,answers=None)
        if phase=='A':
            base['seen_system_outputs']=None
            base['answers']=dict(facts=dict(source_binding=None,visual_facts=None,reason=None),
                palette=dict(judgment=None,reason=None),style=dict(judgment=None,reason=None),context=dict(judgment=None,reason=None),
                preference=dict(judgment=None,reason=None),change=dict(judgment=None,reason=None),missing_evidence=None,factual_issues=[])
        elif phase=='B':
            base['output_sha256']=self._get('outputs',example)['sha256']
            base['answers']=dict(more_useful=None,support=dict(X=None,Y=None),clarity=dict(X=None,Y=None),
                specificity=dict(X=None,Y=None),repetition=dict(X=None,Y=None),suggestion_assessment=None,reason=None,factual_issues=[])
        else:raise ValueError('Use Part A or B')
        return base

    def submit(self,phase,value):
        real_only(value);value=deepcopy(value);id=ident(value['example_id']);reviewer=ident(value['reviewer_id'])
        row=self._example(id);self._get('reviewers',reviewer)
        if value.get('submission_kind')!='human' or value.get('actual_human') is not True or value.get('independently_completed') is not True:raise ValueError('Simulated or proxy judgments are not human submissions')
        text(value.get('authorship_statement'))
        if value['example_sha256']!=row['sha256']:raise ValueError('Submission names a different example revision')
        answers=value['answers']
        for issue in answers.get('factual_issues',[]):
            if issue.get('garment_id') is not None and issue['garment_id'] not in {g['id'] for g in row['data']['garments']}:raise ValueError('Reported issue names a foreign garment')
            if issue['kind'] not in ('source_binding','visual_fact','opinion','missing_evidence'):raise ValueError('Keep factual issues separate from opinions')
            text(issue['reason'])
        if phase=='A':
            if self._path('outputs',id).exists() or value.get('seen_system_outputs') is not False:raise ValueError('Part A must be submitted before system outputs')
            for field in ('palette','style','context'):
                if answers[field]['judgment'] not in JUDGMENTS:raise ValueError('Invalid independent judgment')
                text(answers[field]['reason'])
            if answers['preference']['judgment'] not in ('like','mixed','dislike','no_opinion'):raise ValueError('Preference is separate')
            if answers['change']['judgment'] not in ('no_change_needed','possible_change','insufficient_evidence'):raise ValueError('Invalid change response')
            text(answers['change']['reason']);text(answers['facts']['reason'])
            if answers['facts']['source_binding'] not in ('correct','mismatch','unclear') or answers['facts']['visual_facts'] not in ('supported','contradicted','unassessable'):raise ValueError('Invalid factual audit')
        elif phase=='B':
            self._get('part_a',id+'--'+reviewer);output=self._get('outputs',id)
            if value['output_sha256']!=output['sha256']:raise ValueError('Part B names different outputs')
            if answers['more_useful'] not in ('X','Y','tie','neither','unclear'):raise ValueError('Keep ties and uncertainty')
            for label in ('X','Y'):
                if answers['support'][label] not in ('supported','unsupported','unclear'):raise ValueError('Invalid explanation support')
                for field,choices in [('clarity',('clear','unclear')),('specificity',('specific','generic')),('repetition',('concise','repetitive'))]:
                    if answers[field][label] not in choices:raise ValueError('Incomplete Part B '+field)
            if answers['suggestion_assessment'] not in ('justified','no_change_needed','unsupported','unclear'):raise ValueError('Incomplete suggestion assessment')
            text(answers['reason'])
        else:raise ValueError('Use Part A or B')
        if value.get('submission_source_file'):
            captured,_=self._asset(value['submission_source_file']);value['captured_submission_source']=captured
        return self._put('part_'+phase.lower(),id+'--'+reviewer,value)

    def release(self,id):
        self._example(id)
        if self._path('outputs',id).exists():
            result=self._get('outputs',id);self._packets(id,result['data']);return result
        reviewers=self._records('reviewers')
        if len(reviewers)!=2:raise ValueError('Need two genuinely enrolled reviewers before output release')
        example=self._example(id);parts=[self._get('part_a',id+'--'+r['data']['reviewer_id']) for r in reviewers]
        if example['data']['actual_goal_text'] is None:raise ValueError('Actual wearer goal is still missing')
        if example['data']['wearer_confirmed_goal_annotations'] is not True:raise ValueError('Wearer goal annotations are still unconfirmed; do not infer a missing preference')
        if any(p['data']['example_sha256']!=example['sha256'] for p in parts):raise ValueError('Stale Part A')
        baseline,candidate=assess_real(example['data'])
        first=secrets.choice(('X','Y'));orders={}
        for n,r in enumerate(reviewers):
            candidate_label=first if n==0 else ('Y' if first=='X' else 'X')
            orders[r['data']['reviewer_id']]={candidate_label:'E3',('Y' if candidate_label=='X' else 'X'):'D2_style_projection'}
        result=self._put('outputs',id,dict(example_sha256=example['sha256'],part_a_hashes=[p['sha256'] for p in parts],
            baseline=baseline,candidate=candidate,display_order_operator_only=orders))
        self._packets(id,result['data'])
        return result

    def _packets(self,id,result):
        for reviewer,order in result['display_order_operator_only'].items():
            packet='\n\n'.join(label+'\n'+(result['candidate']['text'] if order[label]=='E3' else result['baseline']['text']) for label in ('X','Y'))
            packet_path=self.root/'reviewer_packets'/(id+'--'+reviewer+'.txt')
            if packet_path.exists() and packet_path.read_text(encoding='utf-8')!=packet:raise ValueError('Changed reviewer output packet')
            if not packet_path.exists():packet_path.parent.mkdir(parents=True,exist_ok=True);packet_path.write_text(packet,encoding='utf-8')

    def status(self):
        examples=self._records('examples');reviewers=self._records('reviewers');comparisons=[]
        for case in examples:
            id=case['data']['example_id']
            self._example(id)
            if not self._path('outputs',id).exists():continue
            output=self._get('outputs',id)['data']
            for reviewer in reviewers:
                rid=reviewer['data']['reviewer_id'];a=self._get('part_a',id+'--'+rid)['data']['answers']
                judgments=output['candidate']['interpretations'];comparison={}
                for field,criterion in [('palette','palette_goal_cohesion'),('style','style_goal_relationship')]:
                    actual=next(j['status'] for j in judgments if j['criterion_id']==criterion)
                    label={'plausibly_supports_stated_goal':'supports','possible_tension_with_stated_goal':'possible_tension'}.get(actual,actual)
                    comparison[field]=dict(human=a[field],system=actual,categorical_match=a[field]['judgment']==label,
                        explicit_goal_supplied=any(g['criterion']==criterion for g in case['data']['goals']),
                        meaning='A difference is not automatically a factual error or fashion inaccuracy')
                comparison.update(example_id=id,reviewer_id=rid,context=dict(human=a['context'],system='context_unverified'),
                    reviewer_declares_same_person_as_wearer=reviewer['data']['person_ref']==case['data']['wearer_ref'],
                    personal_preference=a['preference'],reported_factual_issues=a.get('factual_issues',[]))
                if self._path('part_b',id+'--'+rid).exists():
                    b=self._get('part_b',id+'--'+rid)['data']['answers'];choice=b['more_useful']
                    comparison['part_b']=dict(answers=b,preferred_output=output['display_order_operator_only'][rid].get(choice,choice))
                comparisons.append(comparison)
        a_count=len(self._records('part_a'));b_count=len(self._records('part_b'));output_count=len(self._records('outputs'))
        return dict(version=VERSION,examples=len(examples),enrolled_reviewer_declarations=len(reviewers),
            part_a_submissions=a_count,released_outputs=output_count,
            part_b_submissions=b_count,comparisons=comparisons,
            data_collection_complete=len(examples)==4 and len(reviewers)==2 and a_count==8 and b_count==8 and output_count==4 and all(c['data']['actual_goal_text'] is not None for c in examples),
            missing_inputs=dict(real_examples=max(0,4-len(examples)),reviewer_declarations=max(0,2-len(reviewers)),
                part_a_submissions=max(0,8-a_count),part_b_submissions=max(0,8-b_count)),
            examples_missing_actual_goal=[c['data']['example_id'] for c in examples if c['data']['actual_goal_text'] is None],
            examples_pending_goal_annotation=[c['data']['example_id'] for c in examples if c['data']['wearer_confirmed_goal_annotations'] is not True],
            human_validation_passed=False,criteria_validated=False,production_activation=False,
            limitation='Offline declarations need real operator verification. No numerical fashion accuracy, majority truth or validated venue judgment is inferred.')


def assess_real(case):
    """E4 adapter to E3's pure calculator; never relabels real data as synthetic."""
    refs={};items=[];labels=[]
    for n,g in enumerate(case['garments'],1):
        alias='item'+str(n);items.append(dict(id=g['id'],alias=alias))
        for field in ('category','role'):
            refs[alias+'.'+field]=dict(kind='visual',state='unknown' if g[field]=='unknown' else 'confirmed',value=[] if g[field]=='unknown' else [g[field]],garment_ids=[g['id']],origin='offline_human_declaration_not_B0_or_model_evidence',source=case['human_confirmation_reference'])
        for field in ('colours','pattern','style'):
            refs[alias+'.'+field]=dict(kind='visual',state='confirmed' if g[field]['state']=='observed' else g[field]['state'],value=g[field]['values'],garment_ids=[g['id']],origin='offline_human_declaration_not_B0_or_model_evidence',source=case['human_confirmation_reference'])
        labels.append(e3.foundation._label(items[-1],refs)[0])
    baseline=dict(version='e4-d2-style-projection-0.1.0',text='Recorded outfit: '+', '.join(labels)+'.\n'+
        '\n'.join(i['id']+': saved style '+('/'.join(i['style']['values']) if i['style']['state']=='observed' else 'unconfirmed') for i in case['garments']),
        renderer='Existing D1 _label plus E4 factual template; not historical D2 concise_feedback on a real case',source_sha256=digest(case))
    goals={g['criterion']:RealGoal.model_validate_json(json.dumps(g)) for g in case['goals']}
    judgments=[e3._assess(c,goals.get(c),items,refs,e3.sources()) for c in e3.CARDS]
    for j in judgments:
        # E3's historical ambiguous-goal wording is simulation-specific. Preserve
        # its result/reasons, adapting only that phrase for real declarations.
        j['explanation']=j['explanation'].replace('supplied hypothetical goal','stated goal')
    candidate=dict(version='e4-real-declaration-e3-adapter-0.1.0',evidence_class='real_development_offline_human_declarations_not_authenticated_wardrobe',
        source_sha256=digest(case),e3_kernel_sha256=sha256(Path(e3.__file__).read_bytes()).hexdigest(),interpretations=judgments,
        confirmed_facts={k:v for k,v in refs.items() if v['state']=='confirmed'},unconfirmed_details={k:v for k,v in refs.items() if v['state']!='confirmed'},
        wearer_declared_layers=deepcopy(case['layers']),occasion_text=case['occasion_text'],known_requirements=case['known_requirements'],
        context_status='context_unverified',policy_verification='Not independently compiled from free-text requirements; no context/venue verdict',
        garment_changes=[],scores=None,criteria_human_validated=False,production_activation=False)
    titles={'palette_goal_cohesion':'Colour coordination','style_goal_relationship':'Style goal'}
    candidate['text']='\n'.join(titles[j['criterion_id']]+': '+j['status'].replace('_',' ')+'\n'+j['explanation'] for j in judgments)+'\nContext is unverified; no venue or replacement claim.'
    return baseline,candidate


def blank_example(id):
    return dict(example_id=id,source_class='real_development',operator_checked_real_source=None,wearer_ref=None,
        source=dict(kind=None,file=None,consent_granted=None,permission_reference=None,verified_by=None,verification_reference=None),
        wearer_statement_file=None,human_confirmation_reference=None,wearer_confirmed_goal_annotations=None,
        actual_goal_text=None,occasion_text=None,known_requirements=[],goals=[],garments=[],layers=[])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pilot',required=True)
    p.add_argument('command',choices=('init','reviewer','example','part-a','part-b','release','status','form'))
    p.add_argument('argument',nargs='?');p.add_argument('--e2-form');p.add_argument('--reviewer');p.add_argument('--phase',choices=('A','B'));p.add_argument('--save')
    a=p.parse_args()
    if a.command=='init':result=Pilot.create(a.pilot,a.e2_form).status()
    else:
        pilot=Pilot(a.pilot)
        if a.command in ('reviewer','example'):result=getattr(pilot,a.command)(read(a.argument))
        elif a.command in ('part-a','part-b'):
            submission=read(a.argument)
            submission.setdefault('submission_source_file',str(Path(a.argument).resolve()))
            result=pilot.submit(a.command[-1].upper(),submission)
        elif a.command=='release':result=pilot.release(a.argument)
        elif a.command=='form':result=pilot.form(a.argument,a.reviewer,a.phase)
        else:result=pilot.status()
    if a.save:write_new(a.save,result)
    else:print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,FileNotFoundError) as error:raise SystemExit('Pilot not ready: '+str(error)) from None
