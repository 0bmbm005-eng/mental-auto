"""No gold labels, network or model calls. Validate full content, derive occurrence IDs."""
import json
from collections import Counter
from pathlib import Path
BASE=Path(__file__).resolve().parent
CATEGORIES=['物体','場所','時間','抽象・判断表現','その他']
def strict(text):
 def pairs(items):
  d={}
  for k,v in items:
   if k in d:raise ValueError('duplicate JSON key')
   d[k]=v
  return d
 def invalid(x):raise ValueError('non-JSON constant')
 return json.loads(text,object_pairs_hook=pairs,parse_constant=invalid)
def read(p):return strict(p.read_text())
def schema_errors(x,s,path='$'):
 allowed={'type','properties','required','additionalProperties','items','minLength','enum'}
 if set(s)-allowed:raise ValueError('unsupported schema keyword')
 if type(x) is not {'object':dict,'array':list,'string':str}[s['type']]:return [path+': type']
 errors=[]
 if 'enum' in s and x not in s['enum']:errors.append(path+': enum')
 if type(x) is dict:
  errors += [path+': missing '+k for k in s.get('required',[]) if k not in x]
  if s.get('additionalProperties') is False:errors += [path+': extra '+k for k in x if k not in s['properties']]
  for k,v in x.items():
   if k in s['properties']:errors+=schema_errors(v,s['properties'][k],path+'.'+k)
 elif type(x) is list:
  for k,v in enumerate(x):errors+=schema_errors(v,s['items'],path+'['+str(k)+']')
 elif len(x)<s.get('minLength',0):errors.append(path+': minLength')
 return errors
def derive(classifications,candidates):
 # Call only after validation. No PRIVATE file or expected ID access.
 labels={r['id']:r['category'] for r in classifications}
 return [r['id'] for r in candidates if labels[r['id']]=='物体']
def process(content,input_data,schema,normal_completion=True):
 r={'status':'blocked','formatPass':False,'coveragePass':None,'normalCompletion':normal_completion is True,'missingIds':[],'duplicateIds':[],'unknownIds':[],'invalidCategories':[],'schemaErrors':[],'classifications':None,'selectedIds':None,'errors':[]}
 try:
  candidates=input_data['candidates'];quote=input_data['quote'];ids=[c['id'] for c in candidates]
  if len(ids)!=len(set(ids)) or any(type(c['start']) is not int or type(c['end']) is not int or not 0<=c['start']<c['end']<=len(quote) or quote[c['start']:c['end']]!=c['surface'] for c in candidates):raise ValueError('invalid public candidate IDs/positions')
  obj=strict(content);r['schemaErrors']=schema_errors(obj,schema)
  if type(obj) is dict and type(obj.get('classifications')) is list:
   r['invalidCategories']=[{'index':k,'category':x.get('category')} for k,x in enumerate(obj['classifications']) if type(x) is dict and x.get('category') not in CATEGORIES]
  if r['schemaErrors']:return r
  r['formatPass']=True;r['classifications']=obj['classifications'];counts=Counter(x['id'] for x in obj['classifications']);known=set(ids)
  r.update(missingIds=[x for x in ids if x not in counts],duplicateIds=[x for x,n in counts.items() if n>1],unknownIds=[x for x in counts if x not in known])
  r['coveragePass']=not any([r['missingIds'],r['duplicateIds'],r['unknownIds']])
  if not r['coveragePass'] or normal_completion is not True:return r
  r['selectedIds']=derive(obj['classifications'],candidates);r['status']='ready';return r
 except (ValueError,KeyError,TypeError) as e:r['errors']=[str(e)];return r
