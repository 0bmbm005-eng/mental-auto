import pathlib,json,copy
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('candidate-selection-batch-four-2026-11-26')
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
a=json.loads((P/'requests/B.json').read_text());b=copy.deepcopy(a);u=json.loads(a['messages'][1]['content']);v=copy.deepcopy(u);assert [c['caseId'] for c in u['cases']]==['I','L','M','V'];v['cases']=v['cases'][1:]+v['cases'][:1];b['messages'][1]['content']=json.dumps(v,ensure_ascii=False)
x=copy.deepcopy(b);x['messages'][1]['content']=a['messages'][1]['content'];assert x==a;assert v['cases']==[u['cases'][i] for i in [1,2,3,0]]
(O/'requests').mkdir();(O/'requests/original.json').write_bytes((P/'requests/B.json').read_bytes());save(O/'requests/i-last.json',b);(O/'expected.PRIVATE.json').write_bytes((P/'expected.PRIVATE.json').read_bytes())
save(O/'request-verification.json',{'onlyCaseOrderChanged':True,'originalRequestBytePreserved':True,'originalOrder':['I','L','M','V'],'comparisonOrder':['L','M','V','I'],'allCaseObjectsUnchanged':True,'otherRequestFieldsUnchanged':True,'goldOnlyForScoring':True})
old=(P/'benchmark.py').read_text();functions=old[old.index('def call('):old.index('def runset(')]
prefix='''import json,pathlib,copy,hashlib,subprocess,time,statistics,datetime
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('candidate-selection-batch-four-2026-11-26')
def read(p):return json.loads(p.read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
requests={m:read(O/'requests'/f'{m}.json') for m in ['original','i-last']}
inputs={c['caseId']:c for c in json.loads(requests['original']['messages'][1]['content'])['cases']};gold=read(O/'expected.PRIVATE.json')
assert not (O/'warmup').exists(),'No reruns allowed'
save(O/'baseline.json',{'head':subprocess.check_output(['git','rev-parse','HEAD']).decode(),'diffSha256':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'evidenceHashes':{str(p):sha(p) for p in P.rglob('*') if p.is_file()}})
r=subprocess.run(['curl','-sS','--max-time','15','http://127.0.0.1:11434/api/ps'],capture_output=True);assert r.returncode==0,r.stderr
(O/'model-runtime.raw.json').write_bytes(r.stdout);model=next(m for m in json.loads(r.stdout)['models'] if m['name']==requests['original']['model']);assert model['digest']==read(P/'preflight.json')['digest'];context=[model['context_length']]
save(O/'plan.json',{'warmup':['original','i-last'],'measuredOrder':[['original','i-last'],['i-last','original'],['original','i-last']],'measuredCalls':6,'warmupCalls':2,'sequential':True,'settings':{k:requests['original'][k] for k in ['model','options','think','stream']},'sameModelDigest':True,'runtimeContextLength':context[0]})
'''
body='''
def runset(label,method):
 request=requests[method];d=O/label/method;obj,ch,start,end=call(d,request)
 rows=obj.get('results',[]) if isinstance(obj,dict) else [];ids=[r.get('caseId') for r in rows if isinstance(r,dict)];order=[c['caseId'] for c in json.loads(request['messages'][1]['content'])['cases']]
 idcheck={'missing':[k for k in inputs if k not in ids],'duplicates':[k for k in inputs if ids.count(k)>1],'unexpected':[k for k in ids if k not in inputs],'exactlyFour':len(rows)==4}
 schemaok=isinstance(obj,dict) and set(obj)=={'results'} and len(rows)==4 and all(isinstance(r,dict) and set(r)=={'caseId','mentionId','selectedQuote'} and all(isinstance(v,str) and v for v in r.values()) for r in rows)
 results={}
 for k in inputs:
  matches=[r for r in rows if isinstance(r,dict) and r.get('caseId')==k];row=matches[0] if len(matches)==1 else {}
  results[k]=score(k,row,ch['notTruncated'] and schemaok and len(matches)==1 and not idcheck['unexpected']);results[k]['requestPosition']=order.index(k)+1
 idcheck['mismatchedMentions']=[k for k,v in results.items() if not v['mentionIdMatches']];idcheck['quoteOrSpanErrors']=[k for k,v in results.items() if not v['pass']]
 out={'method':method,'wallSeconds':end-start,'requestOrder':order,'cases':results,'passCount':sum(r['pass'] for r in results.values()),'caseIdCheck':idcheck,'completionCheck':ch};save(d/'evaluation.json',out);print(label,method,round(end-start,3),'seconds',out['passCount'],'/4',flush=True);return out
for m in ['original','i-last']:runset('warmup',m)
allsets=[]
for n,order in enumerate([['original','i-last'],['i-last','original'],['original','i-last']],1):
 for m in order:allsets.append(runset('set-'+str(n),m))
summary={}
for m in requests:
 rows=[r for r in allsets if r['method']==m];times=[r['wallSeconds'] for r in rows];summary[m]={'passCount':sum(r['passCount'] for r in rows),'totalCases':12,'setSeconds':times,'medianSeconds':statistics.median(times)}
summary['conclusion']='今回の2通りの並び順で全件合格' if all(summary[m]['passCount']==12 for m in requests) else '不合格あり。ケース別結果を参照。'
save(O/'summary.json',summary);baseline=read(O/'baseline.json');save(O/'preservation.json',{'headUnchanged':baseline['head']==subprocess.check_output(['git','rev-parse','HEAD']).decode(),'trackedDiffUnchanged':baseline['diffSha256']==hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'previousEvidenceUnchanged':all(sha(pathlib.Path(p))==h for p,h in baseline['evidenceHashes'].items())});print(json.dumps(summary,ensure_ascii=False),flush=True)
'''
(O/'benchmark.py').write_text(prefix+functions+body);print('送信前検証OK：Iだけ末尾へ移動。全ケース内部と他フィールドは一致。')
