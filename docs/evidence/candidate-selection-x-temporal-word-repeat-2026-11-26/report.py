from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==6
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
requests=read('requests.json');summary={}
lines=['Xの時間表現置換：保存済み2版の各3回比較','順序：それから→そのあと、そのあと→それから、それから→そのあと。計6回直列。','前回保存済みリクエスト・採点基準をそのまま使用。原文と候補中の時間表現以外は同一。','同じOllama0.40.18/qwen3.5:9b、digest一致。temperature0、seed42、num_predict512、think=false、stream=false。','前回と同じ一時サーバー11435、並列設定2/context32768。ウォームアップ・追加試行なし。','速度比較ではない。期待値は採点専用。']
for variant in requests:
 selected=[r for r in rows if r['variant']==variant];assert len(selected)==3
 for r in selected:
  assert read(r['folder']+'/request.json')==requests[variant]
  assert read(r['folder']+'/completion.json')['complete']
 summary[variant]={'passCount':sum(r['pass'] for r in selected),'selections':[r.get('selection') for r in selected]}
 lines.append(f"\n{variant}: {summary[variant]['passCount']}/3")
 for r in selected:lines.append(f"set-{r['set']}: {r.get('selection')} 合否={r['pass']}")
reproduced=summary['X-original']['passCount']==0 and summary['X-after']['passCount']==3
lines.extend(['',f'前回の「それから不合格・そのあと合格」が全3組で再現: {reproduced}','固定seedの反復であり、独立な乱数条件や別文への一般化を確認したものではない。','語句の意味・談話機能の違いもあり、一般的な語彙依存・元の曖昧さの因果は判定保留。','一時サーバー停止済み。通常設定・本体変更・commit・pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
