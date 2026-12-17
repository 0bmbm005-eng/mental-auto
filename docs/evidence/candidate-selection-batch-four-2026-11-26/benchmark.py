import json,pathlib,copy,hashlib,subprocess,time,statistics,datetime
O=pathlib.Path(__file__).resolve().parent; E=O.parent
SOURCES={'I':('explicit-different-cup-i-selection-one-sentence-ab-2026-11-26','modified'),'L':('explicit-different-cup-lm-selection-one-sentence-2026-11-26','L1'),'M':('explicit-different-cup-lm-selection-one-sentence-2026-11-26','M1'),'V':('explicit-different-vase-selection-one-sentence-ab-2026-11-26','modified')}
def read(p):return json.loads(p.read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def curlget(path):
 r=subprocess.run(['curl','-sS','--connect-timeout','5','--max-time','20','http://127.0.0.1:11434'+path],capture_output=True);assert r.returncode==0,r.stderr;return r.stdout
reqs={k:read(E/f/d/'selection.sent.request.json') for k,(f,d) in SOURCES.items()}
inputs={k:json.loads(r['messages'][1]['content']) for k,r in reqs.items()}
gold={k:read(E/f/d/'evaluation.json') for k,(f,d) in SOURCES.items()}
for k in reqs:
 assert all(reqs[k][f]==reqs['I'][f] for f in ['model','think','stream','options','format'])
 assert reqs[k]['messages'][0]==reqs['I']['messages'][0]
 g=gold[k];assert inputs[k]['quote'][slice(*g['expectedSpan'])]==g['expectedQuote']
 for m in inputs[k]['nounMentions']:assert inputs[k]['quote'][m['start']:m['end']]==m['coreQuote']
 save(O/'requests'/('A-'+k+'.json'),reqs[k])
item=copy.deepcopy(reqs['I']['format']);item['properties']['caseId']={'type':'string','minLength':1};item['required']=['caseId']+item['required']
schema={'type':'object','properties':{'results':{'type':'array','minItems':4,'maxItems':4,'items':item}},'required':['results'],'additionalProperties':False}
b=copy.deepcopy(reqs['I']);b['format']=schema
prefix=reqs['I']['messages'][0]['content'].split('\n出力JSON Schema:')[0]
b['messages'][0]['content']=prefix+'\n入力casesの各ケースを独立に処理し、各caseIdにつき1件、計4件の選択結果をresultsに返してください。各結果に入力のcaseIdをそのまま付け、他ケースのmentionIdや候補を混ぜないでください。\n出力JSON Schema:\n'+json.dumps(schema,ensure_ascii=False,indent=2)
b['messages'][1]['content']=json.dumps({'cases':[dict(caseId=k,**u) for k,u in inputs.items()]},ensure_ascii=False)
assert all({f:v for f,v in case.items() if f!='caseId'}==inputs[case['caseId']] for case in json.loads(b['messages'][1]['content'])['cases'])
save(O/'requests/B.json',b);save(O/'expected.PRIVATE.json',gold)
plan={'order':[['A','B'],['B','A'],['A','B']],'warmup':'A (4 sequential calls), then B (1 call), excluded from measured sets','settings':{f:b[f] for f in ['model','think','stream','options']},'scope':'固定候補からの選択。期待値・正解ラベルはリクエスト不送信。','candidateCriterion':'両方式12/12合格かつ、中央値短縮が両方式の最大セット時間レンジを上回る。3セットだけの限定判断。','contextCheck':'APIでprompt token数とモデルcontext_lengthを比較し、入力トークン数、キャッシュ数、全4ケース保持、done_reason=stop、eval_count<num_predictを記録。'}
save(O/'plan.json',plan)
if not (O/'baseline.json').exists():
 save(O/'baseline.json',{'head':subprocess.check_output(['git','rev-parse','HEAD']).decode(),'diffSha256':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'evidenceHashes':{str(p):sha(p) for f,d in SOURCES.values() for p in (E/f).rglob('*') if p.is_file()}})
(O/'tags.raw.json').write_bytes(curlget('/api/tags'))
tags=read(O/'tags.raw.json');model=next(m for m in tags['models'] if m['name']==b['model']);prev=next(m for m in read(E/SOURCES['I'][0]/'tags.raw.json')['models'] if m['name']==b['model']);assert model['digest']==prev['digest']
r=subprocess.run(['curl','-sS','--max-time','20','-H','Content-Type: application/json','-d',json.dumps({'model':b['model']}),'http://127.0.0.1:11434/api/show'],capture_output=True);assert r.returncode==0,r.stderr
(O/'model-show.raw.json').write_bytes(r.stdout);info=json.loads(r.stdout);context=[v for k,v in info.get('model_info',{}).items() if k.endswith('.context_length')];assert context
save(O/'preflight.json',{'sameModelDigest':True,'digest':model['digest'],'identicalGenerationSettings':True,'ARequestsPreserved':True,'BInputsIdenticalWithCaseIds':True,'modelContextLengths':context,'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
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
 d=O/label/method;results={};starts=[];ends=[];checks=[];idcheck=None
 if method=='A':
  for k in inputs:
   obj,ch,st,en=call(d/k,reqs[k]);starts.append(st);ends.append(en);checks.append(ch)
   results[k]=score(k,obj,ch['notTruncated'] and isinstance(obj,dict) and set(obj)=={'mentionId','selectedQuote'})
 else:
  obj,ch,st,en=call(d,b);starts.append(st);ends.append(en);checks.append(ch)
  rows=obj.get('results',[]) if isinstance(obj,dict) else [];ids=[r.get('caseId') for r in rows if isinstance(r,dict)]
  idcheck={'missing':[k for k in inputs if k not in ids],'duplicates':[k for k in inputs if ids.count(k)>1],'unexpected':[k for k in ids if k not in inputs],'exactlyFour':len(rows)==4}
  schemaok=isinstance(obj,dict) and set(obj)=={'results'} and len(rows)==4 and all(isinstance(r,dict) and set(r)=={'caseId','mentionId','selectedQuote'} and all(isinstance(v,str) and v for v in r.values()) for r in rows)
  for k in inputs:
   matches=[r for r in rows if isinstance(r,dict) and r.get('caseId')==k];row=matches[0] if len(matches)==1 else {}
   results[k]=score(k,row,ch['notTruncated'] and schemaok and len(matches)==1 and not idcheck['unexpected'])
  idcheck['mismatchedMentions']=[k for k,v in results.items() if not v['mentionIdMatches']]
  idcheck['crossCaseQuoteOrSpanErrors']=[k for k,v in results.items() if not v['pass']]
 total=max(ends)-min(starts);out={'method':method,'wallSeconds':total,'cases':results,'passCount':sum(r['pass'] for r in results.values()),'completionChecks':checks,'caseIdCheck':idcheck};save(d/'evaluation.json',out)
 print(label,method,round(total,3),'seconds',out['passCount'],'/4',flush=True);return out
allsets=[]
for method in ['A','B']:runset('warmup',method)
for n,order in enumerate(plan['order'],1):
 for method in order:allsets.append(runset('set-'+str(n),method))
summary={}
for method in ['A','B']:
 rows=[r for r in allsets if r['method']==method];times=[r['wallSeconds'] for r in rows];summary[method]={'passCount':sum(r['passCount'] for r in rows),'totalCases':12,'setSeconds':times,'medianSeconds':statistics.median(times),'rangeSeconds':max(times)-min(times)}
gain=summary['A']['medianSeconds']-summary['B']['medianSeconds'];spread=max(summary[m]['rangeSeconds'] for m in ['A','B']);candidate=all(summary[m]['passCount']==12 for m in ['A','B']) and gain>spread
summary.update(medianSavingSeconds=gain,medianSavingPercent=100*gain/summary['A']['medianSeconds'],maxWithinMethodRangeSeconds=spread,batchAdoptionCandidate=candidate,criterion=plan['candidateCriterion'])
save(O/'summary.json',summary);baseline=read(O/'baseline.json');save(O/'preservation.json',{'headUnchanged':baseline['head']==subprocess.check_output(['git','rev-parse','HEAD']).decode(),'trackedDiffUnchanged':baseline['diffSha256']==hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'previousEvidenceUnchanged':all(sha(pathlib.Path(p))==h for p,h in baseline['evidenceHashes'].items())});print(json.dumps(summary,ensure_ascii=False),flush=True)
