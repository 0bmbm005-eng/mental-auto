import pathlib,json,copy,difflib
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('candidate-selection-batch-four-2026-11-26')
def read(p):return json.loads(p.read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
order=['L','M','V','I'];base=read(P/'requests/B.json');cases={c['caseId']:c for c in json.loads(base['messages'][1]['content'])['cases']};ver={}
for k in order:
 src=P/'requests'/f'A-{k}.json';a=read(src);assert json.loads(a['messages'][1]['content'])=={f:v for f,v in cases[k].items() if f!='caseId'}
 (O/'requests').mkdir(exist_ok=True);(O/'requests'/f'A-{k}.json').write_bytes(src.read_bytes())
for label,ids in [('LM',['L','M']),('VI',['V','I'])]:
 b=copy.deepcopy(base);b['format']['properties']['results']['minItems']=2;b['format']['properties']['results']['maxItems']=2
 sys=base['messages'][0]['content'];b['messages'][0]['content']=sys.replace('計4件','計2件').replace('"minItems": 4','"minItems": 2').replace('"maxItems": 4','"maxItems": 2');assert b['messages'][0]['content'].split('\n出力JSON Schema:')[1].strip()==json.dumps(b['format'],ensure_ascii=False,indent=2)
 b['messages'][1]['content']=json.dumps({'cases':[cases[k] for k in ids]},ensure_ascii=False)
 for f in ['model','options','think','stream']:assert b[f]==base[f]
 restored=copy.deepcopy(b);restored['format']['properties']['results']['minItems']=4;restored['format']['properties']['results']['maxItems']=4;restored['messages'][0]['content']=restored['messages'][0]['content'].replace('計2件','計4件').replace('"minItems": 2','"minItems": 4').replace('"maxItems": 2','"maxItems": 4');restored['messages'][1]['content']=base['messages'][1]['content'];assert restored==base
 save(O/'requests'/f'B-{label}.json',b);ver[label]={'caseIds':ids,'onlyChanges':'ケース一覧の2件への分割、計4件→計2件、Schema minItems/maxItems 4→2（指示内Schemaも同じ）','allOtherFieldsUnchanged':True}
 (O/f'diff-{label}.txt').write_text(''.join(difflib.unified_diff(json.dumps(base,ensure_ascii=False,indent=2).splitlines(True),json.dumps(b,ensure_ascii=False,indent=2).splitlines(True),fromfile='previous-four',tofile=label)))
(O/'expected.PRIVATE.json').write_bytes((P/'expected.PRIVATE.json').read_bytes());save(O/'request-verification.json',ver)
old=(P/'benchmark.py').read_text();functions=old[old.index('def call('):old.index('def runset(')]
prefix='''import json,pathlib,hashlib,subprocess,time,statistics,datetime
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('candidate-selection-batch-four-2026-11-26')
def read(p):return json.loads(p.read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
order=['L','M','V','I'];reqs={k:read(O/'requests'/f'A-{k}.json') for k in order};pairs={label:read(O/'requests'/f'B-{label}.json') for label in ['LM','VI']};inputs={k:json.loads(reqs[k]['messages'][1]['content']) for k in order};gold=read(O/'expected.PRIVATE.json')
assert not (O/'warmup').exists(),'No reruns'
if not (O/'baseline.json').exists():save(O/'baseline.json',{'head':subprocess.check_output(['git','rev-parse','HEAD']).decode(),'diffSha256':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'evidenceHashes':{str(f):sha(f) for folder in [P,O.with_name('candidate-selection-batch-i-last-repeat-2026-11-26')] for f in folder.rglob('*') if f.is_file()}})
r=subprocess.run(['curl','-sS','--max-time','15','http://127.0.0.1:11434/api/ps'],capture_output=True);assert r.returncode==0,r.stderr
(O/'model-runtime.raw.json').write_bytes(r.stdout);model=next(m for m in json.loads(r.stdout)['models'] if m['name']==reqs['I']['model']);assert model['digest']==read(P/'preflight.json')['digest'];context=[model['context_length']]
save(O/'plan.json',{'order':[['A','B'],['B','A'],['A','B']],'warmup':'両方式で4件一組を各1回、集計外','caseOrder':order,'BGroups':[['L','M'],['V','I']],'settings':{k:reqs['I'][k] for k in ['model','options','think','stream']},'sameModelDigest':True,'candidateCriterion':'両方式12/12合格かつ中央値短縮が方式内最大レンジを上回れば、この固定4ケースの2件一括を採用候補。'})
'''
body='''
def runset(label,method):
 d=O/label/method;results={};starts=[];ends=[];checks=[];idscores={}
 if method=='A':
  for k in order:
   obj,ch,st,en=call(d/k,reqs[k]);starts.append(st);ends.append(en);checks.append(ch);results[k]=score(k,obj,ch['notTruncated'] and isinstance(obj,dict) and set(obj)=={'mentionId','selectedQuote'})
 else:
  for name,request in pairs.items():
   expectedIds=[c['caseId'] for c in json.loads(request['messages'][1]['content'])['cases']];obj,ch,st,en=call(d/name,request);starts.append(st);ends.append(en);checks.append(ch)
   rows=obj.get('results',[]) if isinstance(obj,dict) else [];ids=[r.get('caseId') for r in rows if isinstance(r,dict)];schemaok=isinstance(obj,dict) and set(obj)=={'results'} and len(rows)==2 and all(isinstance(r,dict) and set(r)=={'caseId','mentionId','selectedQuote'} and all(isinstance(v,str) and v for v in r.values()) for r in rows)
   idcheck={'missing':[k for k in expectedIds if k not in ids],'duplicates':[k for k in expectedIds if ids.count(k)>1],'unexpected':[k for k in ids if k not in expectedIds],'exactlyTwo':len(rows)==2}
   for k in expectedIds:
    matches=[r for r in rows if isinstance(r,dict) and r.get('caseId')==k];row=matches[0] if len(matches)==1 else {};results[k]=score(k,row,ch['notTruncated'] and schemaok and len(matches)==1 and not idcheck['unexpected'])
   idcheck['mismatchedMentions']=[k for k in expectedIds if not results[k]['mentionIdMatches']];idscores[name]=idcheck
 out={'method':method,'wallSeconds':max(ends)-min(starts),'cases':results,'passCount':sum(v['pass'] for v in results.values()),'completionChecks':checks,'caseIdChecks':idscores};save(d/'evaluation.json',out);print(label,method,round(out['wallSeconds'],3),'seconds',out['passCount'],'/4',flush=True);return out
for m in ['A','B']:runset('warmup',m)
allsets=[]
for n,seq in enumerate([['A','B'],['B','A'],['A','B']],1):
 for m in seq:allsets.append(runset('set-'+str(n),m))
summary={}
for m in ['A','B']:
 rows=[r for r in allsets if r['method']==m];times=[r['wallSeconds'] for r in rows];summary[m]={'passCount':sum(r['passCount'] for r in rows),'totalCases':12,'setSeconds':times,'medianSeconds':statistics.median(times),'rangeSeconds':max(times)-min(times)}
gain=summary['A']['medianSeconds']-summary['B']['medianSeconds'];spread=max(summary[m]['rangeSeconds'] for m in ['A','B']);summary.update(medianSavingSeconds=gain,medianSavingPercent=100*gain/summary['A']['medianSeconds'],maxWithinMethodRangeSeconds=spread,batchAdoptionCandidate=all(summary[m]['passCount']==12 for m in ['A','B']) and gain>spread)
save(O/'summary.json',summary);baseline=read(O/'baseline.json');save(O/'preservation.json',{'headUnchanged':baseline['head']==subprocess.check_output(['git','rev-parse','HEAD']).decode(),'trackedDiffUnchanged':baseline['diffSha256']==hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'previousEvidenceUnchanged':all(sha(pathlib.Path(p))==h for p,h in baseline['evidenceHashes'].items())});print(json.dumps(summary,ensure_ascii=False),flush=True)
'''
(O/'benchmark.py').write_text(prefix+functions+body);print('送信前検証OK。Aは保存済み単件リクエスト、Bはケース分割・件数指定だけ変更。')
