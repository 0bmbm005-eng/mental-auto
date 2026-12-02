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
 sets.append({'set':label,'overlappingGenerationPairs':matched,'fourPairsConfirmed':len(matched)==4})
confirmed=all(e['fourPairsConfirmed'] for e in sets)
save(O/'internal-parallel-evidence.json',{'configuredParallel':2,'actualGenerationLifecycleOverlapConfirmed':confirmed,'basis':'Distinct slot/task IDs: init sampler to stop processing intervals overlap; local log receipt timestamps, not GPU instruction timing.','sets':sets})
s=read(O/'summary.json');s['internalParallelConfirmed']=confirmed;s['adoptionCandidate']=s['A']['passCount']==24 and s['B']['passCount']==24 and s['saving']>s['maxRange'] and confirmed;save(O/'summary.json',s)
cleanup=read(O/'cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
checks=[read(p) for p in O.rglob('completion.json')];assert len(checks)==64 and all(c['complete'] for c in checks)
report=['開発用固定8ケース回帰確認（各方式3セット、ウォームアップ除外）', '順序: L, M, 花瓶V, I, P, Q, R, S。単件リクエスト。A直列、B2件ずつ並行。', '測定順 A→B、B→A、A→B。保存本文一致・コードポイント期待範囲を送信前確認。', 'Ollama 0.40.18 / qwen3.5:9b、モデルdigest一致。並列数2、context32768、一時ポート11435。', '新しいdist/candidate-selection.jsのselectCandidatesを呼び出した。期待値は採点専用。', '時間は最初のfetch呼出直前から最後の応答本文受信まで。内部並列ログは生成ライフサイクルの重なり。', '']
for m in ['A','B']:report.append(f"{m}: {s[m]['passCount']}/24、各セット秒 {s[m]['times']}、中央値 {s[m]['median']:.6f}")
report.extend([f"中央値短縮 {s['saving']:.6f}秒 ({s['savingPercent']:.2f}%)、方式内最大レンジ {s['maxRange']:.6f}秒", f"内部並列確認: {confirmed}、採用候補条件: {s['adoptionCandidate']}", '通常CLI未接続、候補生成・自由抽出・未知入力の品質は未検証。', '一時サーバー停止済み。通常設定変更・commit・pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(report)+'\n');print('\n'.join(report))
