import pathlib,json,hashlib,statistics,re,datetime,itertools
p=pathlib.Path(__file__).resolve().parent
def read(f):return json.loads((p/f).read_text())
def save(f,x):(p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def epoch(s):return datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
def content(d,stage):return json.loads(read(d+'/'+stage+'.response.raw.json')['message']['content'])
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h,f
plan=read('planned-runs.json');qs=read('requests.json');fs=read('fallback-requests.json');gold=read('expected.PRIVATE.json');chains=read('chains.json')
runs=read('results.json') if (p/'results.json').exists() else []
expectedOrder=['warmup-'+r['method'] for r in plan['warmups']]+[r['key'] for r in plan['measuredRuns']]
assert [r['runKey'] for r in runs]==expectedOrder[:len(runs)]
if len(runs)!=len(expectedOrder):
 s={'allPlannedRunsComplete':False,'completedRuns':[r['runKey'] for r in runs],'unrunOrPartial':expectedOrder[len(runs):],'partialArtifacts':[str(f.relative_to(p)) for f in p.glob('*/partial-evaluation.json')],'adoptionCandidate':False}
 save('summary.json',s);(p/'REPORT.txt').write_text('測定は未完了。未実行や部分結果を成功に数えない。再送なし。生応答と部分採点を保持。\n'+json.dumps(s,ensure_ascii=False,indent=2)+'\n');print(json.dumps(s,ensure_ascii=False));raise SystemExit(0)
wireHashes=read('request-wire-hashes.json');checks=[];previousRunEnd=None;allStages=[]
for run in runs:
 assert len(run['cases'])==20 and [r['key'] for r in run['cases']]==plan['caseKeys']
 stages=[]
 for index,row in enumerate(run['cases']):
  k=row['key'];d=run['runKey']+'/'+k;inp=json.loads(qs[k]['messages'][1]['content']);target=next(m for m in inp['nounMentions'] if m['mentionId']==inp['selectionTargetId']);g=gold[k]
  assert read(d+'/evaluation.json')==row and row['caseId']==inp['sourceId'] and row['position']==index+1
  assert row['requestsSent']==len(row['stages'])==1+int(row['usedFallback'])
  assert [s['stage'] for s in row['stages']]==['primary']+(['fallback'] if row['usedFallback'] else [])
  for meta in row['stages']:
   stage=meta['stage'];expectedBody=qs[k] if stage=='primary' else fs[k];rawWire=(p/d/(stage+'.request.json')).read_bytes()
   assert json.loads(rawWire)==expectedBody and hashlib.sha256(rawWire).hexdigest()==wireHashes[k][stage]==meta['wireSha256']
   assert read(d+'/'+stage+'.completion.json')==meta and meta['responseReceived']
   try:raw=read(d+'/'+stage+'.response.raw.json')
   except json.JSONDecodeError:raw={}
   complete=isinstance(raw,dict) and 200<=meta['status']<300 and raw.get('done') is True and raw.get('done_reason')=='stop' and 0<raw.get('prompt_eval_count',0)<32768 and isinstance(raw.get('eval_count'),int) and raw['eval_count']<4096
   assert meta['complete']==complete
   if row['ok']:assert complete and raw['model']==expectedBody['model']
   assert meta['sendMonotonicMs']<=meta['receiveMonotonicMs']<=meta['settledMonotonicMs']
  for first,second in zip(row['stages'],row['stages'][1:]):assert first['settledMonotonicMs']<=second['sendMonotonicMs']
  if row['ok']:
   primary=content(d,'primary');assert set(primary)=={'mentionId','selectedQuote'} and primary['mentionId']==inp['selectionTargetId'] and primary['selectedQuote'] in inp['candidateQuotes']
   quote=primary['selectedQuote'];end=inp['quote'].index(quote)+len(quote);trigger=read(d+'/trigger.json')
   assert trigger['fallbackTriggered']==row['usedFallback']==(end!=target['start']) and trigger['usesExpectedAnswer'] is False
   if row['usedFallback']:
    role=content(d,'fallback');chain=chains[k[:-6]];assert set(role)=={'mentionId','prefixRoles'} and role['mentionId']==inp['selectionTargetId'] and len(role['prefixRoles'])==len(chain)-1
    assert all(set(r)=={'pairIndex','role'} and type(r['pairIndex']) is int and r['role'] in ['modifier','main','connector'] for r in role['prefixRoles'])
    roles={r['pairIndex']:r['role'] for r in role['prefixRoles']};assert sorted(roles)==list(range(1,len(chain)))
    chosen=next((i for i in range(len(chain)-1) if roles[i+1]=='modifier'),len(chain)-1);quote=chain[chosen]
   start=inp['quote'].index(quote);derived={'mentionId':inp['selectionTargetId'],'selectedQuote':quote,'start':start,'end':start+len(quote),'rank':inp['candidateQuotes'].index(quote)+1}
   assert row['selection']==derived and derived['end']==target['start']
  selected=row.get('selection');assert row['pass']==bool(row['ok'] and selected and selected['selectedQuote']==g['expectedQuote'] and [selected['start'],selected['end']]==g['expectedSpan'])
  assert inp['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
  stages.extend(row['stages']);checks.append({'run':run['runKey'],'caseId':row['caseId'],'pass':row['pass'],'selection':selected,'error':row['error'],'fallbackUsed':row['usedFallback'],'verified':True})
 first=min(s['sendMonotonicMs'] for s in stages);last=max(s['receiveMonotonicMs'] for s in stages)
 assert run['firstSendMonotonicMs']==first and run['lastReceiveMonotonicMs']==last and abs(run['wallSeconds']-(last-first)/1000)<1e-8
 assert run['pass']==sum(r['pass'] for r in run['cases']) and run['httpRequests']==len(stages)
 if previousRunEnd is not None:assert previousRunEnd<=first
 previousRunEnd=max(s['settledMonotonicMs'] for s in stages)
 previousGroupEnd=None
 for i,group in enumerate(run['groups']):
  keys=plan['caseKeys'][i*run['concurrency']:(i+1)*run['concurrency']];assert group['caseKeys']==keys
  members=[r for r in run['cases'] if r['key'] in keys];requests=[s for r in members for s in r['stages']]
  begin=min(s['sendMonotonicMs'] for s in requests)
  lastReceive=max(s['receiveMonotonicMs'] for s in requests)
  assert group['beginUtc']==next(s['sendUtc'] for s in requests if s['sendMonotonicMs']==begin)
  assert group['completeUtc']==next(s['receiveUtc'] for s in requests if s['receiveMonotonicMs']==lastReceive)
  assert group['allResponsesReceived'] is True
  if previousGroupEnd is not None:assert previousGroupEnd<=begin
  previousGroupEnd=max(s['settledMonotonicMs'] for s in requests)
  if run['method']=='B':
   primaries=[r['stages'][0] for r in members];overlap=(min(s['receiveMonotonicMs'] for s in primaries)-max(s['sendMonotonicMs'] for s in primaries))/1000
   assert abs(group['clientPrimaryOverlapSeconds']-overlap)<1e-8
 assert len(run['groups'])==20//run['concurrency']
 allStages.extend(stages)
# Conservative generation activity intervals: first through last positive n_gen observation.
tasks={};log=(p/'temporary-server.timestamped.log').read_text()
for lineNumber,line in enumerate(log.splitlines(),1):
 m=re.search(r'^(\S+).*slot print_timing: id\s+(\d+)\s*\| task\s+(\d+)\s*\| n_gen\s*=\s*(\d+)',line)
 if not m or int(m[4])<=0:continue
 key=(int(m[2]),int(m[3]));t=epoch(m[1]);task=tasks.setdefault(key,{'slot':key[0],'task':key[1],'firstEpoch':t,'firstLine':lineNumber});task.update(lastEpoch=t,lastLine=lineNumber)
parallel=[]
for run in runs:
 if run['method']!='B':continue
 for i,group in enumerate(run['groups'],1):
  begin=epoch(group['beginUtc']);end=epoch(group['completeUtc']);candidates=[t for t in tasks.values() if begin<=t['firstEpoch']<t['lastEpoch']<=end];proof=[]
  for a,z in itertools.combinations(candidates,2):
   overlap=min(a['lastEpoch'],z['lastEpoch'])-max(a['firstEpoch'],z['firstEpoch'])
   if a['slot']!=z['slot'] and overlap>0.01:proof.append({'slots':[a['slot'],z['slot']],'tasks':[a['task'],z['task']],'observedActivityOverlapSeconds':overlap,'evidenceLines':[[a['firstLine'],a['lastLine']],[z['firstLine'],z['lastLine']]]})
  parallel.append({'run':run['runKey'],'warmup':run['warmup'],'group':i,'caseKeys':group['caseKeys'],'clientOverlapSeconds':group['clientPrimaryOverlapSeconds'],'internallyConfirmed':bool(proof),'proof':proof})
measured=[r for r in runs if not r['warmup']];s={'allPlannedRunsComplete':True,'casesPerSet':20,'measuredSetsPerMethod':3,'adopted':False}
for method in ['A','B']:
 rs=[r for r in measured if r['method']==method];assert len(rs)==3
 times=[r['wallSeconds'] for r in rs];s[method]={'pass':sum(r['pass'] for r in rs),'total':60,'setSeconds':times,'medianSeconds':statistics.median(times),'rangeSeconds':max(times)-min(times)}
s['medianSavingSeconds']=s['A']['medianSeconds']-s['B']['medianSeconds'];s['medianSavingPercent']=s['medianSavingSeconds']/s['A']['medianSeconds']*100;s['maxWithinMethodRangeSeconds']=max(s[m]['rangeSeconds'] for m in ['A','B'])
observed=[x for x in parallel if not x['warmup']];s['internalParallelConfirmed']=len(observed)==30 and all(x['internallyConfirmed'] for x in observed);s['clientParallelConfirmed']=all(x['clientOverlapSeconds']>0 for x in observed)
chatCount=len(re.findall(r'\[GIN\].*\bPOST\s+"/api/chat"',log));assert chatCount==len(allStages)
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged'] and cleanup['normalServerSettingsModified'] is False
assert read('version-model-preflight.json')['sameVersion'] and read('version-model-preflight.json')['sameModelDigest']
s['warmups']=[{'run':r['runKey'],'pass':r['pass'],'total':20,'excludedFromMeasuredTotals':True} for r in runs if r['warmup']]
s['measurementCriterionMet']=all(s[m]['pass']==60 for m in ['A','B']) and s['medianSavingSeconds']>s['maxWithinMethodRangeSeconds'] and s['internalParallelConfirmed'] and s['clientParallelConfirmed']
s['adoptionCandidate']=s['measurementCriterionMet'] and all(r['pass']==20 for r in runs if r['warmup']);s['httpRequestsIncludingWarmups']=len(allStages)
save('summary.json',s);save('verification.json',checks);save('internal-parallel-evidence.json',{'configuredParallel':2,'basis':'Different slot/task IDs have overlapping positive generated-token progress intervals. Times are local log receipt times, not GPU kernel timestamps.','groups':parallel})
lines=['固定した未見20ケース：直列Aと2件並行B',json.dumps(s,ensure_ascii=False,indent=2),'両方式に同一wire本文・同一選択処理を使用。全20件を各方式1回ウォームアップし集計外。測定順A1/B1/B2/A2/A3/B3、セットと組のbarrierを保存時刻から検証。期待値は採点専用。','生成の重複は異なるスロットのトークン進捗ログから確認。ログで確認できない組は内部並列未確認とする。','今回の固定20ケースで2件並行を採用候補とする。' if s['adoptionCandidate'] else '採用候補条件は未達。ウォームアップの不合格も別記する。','一時サーバー停止、通常設定維持。本体変更・commit/pushなし。']
lines += [json.dumps(x,ensure_ascii=False) for x in checks]
(p/'REPORT.txt').write_text('\n'.join(lines)+'\n')
save('artifact-hashes.json',{str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'})
print(json.dumps(s,ensure_ascii=False))
