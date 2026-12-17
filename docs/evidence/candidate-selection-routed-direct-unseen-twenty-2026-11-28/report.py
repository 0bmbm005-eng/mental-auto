import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent
def load(f):return json.loads((p/f).read_text())
def save(f,x):(p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
qs=load('requests.json');fs=load('fallback-requests.json');gold=load('expected-for-run.PRIVATE.json');rows=load('results.json')
assert len(qs)==len(rows)==20 and [r['variant'] for r in rows]==list(qs)
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h,f
cleanup=load('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualVersionUnchanged'] and cleanup['usualServerAvailable']
full=json.loads((p.with_name('candidate-selection-direct-adjacency-fallback-full-2026-11-28')/'summary.json').read_text());assert full['eligibleForUnseen20'] and full['pass']==66
details=[]
for row in rows:
 k=row['variant'];inp=json.loads(qs[k]['messages'][1]['content']);g=gold[k]
 assert load(k+'/primary.request.json')==qs[k]
 assert row['requestsSent']==1+int(row['usedFallback'])
 assert inp['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
 assert inp['candidateQuotes'][g['expectedRank']-1]==g['expectedQuote']
 target=next(m for m in inp['nounMentions'] if m['mentionId']==inp['selectionTargetId'])
 if row['usedFallback']:assert load(k+'/fallback.request.json')==fs[k]
 stages=[]
 for stage in ['primary']+(['fallback'] if row['usedFallback'] else []):
  rawfile=p/k/(stage+'.response.raw.json');complete=False
  if rawfile.exists():
   try:raw=json.loads(rawfile.read_text())
   except json.JSONDecodeError:raw={}
   cf=p/k/(stage+'.completion.json');metadata=json.loads(cf.read_text()) if cf.exists() else {}
   complete=metadata.get('status')==200 and raw.get('done') is True and raw.get('done_reason')=='stop' and 0<raw.get('prompt_eval_count',0)<32768 and raw.get('eval_count',4096)<4096
  if row['ok']:assert complete,(k,stage)
  stages.append({'stage':stage,'complete':complete})
 trigger=p/k/'trigger.json'
 if trigger.exists():
  t=load(k+'/trigger.json');primary=json.loads(load(k+'/primary.response.raw.json')['message']['content']);start=inp['quote'].index(primary['selectedQuote']);end=start+len(primary['selectedQuote'])
  assert t['fallbackTriggered']==(end!=target['start']) and t['usesExpectedAnswer'] is False
  assert row['usedFallback']==t['fallbackTriggered']
 selected=row.get('selection')
 if row['ok']:
  assert selected['mentionId']==inp['selectionTargetId'] and selected['end']==target['start']
  assert inp['quote'][selected['start']:selected['end']]==selected['selectedQuote']
  assert selected['rank']==inp['candidateQuotes'].index(selected['selectedQuote'])+1
 passed=bool(row['ok'] and selected and selected['selectedQuote']==g['expectedQuote'] and [selected['start'],selected['end']]==g['expectedSpan'])
 assert row['pass']==passed
 details.append({'caseId':inp['sourceId'],'expectedQuote':g['expectedQuote'],'expectedSpan':g['expectedSpan'],'actual':selected,'pass':passed,'error':row.get('error'),'fallbackUsed':row['usedFallback'],'requestsSent':row['requestsSent'],'stages':stages})
s={'conditions':20,'pass':sum(r['pass'] for r in rows),'failed':[d['caseId'] for d in details if not d['pass']],'httpRequests':sum(r['requestsSent'] for r in rows),'fallbackCount':sum(r['usedFallback'] for r in rows),'eligibleForTiming':all(r['pass'] for r in rows),'adopted':False}
save('summary.json',s);save('verification.json',details)
lines=['新方式固定後に設計した未見20件の固定候補選択',json.dumps(s,ensure_ascii=False),'全回帰66条件の合格後のみ実行。原文・候補順・期待値は送信前に固定し、期待値は採点のみ使用。各件の直接選択1回、対象名詞位置不一致時のみ役割分類1回。結果による差替え・再送なし。','速度比較の合格前は採用しない。合成した言語パターンへの一致であり一般精度の証明ではない。']
lines += [json.dumps(d,ensure_ascii=False) for d in details]
lines += ['一時サーバー停止・通常サーバー利用可能とバージョン維持を確認。本体・通常設定変更、commit/pushなし。']
(p/'REPORT.txt').write_text('\n'.join(lines)+'\n')
save('artifact-hashes.json',{str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'})
print(json.dumps(s,ensure_ascii=False))
