from pathlib import Path
import json,re,datetime,hashlib
O=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
# Slot sampler initialization follows prompt processing; release ends generation.
lines=(O/'temporary-server.timestamped.log').read_text().splitlines();tasks={}
for n,line in enumerate(lines,1):
 m=re.match(r'(\S+) (.*)',line)
 if not m:continue
 try:t=datetime.datetime.fromisoformat(m[1]).timestamp()
 except:continue
 text=m[2];z=re.search(r'id\s+(\d+)\s*\| task\s+(\d+)',text)
 if not z:continue
 key=(int(z[1]),int(z[2]));r=tasks.setdefault(key,{'slot':key[0],'task':key[1]})
 if 'processing task, is_child' in text:r.update(start=t,startLine=n)
 if 'init sampler,' in text:r.update(sampler=t,samplerLine=n)
 if 'stop processing:' in text:r.update(end=t,endLine=n,truncated='truncated = 0' not in text)
events=[r for r in tasks.values() if all(k in r for k in ['start','sampler','end'])];pairs=[]
for i,a in enumerate(events):
 for b in events[i+1:]:
  overlap=min(a['end'],b['end'])-max(a['sampler'],b['sampler'])
  if a['slot']!=b['slot'] and overlap>0.01:pairs.append({'slots':[a['slot'],b['slot']],'tasks':[a['task'],b['task']],'generationLifecycleOverlapSeconds':overlap,'evidenceLines':[[a['samplerLine'],a['endLine']],[b['samplerLine'],b['endLine']]],'startEpoch':max(a['sampler'],b['sampler']),'endEpoch':min(a['end'],b['end'])})
sets=[]
for label in ['warmup','set-1','set-2','set-3']:
 e=read(O/label/'B/evaluation.json');ts=e['timings'];first=min(datetime.datetime.fromisoformat(t['sendUtc'].replace('Z','+00:00')).timestamp() for t in ts)
 # derive receive bounds from per-request client monotonic durations, anchored to send UTC
 last=max(datetime.datetime.fromisoformat(t['completeUtc'].replace('Z','+00:00')).timestamp() for t in ts)
 matched=[p for p in pairs if p['startEpoch']>=first and p['endEpoch']<=last]
 sets.append({'set':label,'overlappingGenerationPairs':matched,'twoPairsConfirmed':len(matched)==2})
confirmed=all(e['twoPairsConfirmed'] for e in sets)
save(O/'internal-parallel-evidence.json',{'configuredParallel':2,'actualGenerationLifecycleOverlapConfirmed':confirmed,'basis':'Distinct slot/task IDs: init sampler to stop processing intervals overlap; local log receipt timestamps, not GPU instruction timing.','sets':sets})
s=read(O/'summary.json');s['internalParallelConfirmed']=confirmed;s['adoptionCandidate']=s['A']['passCount']==12 and s['B']['passCount']==12 and s['saving']>s['maxRange'] and confirmed;save(O/'summary.json',s)
cleanup=read(O/'cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
checks=[read(p) for p in O.rglob('completion.json')];assert len(checks)==32 and all(c['complete'] for c in checks)
report=['条件付き指示の未見固定4ケース並行確認（各方式3セット、ウォームアップ除外）', '順序: N1, N2, N3, N4。単件リクエスト。A直列、B2件ずつ並行。', '測定順 A→B、B→A、A→B。両方式本文一致・コードポイント期待範囲を送信前確認。', 'Ollama 0.40.18 / qwen3.5:9b、モデルdigest一致。並列数2、context32768、一時ポート11435。', '新しいdist/candidate-selection.jsのselectCandidatesを呼び出した。期待値は採点専用。', '時間は最初のfetch呼出直前から最後の応答本文受信まで。内部並列ログは生成ライフサイクルの重なり。', '']
for m in ['A','B']:report.append(f"{m}: {s[m]['passCount']}/12、各セット秒 {s[m]['times']}、中央値 {s[m]['median']:.6f}")
report.extend([f"中央値短縮 {s['saving']:.6f}秒 ({s['savingPercent']:.2f}%)、方式内最大レンジ {s['maxRange']:.6f}秒", f"内部並列確認: {confirmed}、採用候補条件: {s['adoptionCandidate']}", '通常CLI未接続、候補生成・自由抽出・今回以外の未知入力への一般化は未検証。', '一時サーバー停止済み。通常設定変更・commit・pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(report)+'\n');print('\n'.join(report))

gold=read(O/'expected.PRIVATE.json');case_results={}
for case in gold:
 case_results[case]={}
 for mode in ['A','B']:
  rows=[next(r for r in read(O/f'set-{n}'/mode/'evaluation.json')['results'] if r['caseId']==case) for n in [1,2,3]]
  case_results[case][mode]={'passCount':sum(r['pass'] for r in rows),'rows':rows}
save(O/'case-results.json',case_results)
with (O/'REPORT.txt').open('a') as f:
 for case,methods in case_results.items():
  f.write(f"\n{case}: 期待 {gold[case]['expectedQuote']} {gold[case]['expectedSpan']}\n")
  for mode,v in methods.items():f.write(f"  {mode} {v['passCount']}/3: "+str([r.get('selection',r) for r in v['rows']])+"\n")
frozen=read(O/'frozen.json');assert all(hashlib.sha256((O/file).read_bytes()).hexdigest()==h for file,h in frozen['hashes'].items())
for label in ['warmup','set-1','set-2','set-3']:
 e=read(O/label/'B/evaluation.json');ts={r['id']:r for r in e['timings']}
 overlaps=[min(ts[a]['end'],ts[b]['end'])-max(ts[a]['start'],ts[b]['start']) for a,b in [('N1','N2'),('N3','N4')]]
 save(O/label/'B/client-overlap.json',{'overlapMilliseconds':overlaps,'confirmed':all(v>0 for v in overlaps)})
 assert all(v>0 for v in overlaps)
save(O/'manifest.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'})
