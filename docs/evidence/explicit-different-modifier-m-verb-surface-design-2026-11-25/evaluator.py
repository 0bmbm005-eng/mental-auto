import json
from pathlib import Path
G=json.loads((Path(__file__).resolve().parent/'PRIVATE/expectations.json').read_text())

def unique_object(pairs):
 seen=set()
 for k,_ in pairs:
  if k in seen:raise ValueError('duplicate JSON key: '+k)
  seen.add(k)
 return dict(pairs)

def reject_constant(v):raise ValueError('non-finite number')
def strict_loads(raw):
 if isinstance(raw,bytes):raw=raw.decode('utf-8','strict')
 if type(raw) is not str:raise TypeError('raw JSON required')
 return json.loads(raw,object_pairs_hook=unique_object,parse_constant=reject_constant)

def evaluate(raw,gold=None):
 g=G if gold is None else gold
 out={'structurePass':False,'idPass':None,'surfaceInSource':None,'surfaceBoundaryPass':None,'provisionalSurfaceMatch':None,'conditionalSemanticMatch':None,'semanticMatch':None,'occurrenceUnique':None,'specificOccurrenceMatch':None,'conditionalPass':False,'overall':False,'readingResolved':g['readingResolved'],'positionRetention':None,'modifierQuoteGeneration':None,'necessaryModifierRetention':None,'prefixIntrusion':None,'reason':None}
 try:v=strict_loads(raw)
 except (ValueError,TypeError,UnicodeError,RecursionError):out['reason']='invalid or duplicate raw JSON';return out
 if type(v) is not dict or set(v)!={'relations'} or type(v['relations']) is not list or len(v['relations'])!=1:
  out['reason']='invalid root or answer count';return out
 a=v['relations'][0]
 if type(a) is not dict or set(a)!={'mentionId','verbSurface'} or type(a['mentionId']) is not str or not a['mentionId'] or not (a['verbSurface'] is None or type(a['verbSurface']) is str and len(a['verbSurface'])>0):
  out['reason']='invalid keys or types';return out
 out['structurePass']=True;out['idPass']=a['mentionId']==g['mentionId'];s=a['verbSurface']
 if s is None:out.update(overall=None if out['idPass'] else False,reason='null is unknown, not success');return out
 source=g['quote'];hits=[i for i in range(len(source)) if source.startswith(s,i)];out['surfaceInSource']=bool(hits);out['occurrenceUnique']=len(hits)==1;out['provisionalSurfaceMatch']=s==g['provisionalExpectedSurface']
 # Inventory belongs only to the scoring side; no morphological guessing or repair.
 inventory=g['predicateInventory']
 for p in inventory:
  start,end=p['span']
  if not (type(start) is int and type(end) is int and 0<=start<end<=len(source) and source[start:end]==p['surface']):raise ValueError('invalid scoring inventory; STOP')
 excluded=g.get('excludedSpans',[])
 for p in excluded:
  start,end=p['span']
  if not (type(start) is int and type(end) is int and 0<=start<end<=len(source)):raise ValueError('invalid excluded inventory; STOP')
 full=[p for p in inventory if p['surface']==s]
 if full:
  out['surfaceBoundaryPass']=True
  if len(hits)==1 and len(full)==1:
   out['specificOccurrenceMatch']=full[0]['span']==g['provisionalExpectedSpan'];out['conditionalSemanticMatch']=out['specificOccurrenceMatch']
   if g['readingResolved']:out['semanticMatch']=out['conditionalSemanticMatch']
 elif not hits:out['surfaceBoundaryPass']=False
 else:
  # A containment relation is only a boundary diagnostic; it does not infer intention.
  excluded_overlap=any(i<p['span'][1] and i+len(s)>p['span'][0] for i in hits for p in excluded)
  containment=any((i<=p['span'][0] and i+len(s)>=p['span'][1]) or (p['span'][0]<=i and i+len(s)<=p['span'][1]) for i in hits for p in inventory)
  out['surfaceBoundaryPass']=False if containment or excluded_overlap else None
 out['conditionalPass']=out['idPass'] and out['surfaceBoundaryPass'] is True and out['conditionalSemanticMatch'] is True and out['occurrenceUnique'] is True
 if not out['idPass'] or out['surfaceBoundaryPass'] is False:out['overall']=False
 elif not g['readingResolved'] or out['conditionalSemanticMatch'] is None:out['overall']=None
 else:out['overall']=out['conditionalPass']
 out['reason']='conditional score only; unresolved reading blocks execution' if not g['readingResolved'] else 'evaluated without repair'
 return out
