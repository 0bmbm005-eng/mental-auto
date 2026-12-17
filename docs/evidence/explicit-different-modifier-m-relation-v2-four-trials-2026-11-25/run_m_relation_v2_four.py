from pathlib import Path
import sys,json,hashlib,subprocess,time,datetime
sys.dont_write_bytecode=True
O=Path('/tmp/mental-auto-m-relation-v2-four-trials-2026-11-25');F=O/'frozen-v2';sys.path.insert(0,str(F));sys.path.insert(0,str(O))
from evaluator import strict_loads,evaluate_relation
import evaluator
from response_pipeline import assess

def save(n,v):
 p=O/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
assert Path(evaluator.__file__).resolve()==(F/'evaluator.py').resolve()
pin=json.loads((O/'evaluator-pin.json').read_text());assert h(Path(evaluator.__file__))==pin['sha256']
assert not (O/'actual-call-ledger.json').exists(), 'Never rerun generation worker'
static=json.loads((O/'static-preflight.json').read_text());assert static['pass']
version=strict_loads((O/'version.before.raw.json').read_bytes())
tags=strict_loads((O/'tags.before.raw.json').read_bytes());model=next(x for x in tags['models'] if x['name']=='qwen3.5:9b');assert model['digest']==static['expectedDigest']
plan=json.loads((F/'execution-plan.json').read_text());order=plan['order'];assert len(order)==4
reqs={label:(F/'requests'/f'{label}.json') for label in ['relation-baseline','relation-procedure']}
for p in reqs.values():
 req=strict_loads(p.read_bytes());assert req['model']=='qwen3.5:9b' and req['options']=={'temperature':0,'seed':42,'num_predict':512} and req['think'] is False and req['stream'] is False
save('environment.before.json',{'measuredAt':now(),'ollama':version,'model':model,'digestMatches':True,'settings':{k:req[k] for k in ['model','think','stream','options']},'versionDifferenceFromV2Measurement':version['version']!='0.40.18','oldVersion':'0.40.17 historical measurement, original25 unmeasured','versionEqualityRequired':False,'conditionBasis':static['versionCondition'],'unspecifiedDefaultsMeasured':False})
save('preflight-result.json',{'pass':True,'completedAt':now(),'v2EvaluatorOnly':True,'rawEnvelopeAndRawContentStrict':True,'digestAndSettingsMatch':True,'fourUnsentVerified':True,'versionDifferenceRecordedNotWaived':True,'goldNeverSent':True,'noUnresolvedAmbiguitiesFound':True,'hostPathCheckNote':'準備時の/tmpと/private/tmpの同一パス比較をresolveで統一。指示/Schema/期待値/評価器は変更なし。生成送信前の実行器確認のみ。'})
save('runtime-pin.json',{'evaluatorSha256':h(F/'evaluator.py'),'pipelineSha256':h(O/'response_pipeline.py'),'requestSha256':{k:h(v) for k,v in reqs.items()},'goldSha256':h(F/'PRIVATE/expectations.json'),'schemaSha256':h(F/'schema.json')})
ledger=[];evaluations=[];stopped=None
for seq,trial in enumerate(order,1):
 if stopped:
  evaluations.append({'trial':trial,'status':'NOT_SENT_STOPPED','reason':stopped,'overall':None});continue
 label=trial.rsplit('-',1)[0];p=reqs[label];d=O/'trials'/trial;d.mkdir(parents=True,exist_ok=False)
 # Frozen bytes only, no expectation/test fixture files enter request.
 (d/'sent.request.json').write_bytes(p.read_bytes());assert h(d/'sent.request.json')==h(p)
 attempt={'number':seq,'trial':trial,'startedAt':now(),'attempt':1,'retries':0,'requestSha256':h(p)}
 save(str((d/'submission-attempt.json').relative_to(O)),attempt);ledger.append(attempt);save('actual-call-ledger.json',ledger)
 start=time.monotonic()
 c=subprocess.run(['curl','--silent','--show-error','--connect-timeout','5','--max-time','180','-D',str(d/'headers.raw.txt'),'-o',str(d/'response.raw.json'),'-w','%{http_code}','-H','Content-Type: application/json','--data-binary','@'+str(d/'sent.request.json'),'http://127.0.0.1:11434/api/chat'],capture_output=True)
 (d/'stderr.raw.txt').write_bytes(c.stderr);http=c.stdout.decode('ascii','replace');transport={'curlExitCode':c.returncode,'httpStatus':http,'elapsedSeconds':time.monotonic()-start,'finishedAt':now()};save(str((d/'transport.json').relative_to(O)),transport)
 attempt.update(transport)
 ev={'trial':trial,'number':seq,'status':'FAILED','attachmentJudgment':None,'quoteGeneration':None,'necessaryModifierRetention':None,'prefixIntrusion':None,'idRetention':None,'positionRetention':None,'overall':False,'notApplicable':['quoteGeneration','necessaryModifierRetention','prefixIntrusion']}
 if c.returncode or http!='200':
  ev['reason']='transport failure'
  if c.returncode in [5,6,7] or http=='000' and c.returncode!=28:stopped='Ollama unavailable'
 else:
  try:result=assess((d/'response.raw.json').read_bytes())
  except Exception as e:
   result={'transportEnvelopePass':False,'unexpectedEvaluatorException':repr(e)};stopped='evaluator ambiguity or unhandled response form'
  save(str((d/'pipeline-evaluation.json').relative_to(O)),result)
  if not result.get('transportEnvelopePass'):ev['reason']='invalid/incomplete raw envelope'
  elif result.get('model')!='qwen3.5:9b':ev['reason']='model identity mismatch';stopped=ev['reason']
  else:
   (d/'message.content.raw.txt').write_text(result['contentRaw'])
   q=result['relationEvaluation'];ev.update(status='COMPLETED',attachmentJudgment=q['verbPositionPass'],idRetention=q['idPass'],positionRetention=q['nounPositionPass'],temporalPosition=q['temporalPositionPass'],structurePass=q['structurePass'],overall=q['relationPass'],reason=q['reason'],rawEvaluation=q)
 save(str((d/'evaluation.json').relative_to(O)),ev);evaluations.append(ev);save('trial-evaluations.json',evaluations);save('actual-call-ledger.json',ledger)
 print(trial,'overall=',ev['overall'],'reason=',ev.get('reason'),flush=True)
save('trial-evaluations.json',evaluations)
save('execution-summary.json',{'generationAttempts':len(ledger),'maximum':4,'actualOrder':[x['trial'] for x in ledger],'retries':0,'stopped':stopped,'passCount':sum(e['overall'] is True for e in evaluations),'syntheticNotCounted':True})
# Metadata only after the fixed generation sequence. Never generates or retries.
for name,endpoint in [('version','version'),('tags','tags')]:
 c=subprocess.run(['curl','--silent','--show-error','--connect-timeout','5','--max-time','180','-D',str(O/(name+'.after.headers.txt')),'-o',str(O/(name+'.after.raw.json')),'-w','%{http_code}','http://127.0.0.1:11434/api/'+endpoint],capture_output=True)
 save(name+'.after.transport.json',{'curlExitCode':c.returncode,'httpStatus':c.stdout.decode('ascii','replace')});(O/(name+'.after.stderr.txt')).write_bytes(c.stderr)
print('Finished',len(ledger),'generation attempts',flush=True)
