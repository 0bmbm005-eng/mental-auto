from pathlib import Path
import json,hashlib,subprocess,shutil,sys,importlib.util,runpy
R=Path('/Users/kei/projects/mental-auto');E=R/'docs/evidence';V=E/'explicit-different-modifier-m-relation-evaluator-v2-2026-11-25';D=E/'explicit-different-modifier-m-relation-diagnostic-design-2026-11-25';P=E/'explicit-different-modifier-m-relation-diagnostic-preflight-stop-2026-11-25';O=Path('/tmp/mental-auto-m-relation-v2-four-trials-2026-11-25');O.mkdir(exist_ok=True)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,v):
 p=O/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
save('preservation-before.json',{'head':git('rev-parse','HEAD').decode().strip(),'status':git('status','--porcelain').decode(),'diffSha256':hashlib.sha256(git('diff','--binary','HEAD')).hexdigest(),'indexSha256':h(R/'.git/index')})
# Preserve all pre-existing untracked and tracked workspace files, excluding Git internals/dependencies.
save('evidence-hashes.before.json',{str(p):h(p) for p in E.rglob('*') if p.is_file()})
for source in [V,D,P]:
 for p in source.rglob('*'):
  if p.is_file():p.read_bytes()
 m=json.loads((source/'manifest-sha256.json').read_text());assert all(h(source/k)==v for k,v in m.items())
shutil.copytree(V,O/'frozen-v2',ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
sys.dont_write_bytecode=True;sys.path.insert(0,str(O/'frozen-v2'))
runpy.run_path(str(O/'frozen-v2/check_legacy25.py'),run_name='__main__');runpy.run_path(str(O/'frozen-v2/check_v2.py'),run_name='__main__')
from evaluator import evaluate_relation,strict_loads
import evaluator
assert Path(evaluator.__file__).resolve()==(O/'frozen-v2/evaluator.py').resolve()
assert h(Path(evaluator.__file__))==h(V/'evaluator.py')
save('evaluator-pin.json',{'version':'v2','source':str(V/'evaluator.py'),'loadedPath':evaluator.__file__,'sha256':h(V/'evaluator.py'),'legacyEvaluatorImported':False,'legacy25HarnessUsesV2':True})
# Freeze the exact production outer-envelope/content evaluation path before network access.
save('response_pipeline.py',r'''from evaluator import strict_loads,evaluate_relation

def assess(raw):
 try:outer=strict_loads(raw)
 except (ValueError,TypeError,UnicodeError,RecursionError) as e:
  return {'transportEnvelopePass':False,'relationEvaluation':None,'reason':'invalid/duplicate outer JSON: '+str(e)}
 if type(outer) is not dict or outer.get('done') is not True or outer.get('done_reason')!='stop' or type(outer.get('message')) is not dict or outer['message'].get('role')!='assistant' or type(outer['message'].get('content')) is not str:
  return {'transportEnvelopePass':False,'relationEvaluation':None,'reason':'missing/invalid/incomplete envelope'}
 return {'transportEnvelopePass':True,'model':outer.get('model'),'contentRaw':outer['message']['content'],'relationEvaluation':evaluate_relation(outer['message']['content'])}
''')
sys.path.insert(0,str(O));from response_pipeline import assess
tests=json.loads((V/'v2-test-results.json').read_text())['tests'];results=[]
for t in tests:
 envelope=json.dumps({'model':'qwen3.5:9b','done':True,'done_reason':'stop','message':{'role':'assistant','content':t['raw']}},ensure_ascii=False)
 result=assess(envelope);assert result['contentRaw']==t['raw'];assert all(result['relationEvaluation'].get(k)==v for k,v in t['expected'].items());results.append({'name':t['name'],'result':result,'pass':True})
outer_duplicate='{"done":false,"done":true,"done_reason":"stop","message":{"role":"assistant","content":"{}"}}';assert assess(outer_duplicate)['transportEnvelopePass'] is False
save('pipeline-synthetic-check.json',{'syntheticOnly':True,'modelCalls':0,'cases':results,'outerDuplicateRejected':True,'allPass':True,'contentNeverPredecodedOrReserialized':True})
plan=json.loads((V/'execution-plan.json').read_text());save('planned-execution.json',{'fixedBeforeSubmission':True,'plan':plan,'order':plan['order'],'maximumModelCalls':4,'actualAttempts':0,'retries':0,'preflightNoPreviousSubmission':True})
# No markers or model responses exist for these 4 trials in the three source folders.
found=[str(p) for root in [V,D,P] for p in root.rglob('*') if p.is_file() and ('submission-attempt' in p.name or p.name.endswith('response.raw.json'))];assert not found
save('unsent-verification.json',{'priorLedger':json.loads((P/'actual-call-ledger.json').read_text()),'v2Readiness':json.loads((V/'readiness.json').read_text()),'sourceMarkersOrResponses':found,'allFourUnsentBeforeThisRun':True})
a=json.loads((V/'requests/relation-baseline.json').read_text());b=json.loads((V/'requests/relation-procedure.json').read_text());schema=json.loads((V/'schema.json').read_text());gold=json.loads((V/'PRIVATE/expectations.json').read_text())
assert a['format']==b['format']==schema and a['messages'][1]==b['messages'][1]
assert all(a[k]==b[k] for k in a if k!='messages')
assert h(V/'PRIVATE/expectations.json')==h(D/'PRIVATE/expectations.json')
for req in [a,b]:
 assert '使った' not in req['messages'][0]['content']
 assert json.loads(req['messages'][0]['content'].split('\n出力Schema:\n')[1])==schema
q=gold['quote'];assert q[4:7]=='使った' and q[7:10]=='コップ' and q[0:4]=='そのあと'
save('static-preflight.json',{'pass':True,'v2PinVerified':True,'rawPipeline42CasesPass':True,'outerDuplicateRejected':True,'legacy25Pass':True,'additional42Pass':True,'noLegacyEvaluation':True,'schemaRequestsGoldConsistent':True,'goldNotSent':True,'expectedDigest':'c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a','versionCondition':'v2 plan requires measuring/recording version difference; no exact version equality specified. model/settings mismatch still stops; no condition waived.','priorVersion':'0.40.18 v2 measurement; historical0.40.17; original25 experiment version unmeasured'})
print(O)
