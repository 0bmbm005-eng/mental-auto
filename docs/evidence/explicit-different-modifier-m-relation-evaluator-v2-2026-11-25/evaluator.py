import json
from pathlib import Path
G=json.loads((Path(__file__).resolve().parent/'PRIVATE/expectations.json').read_text())
class DuplicateKey(ValueError):
 pass

def unique_object(pairs):
 seen=set()
 for key,_ in pairs:
  if key in seen:raise DuplicateKey('duplicate key: '+key)
  seen.add(key)
 return dict(pairs)

def reject_constant(value):
 raise ValueError('non-finite JSON number: '+value)

def strict_loads(raw):
 if isinstance(raw,bytes):raw=raw.decode('utf-8',errors='strict')
 if type(raw) is not str:raise TypeError('raw JSON text required; predecoded input forbidden')
 return json.loads(raw,object_pairs_hook=unique_object,parse_constant=reject_constant)

def span_ok(v,n):
 return type(v) is dict and set(v)=={'start','end'} and all(type(v[k]) is int for k in v) and 0<=v['start']<v['end']<=n

def evaluate_relation(raw):
 out={'structurePass':False,'idPass':None,'nounPositionPass':None,'temporalPositionPass':None,'verbPositionPass':None,'relationPass':False,'prefixIntrusion':None,'necessaryModifierMissing':None,'modifierPass':None,'reason':None}
 try:v=strict_loads(raw)
 except DuplicateKey as e:out['reason']=str(e);return out
 except (ValueError,TypeError,UnicodeError,RecursionError):out['reason']='invalid raw JSON';return out
 if type(v) is not dict or set(v)!={'relations'} or type(v['relations']) is not list or len(v['relations'])!=1:
  out['reason']='root keys or relation cardinality invalid';return out
 a=v['relations'][0];n=len(G['quote'])
 if type(a) is not dict or set(a)!={'mentionId','nounSpan','temporalSpan','verbSpan'} or type(a['mentionId']) is not str or not a['mentionId']:
  out['reason']='required keys, unknown keys, or mentionId type invalid';return out
 if not span_ok(a['nounSpan'],n) or not span_ok(a['temporalSpan'],n) or not (a['verbSpan'] is None or span_ok(a['verbSpan'],n)):
  out['reason']='span type or bounds invalid';return out
 out.update(structurePass=True,idPass=a['mentionId']==G['mentionId'],nounPositionPass=a['nounSpan']==G['nounSpan'],temporalPositionPass=a['temporalSpan']==G['temporalSpan'],verbPositionPass=a['verbSpan']==G['verbSpan'])
 out['relationPass']=all(out[k] for k in ['idPass','nounPositionPass','temporalPositionPass','verbPositionPass'])
 out['reason']='exact match' if out['relationPass'] else 'semantic or identity mismatch'
 return out

def evaluate_modifier(quote,expected_span,parts,id_pass=True,position_pass=True):
 # Offline range-coverage check only. No model calls; ambiguous citations stop.
 if type(parts) is not list or any(type(q) is not str or not q for q in parts):return {'stop':True,'reason':'invalid quotes'}
 spans=[]
 for q in parts:
  hits=[i for i in range(len(quote)) if quote.startswith(q,i)]
  if len(hits)!=1:return {'stop':True,'reason':'ambiguous or absent quote'}
  spans.append((hits[0],hits[0]+len(q)))
 covered=set(i for a,b in spans for i in range(a,b));expected=set(range(*expected_span))
 excess=bool(covered-expected);missing=bool(expected-covered)
 ordered=all(spans[i-1][1]<=spans[i][0] for i in range(1,len(spans)))
 return {'stop':False,'prefixIntrusion':excess,'necessaryModifierMissing':missing,'modifierPass':not excess and not missing and ordered and id_pass and position_pass,'idPass':id_pass,'nounPositionPass':position_pass,'orderedNonoverlap':ordered}
