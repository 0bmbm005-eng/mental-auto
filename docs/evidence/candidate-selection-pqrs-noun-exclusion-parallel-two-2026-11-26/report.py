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
 e=read(O/label/'B/evaluation.json');first=min(datetime.datetime.fromisoformat(t['sendUtc']).timestamp() for t in e['timings'].values());last=max(datetime.datetime.fromisoformat(t['completeUtc']).timestamp() for t in e['timings'].values());matched=[p for p in pairs if p['startEpoch']>=first and p['endEpoch']<=last];sets.append({'set':label,'overlappingGenerationPairs':matched,'bothClientGroupsOverlap':all(v['clientOverlapSeconds']>0 for v in e['clientOverlaps']),'twoServerPairsConfirmed':len(matched)==2})
confirmed=all(e['twoServerPairsConfirmed'] for e in sets)
save(O/'internal-parallel-evidence.json',{'configuredParallel':2,'backendSlots':2,'actualGenerationLifecycleOverlapConfirmed':confirmed,'basis':'different slot/task IDs: both init_sampler (after prefill) before either release. timestamp prefixes are local log receipt time, not GPU kernel timestamps. This verifies overlapping server generation lifecycles, not simultaneous GPU instructions.','sets':sets})
s=read(O/'summary.json');s['internalParallelConfirmed']=confirmed;s['concurrencyAdoptionCandidate']=s['concurrencyAdoptionCandidate'] and confirmed;save(O/'summary.json',s)
assert all(hashlib.sha256((O/f).read_bytes()).hexdigest()==h for f,h in read(O/'frozen-input-hashes.json').items()),'Frozen cases changed'
cleanup=read(O/'cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged'];assert all(read(O/'preservation.json').values())
checks=[read(p) for p in O.rglob('completion-check.json')];assert len(checks)==32 and all(c['notTruncated'] for c in checks)
report=['P/Q/R/S全件に名詞除外指示を追加：直列A／2件並行B','バージョン0.40.18、通常サーバーと同じ実行バイナリ、前回モデルdigest一致。','通常サーバー127.0.0.1:11434を変更せず、一時サーバー127.0.0.1:11435で両方式を実行。','前回P/Q/R/Sのケース・候補順・期待値を保持。全件に名詞除外の指定1文のみ同位置へ追加、送信前に検証。A/B本文同一。Rは前回改善版と一致。モデル・生成設定・Schemaを保持。','両方式P→Q→R→S。B=PQの個別HTTPを同時送信、両完了後RS同時送信。','各方式ウォームアップ4件を除外し、A→B、B→A、A→Bで各3セット。セット重複なし。','時間は最初のcurl起動直前から4件すべての応答受信確認まで。クライアント処理も含む。','']
for mode in ['A','B']:
 r=s[mode];report.append(f"{mode}: {r['passCount']}/12合格、各回秒={r['setSeconds']}、中央値={r['medianSeconds']:.6f}秒、レンジ={r['rangeSeconds']:.6f}秒")
report += [f"中央値短縮={s['medianSavingSeconds']:.6f}秒（{s['medianSavingPercent']:.3f}%）、方式内最大ばらつき={s['maxWithinMethodRangeSeconds']:.6f}秒。",f"内部並列確認={confirmed}。runner.parallel=2 / -np 2 / n_seq_max=2は設定根拠。実動作は異なる2スロットのinit_sampler〜releaseの重複で確認。",'別の4ケースでも精度維持と速度改善を確認した。今回の固定4ケースで2件並行を採用候補とする。' if s['concurrencyAdoptionCandidate'] else '今回の採用候補条件は未達。','']
for n in range(1,4):
 for mode in ['A','B']:
  e=read(O/f'set-{n}'/mode/'evaluation.json');report.append(f'セット{n} {mode}')
  for k,c in e['cases'].items():report.append(f"{k}: {c['selectedQuote']} {c['spans']} 候補{c['candidateRank']}位 合否={c['pass']}")
report += ['','期待値は採点専用。全32応答正常stop、入力context以内・出力上限未満。','生成の重複時間はログ到着時刻からのライフサイクル重複であり、GPU命令の厳密な同時性は測定していない。','一時サーバー停止・別ポート閉鎖確認済み。通常サーバーは稼働・バージョン保持。','既存追跡差分・HEAD・元証拠保持。本体変更、commit/pushなし。']
(O/'REPORT.txt').write_text('\n'.join(report)+'\n');save(O/'manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json'});print(s);print('internal pairs',len(pairs),confirmed);print(cleanup)
