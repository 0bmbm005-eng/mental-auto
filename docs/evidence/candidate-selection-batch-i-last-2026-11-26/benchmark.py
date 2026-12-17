import json,pathlib,copy,hashlib,subprocess,time,statistics,datetime
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('candidate-selection-batch-four-2026-11-26')
def read(p):return json.loads(p.read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
requests={m:read(O/'requests'/f'{m}.json') for m in ['original','i-last']}
inputs={c['caseId']:c for c in json.loads(requests['original']['messages'][1]['content'])['cases']};gold=read(O/'expected.PRIVATE.json')
assert not (O/'warmup').exists(),'No reruns allowed'
save(O/'baseline.json',{'head':subprocess.check_output(['git','rev-parse','HEAD']).decode(),'diffSha256':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'evidenceHashes':{str(p):sha(p) for p in P.rglob('*') if p.is_file()}})
r=subprocess.run(['curl','-sS','--max-time','15','http://127.0.0.1:11434/api/ps'],capture_output=True);assert r.returncode==0,r.stderr
(O/'model-runtime.raw.json').write_bytes(r.stdout);model=next(m for m in json.loads(r.stdout)['models'] if m['name']==requests['original']['model']);assert model['digest']==read(P/'preflight.json')['digest'];context=[model['context_length']]
save(O/'plan.json',{'warmup':['original','i-last'],'measuredOrder':[['original','i-last'],['i-last','original'],['original','i-last']],'measuredCalls':6,'warmupCalls':2,'sequential':True,'settings':{k:requests['original'][k] for k in ['model','options','think','stream']},'sameModelDigest':True,'runtimeContextLength':context[0]})
def call(d,request):
 d.mkdir(parents=True,exist_ok=True);marker=d/'attempt.json';assert not marker.exists(),'Attempt already exists; no reruns'
 save(d/'request.json',request);save(marker,{'attempt':1,'time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 start=time.perf_counter()
 r=subprocess.run(['curl','-sS','--connect-timeout','5','--max-time','180','-D',str(d/'headers.txt'),'-o',str(d/'response.raw.json'),'-w','%{http_code}','-H','Content-Type: application/json','--data-binary','@'+str(d/'request.json'),'http://127.0.0.1:11434/api/chat'],capture_output=True,text=True)
 end=time.perf_counter();(d/'stderr.txt').write_text(r.stderr);save(d/'transport.json',{'curlExit':r.returncode,'httpStatus':r.stdout,'wallSeconds':end-start})
 raw=read(d/'response.raw.json');content=raw['message']['content'];(d/'content.raw.txt').write_text(content)
 obj=json.loads(content)
 check={'normalCompletion':r.returncode==0 and r.stdout=='200' and raw.get('done') is True and raw.get('done_reason')=='stop','promptEvalCount':raw.get('prompt_eval_count'),'promptCachedCount':raw.get('prompt_eval_cached_count'),'evalCount':raw.get('eval_count'),'doneReason':raw.get('done_reason'),'inputBelowModelContext':0<raw.get('prompt_eval_count',0)<min(context),'outputBelowTokenLimit':raw.get('eval_count',512)<request['options']['num_predict']}
 check['notTruncated']=check['normalCompletion'] and check['inputBelowModelContext'] and check['outputBelowTokenLimit'];save(d/'completion-check.json',check)
 return obj,check,start,end

def score(k,row,valid):
 q=row.get('selectedQuote') if isinstance(row,dict) else None;u=inputs[k];g=gold[k];spans=[[i,i+len(q)] for i in range(len(u['quote'])) if q and u['quote'].startswith(q,i)] if isinstance(q,str) else []
 rank=u['candidateQuotes'].index(q)+1 if q in u['candidateQuotes'] else None
 ident=isinstance(row,dict) and row.get('mentionId')==u['selectionTargetId']
 return {'selectedQuote':q,'spans':spans,'candidateRank':rank,'mentionIdMatches':ident,'pass':valid and ident and rank is not None and q==g['expectedQuote'] and spans==[g['expectedSpan']]}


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
