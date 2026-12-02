# coding: utf-8
from pathlib import Path
import json,hashlib,statistics,re
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
sets=read('results.json');assert len(sets)==8
requests=read('requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
summary={'methods':{},'warmupPass':sum(e['pass'] for s in sets if s['warmup'] for e in s['evaluation']),'failed':[],'clientOverlap':True,'internalParallel':'未確認'}
lines=['候補順統一版O1-O4の直列/2件並行反復比較','同一保存リクエスト。両方式1セットずつウォームアップ後、A→B、B→A、A→B。各3セット。セット間重なりなし。','A=O1→O2→O3→O4。B=O1/O2同時、両方完了後O3/O4同時。期待値は採点専用。','Ollama0.40.18/qwen3.5:9b、同一digest・設定・Schema、一時サーバー並列設定2。設定と動作確認を分離。']
for s in sets:
 assert [e['caseId'] for e in s['evaluation']]==list(requests)
 for e in s['evaluation']:
  cid=e['caseId'];assert read(s['label']+'/'+cid+'.request.json')==requests[cid];g=gold[cid]
  assert e['pass']==(e['ok'] and e['selection']['selectedQuote']==g['expectedQuote'] and [e['selection']['start'],e['selection']['end']]==g['expectedSpan'])
  raw=read(s['label']+'/'+cid+'.response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and raw['eval_count']<512
  if not e['pass']:summary['failed'].append(s['label']+'/'+cid)
 if s['method']=='B':summary['clientOverlap'] &= all(v['overlap'] for v in s['overlaps'])
 lines.append(s['label']+' '+str(s['durationSeconds'])+'秒 '+str(sum(e['pass'] for e in s['evaluation']))+'/4 '+str(s['evaluation']))
for method in ['A','B']:
 rows=[s for s in sets if s['method']==method and not s['warmup']];times=[s['durationSeconds'] for s in rows];summary['methods'][method]={'pass':sum(e['pass'] for s in rows for e in s['evaluation']),'total':12,'seconds':times,'medianSeconds':statistics.median(times),'rangeSeconds':max(times)-min(times)}
a=summary['methods']['A'];b=summary['methods']['B'];summary['medianReductionSeconds']=a['medianSeconds']-b['medianSeconds'];summary['reductionPercent']=100*summary['medianReductionSeconds']/a['medianSeconds'];summary['maxWithinMethodRangeSeconds']=max(a['rangeSeconds'],b['rangeSeconds']);summary['accuracyPreservedInMeasuredSets']=a['pass']==12 and b['pass']==12
active={};overlaps=[]
for number,line in enumerate((O/'temporary-server.raw.log').read_text().splitlines(),1):
 m=re.search(r'launch_slot_: id\s+(\d+) \| task (\d+) \| processing task',line)
 if m:
  slot,task=m.groups()
  for other,(otherTask,startLine) in active.items():
   if other!=slot:overlaps.append({'slot':slot,'task':task,'startLine':number,'otherSlot':other,'otherTask':otherTask,'otherStartLine':startLine})
  active[slot]=(task,number)
 m=re.search(r'release: id\s+(\d+) \| task (\d+) \| stop processing',line)
 if m:active.pop(m.group(1),None)
(O/'slot-overlap-evidence.json').write_text(json.dumps(overlaps,indent=2)+'\n')
summary['slotProcessingOverlapConfirmed']=bool(overlaps)
summary['internalParallel']='異なる2スロットの処理区間重複をログで確認。トークン生成区間の重複は未確認。' if overlaps else '未確認'
lines.append(summary['internalParallel'])
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'内部並列は設定2とクライアント重なりのみから断定しない。ログの生成区間が確認できなければ未確認。速度の一般化や本体採用なし。今回の固定4ケース反復に限定。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))
