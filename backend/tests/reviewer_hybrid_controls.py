from copy import deepcopy
from tests.test_outfit_review_request_understanding import Token
from app.application.outfit_review import review_request_hybrid as reader
class Sentence(list):pass
class Doc(list):pass
def reconstruct(row):
 tokens=[Token(t['text'],i,t['start'],t['pos'],t['lemma'],t['dep']) for i,t in enumerate(row['tokens'])]
 for token,source in zip(tokens,row['tokens']):token.nodes=tokens;token.head=tokens[source['head']];token.tag_=source['tag']
 doc=Doc(tokens);doc.sents=[]
 for s in row['sentences']:
  sent=Sentence(tokens[s['start']:s['end']]);sent.root=tokens[s['root']];doc.sents.append(sent)
 return doc

def replay(row):
 trace=row['trace'];controls=[]
 def parser(raw):
  found=next((r for r in trace if r['kind']=='syntax' and r['source']==raw),None)
  if found:return reconstruct(found)
  for item in trace:
   if item['kind']!='syntax' or raw not in item['source']:continue
   a=item['source'].index(raw);b=a+len(raw);pairs=[(i,t) for i,t in enumerate(item['tokens']) if a<=t['start'] and t['start']+len(t['text'])<=b]
   ix={i:n for n,(i,t) in enumerate(pairs)};nodes=[{**t,'start':t['start']-a,'head':ix.get(t['head'],ix[i]),'dep':t['dep'] if t['head'] in ix else 'ROOT'} for i,t in pairs]
   roots=[i for i,t in enumerate(nodes) if t['dep']=='ROOT']
   if len(roots)==1:controls.append(dict(kind='dependency_slice',source=raw));return reconstruct(dict(tokens=nodes,sentences=[dict(start=0,end=len(nodes),root=roots[0])]))
  raise ValueError('Retained syntax unavailable: '+raw)
 def lookup(kind,raw):
  row=next((r for r in trace if r['source']==raw and r['kind'] in (kind,kind+'_refusal')),None)
  if not row or 'value' not in row:raise ValueError('Retained result unavailable/refused: '+kind+': '+raw)
  return deepcopy(row['value'])
 value=reader.interpret(**row['sources'],parser=parser,compiler=lambda r:lookup('compiler',r),occasion_reader=lambda r:lookup('activity',r),proposal_reader=lambda r:lookup('proposal',r),classifier=lambda r:lookup('classifier',r))
 return dict(id=row['id'],sources=row['sources'],expected=row['expected'],actual=value,controls=controls)
