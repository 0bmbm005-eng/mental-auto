import pathlib,json
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('candidate-selection-batch-two-2026-11-26')
(O/'requests').mkdir();hashes={}
import hashlib
for k in ['L','M','V','I']:
 data=(P/'requests'/f'A-{k}.json').read_bytes()
 for mode in ['A','B']:(O/'requests'/f'{mode}-{k}.json').write_bytes(data)
 assert (O/'requests'/f'A-{k}.json').read_bytes()==(O/'requests'/f'B-{k}.json').read_bytes()==data
 hashes[k]=hashlib.sha256(data).hexdigest()
(O/'request-verification.json').write_text(json.dumps({'identicalBytesForBothMethods':True,'sourceRequests':'candidate-selection-batch-two-2026-11-26/requests/A-*.json','sha256ByCase':hashes},indent=2)+'\n');(O/'expected.PRIVATE.json').write_bytes((P/'expected.PRIVATE.json').read_bytes())
old=(P/'benchmark.py').read_text();score=old[old.index('def score('):old.index('def runset(')]
prefix='''import json,pathlib,hashlib,subprocess,time,statistics,datetime,re
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('candidate-selection-batch-two-2026-11-26')
def read(p):return json.loads(p.read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
order=['L','M','V','I'];reqs={k:read(O/'requests'/f'A-{k}.json') for k in order};inputs={k:json.loads(reqs[k]['messages'][1]['content']) for k in order};gold=read(O/'expected.PRIVATE.json')
assert not (O/'warmup').exists(),'No reruns'
if not (O/'baseline.json').exists():save(O/'baseline.json',{'head':subprocess.check_output(['git','rev-parse','HEAD']).decode(),'diffSha256':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'evidenceHashes':{str(p):sha(p) for p in P.rglob('*') if p.is_file()}})
def server_snapshot(label):
 r=subprocess.run(['curl','-sS','--max-time','15','http://127.0.0.1:11434/api/ps'],capture_output=True);assert r.returncode==0,r.stderr;(O/f'model-runtime-{label}.raw.json').write_bytes(r.stdout)
 models=json.loads(r.stdout)['models'];model=next(m for m in models if m['name']==reqs['I']['model'])
 settings={}
 for name in ['OLLAMA_NUM_PARALLEL','OLLAMA_MAX_LOADED_MODELS','OLLAMA_CONTEXT_LENGTH','OLLAMA_FLASH_ATTENTION','OLLAMA_KV_CACHE_TYPE']:
  r=subprocess.run(['launchctl','getenv',name],capture_output=True,text=True);settings[name]=r.stdout.strip() or '(launchctl未設定)'
 log=pathlib.Path.home()/'.ollama/logs/server.log'
 if log.exists():
  # Capture only parallel/context scheduler evidence, not environment dumps or prompts.
  lines=[l for l in log.read_text(errors='replace').splitlines()[-5000:] if re.search(r'n_seq_max|n_ctx_per_seq|parallel|--ctx-size',l,re.I) and 'env=' not in l and len(l)<2000]
  (O/f'server-parallel-evidence-{label}.txt').write_text('\\n'.join(lines[-60:])+'\\n')
 save(O/f'server-settings-{label}.json',{'launchctlSelectedSettings':settings,'note':'設定変更・サーバー再起動なし。launchctl値だけでは稼働プロセスの全設定は保証できない。','model':model})
 return model
model=server_snapshot('before');expectedDigest=read(P/'model-runtime.raw.json')['models'][0]['digest'];assert model['digest']==expectedDigest;context=model['context_length']
save(O/'plan.json',{'warmup':['A','B'],'measuredOrder':[['A','B'],['B','A'],['A','B']],'A':'L→M→V→I sequential','B':'L/M distinct HTTP requests concurrent, wait both, then V/I concurrent','settings':{k:reqs['I'][k] for k in ['model','options','think','stream']},'serverConfigurationChanged':False,'timing':'perf_counter from first curl spawn to final process completion; includes client subprocess overhead, call gaps; UTC timestamps and curl trace also saved','criterion':'both12/12 and medianSavingSeconds > max(method time ranges)'})
'''
body='''
def launch(d,k,mode):
 d.mkdir(parents=True,exist_ok=True);assert not (d/'attempt.json').exists();src=O/'requests'/f'{mode}-{k}.json';(d/'request.json').write_bytes(src.read_bytes());save(d/'attempt.json',{'attempt':1,'caseId':k})
 start=time.perf_counter();stamp=utc()
 proc=subprocess.Popen(['curl','-sS','--connect-timeout','5','--max-time','180','--trace-time','--trace-ascii',str(d/'curl.trace.txt'),'-D',str(d/'headers.txt'),'-o',str(d/'response.raw.json'),'-w','%{http_code}','-H','Content-Type: application/json','--data-binary','@'+str(d/'request.json'),'http://127.0.0.1:11434/api/chat'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 return {'caseId':k,'d':d,'proc':proc,'start':start,'sendUtc':stamp}
def finish(h):
 out,err=h['proc'].communicate();end=time.perf_counter();stamp=utc();d=h['d'];(d/'stderr.txt').write_text(err);timing={'caseId':h['caseId'],'sendUtc':h['sendUtc'],'completeUtc':stamp,'sendMonotonic':h['start'],'completeMonotonic':end,'wallSeconds':end-h['start'],'curlExit':h['proc'].returncode,'httpStatus':out};save(d/'timing.json',timing)
 raw=read(d/'response.raw.json');content=raw['message']['content'];(d/'content.raw.txt').write_text(content);obj=json.loads(content);check={'normalStop':h['proc'].returncode==0 and out=='200' and raw.get('done') is True and raw.get('done_reason')=='stop','promptTokens':raw.get('prompt_eval_count'),'cachedTokens':raw.get('prompt_eval_cached_count'),'outputTokens':raw.get('eval_count'),'serverTotalDurationNs':raw.get('total_duration'),'serverCreatedAt':raw.get('created_at')};check['notTruncated']=check['normalStop'] and 0<check['promptTokens']<context and check['outputTokens']<reqs[h['caseId']]['options']['num_predict'];save(d/'completion-check.json',check)
 ev=score(h['caseId'],obj,check['notTruncated'] and isinstance(obj,dict) and set(obj)=={'mentionId','selectedQuote'});save(d/'evaluation.json',ev);return timing,ev

def runset(label,mode):
 d=O/label/mode;times={};scores={};overlaps=[]
 for group in ([[k] for k in order] if mode=='A' else [['L','M'],['V','I']]):
  handles=[launch(d/k,k,mode) for k in group]
  # Poll all active processes so completion times are observed independently.
  pending=handles[:]
  while pending:
   for h in pending[:]:
    if h['proc'].poll() is not None:
     t,e=finish(h);times[h['caseId']]=t;scores[h['caseId']]=e;pending.remove(h)
   if pending:time.sleep(0.002)
  if len(group)==2:
   a,b=[times[k] for k in group];overlaps.append({'cases':group,'clientOverlapSeconds':min(a['completeMonotonic'],b['completeMonotonic'])-max(a['sendMonotonic'],b['sendMonotonic'])})
 total=max(t['completeMonotonic'] for t in times.values())-min(t['sendMonotonic'] for t in times.values());result={'method':mode,'wallSeconds':total,'cases':scores,'timings':times,'clientOverlaps':overlaps,'passCount':sum(v['pass'] for v in scores.values())};save(d/'evaluation.json',result);print(label,mode,round(total,3),'seconds',result['passCount'],'/4',flush=True);return result
'''
end='''
for m in ['A','B']:runset('warmup',m)
allsets=[]
for n,seq in enumerate([['A','B'],['B','A'],['A','B']],1):
 for m in seq:allsets.append(runset('set-'+str(n),m))
summary={}
for m in ['A','B']:
 rows=[r for r in allsets if r['method']==m];times=[r['wallSeconds'] for r in rows];summary[m]={'passCount':sum(r['passCount'] for r in rows),'totalCases':12,'setSeconds':times,'medianSeconds':statistics.median(times),'rangeSeconds':max(times)-min(times)}
gain=summary['A']['medianSeconds']-summary['B']['medianSeconds'];spread=max(summary[m]['rangeSeconds'] for m in ['A','B']);summary.update(medianSavingSeconds=gain,medianSavingPercent=100*gain/summary['A']['medianSeconds'],maxWithinMethodRangeSeconds=spread,concurrencyAdoptionCandidate=all(summary[m]['passCount']==12 for m in ['A','B']) and gain>spread)
server_snapshot('after');save(O/'summary.json',summary);baseline=read(O/'baseline.json');save(O/'preservation.json',{'headUnchanged':baseline['head']==subprocess.check_output(['git','rev-parse','HEAD']).decode(),'trackedDiffUnchanged':baseline['diffSha256']==hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'previousEvidenceUnchanged':all(sha(pathlib.Path(p))==h for p,h in baseline['evidenceHashes'].items())});print(json.dumps(summary,ensure_ascii=False),flush=True)
'''
(O/'benchmark.py').write_text(prefix+score+body+end);print('両方式の全4リクエストは保存済み本文とバイト単位で同一。')
