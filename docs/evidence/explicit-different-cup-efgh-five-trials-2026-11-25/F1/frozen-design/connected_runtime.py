"""Runtime only; consumes actual new raw response/public data. No answer labels/network."""
import importlib.util,json
from pathlib import Path
BASE=Path(__file__).resolve().parent
AUTO=object()
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
classification=module('cr',BASE/'stage1/runtime.py')
occurrence=module('oc',BASE/'occurrence_bridge.unchanged.py')
def same(a,b):return json.dumps(a,sort_keys=True,ensure_ascii=False)==json.dumps(b,sort_keys=True,ensure_ascii=False)
def bridge(raw_text,transport,*,actual_derived=AUTO,source_override=None):
 result={'status':'blocked_runtime_violation','classificationRuntime':None,'derivedIds':None,'derivationAuditPass':None,'request':None,'input':None,'transfer':None,'errors':[]}
 try:
  source=classification.read(BASE/'stage1/public/input.json')
  if source_override is not None and not same(source_override,source):raise ValueError('public source/candidate inventory changed')
  occurrence.validate_inventory(source)
  raw=classification.strict(raw_text)
  if type(raw) is not dict or type(raw.get('message')) is not dict or type(raw['message'].get('content')) is not str:raise ValueError('invalid whole HTTP envelope')
  normal=type(transport) is dict and type(transport.get('curlExitCode')) is int and transport['curlExitCode']==0 and transport.get('httpStatus')=='200' and raw.get('done') is True and raw.get('done_reason')=='stop'
  cr=classification.process(raw['message']['content'],source,classification.read(BASE/'stage1/public/schema.json'),normal);result['classificationRuntime']=cr
  if cr['status']!='ready':result['errors']=['stage1 validation or normal completion failed'];return result
  derived=cr['selectedIds'] if actual_derived is AUTO else actual_derived;result['derivedIds']=derived
  result['derivationAuditPass']=type(derived) is list and all(type(x) is str for x in derived) and same(derived,cr['selectedIds'])
  if not result['derivationAuditPass']:raise ValueError('actual derived IDs mismatch actual classifications')
  # Program-created adapter: old bridge receives these derived IDs, never model-selected IDs or gold.
  template=classification.read(BASE/'stage2/request.template.json')
  connected=occurrence.bridge(source,json.dumps({'selectedIds':derived},ensure_ascii=False),template,stage1_normal_completion=True)
  result.update(status=connected['status'],request=connected.get('request'),input=connected.get('input'),transfer=connected.get('transfer'),errors=connected.get('errors',[]))
  return result
 except (ValueError,KeyError,TypeError) as e:result['errors']=[str(e)];return result

def audit(raw_text,transport,actual_input,actual_request,*,actual_derived=AUTO):
 reference=bridge(raw_text,transport,actual_derived=actual_derived)
 return reference['status']=='ready' and same(actual_input,reference['input']) and same(actual_request,reference['request'])
