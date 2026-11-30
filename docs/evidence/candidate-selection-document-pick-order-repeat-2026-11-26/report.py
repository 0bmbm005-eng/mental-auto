from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==6
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
requests=read('requests.json');summary={}
lines=['書類・拾った：候補順差の各3回再確認','原文：私は、それまでに見つけた書類ではなく、それから拾った書類を翌日に届けた。','期待：それから拾った [19,26)。指定順では1位、逆順では2位。期待値は採点専用。','前回保存済み2版をそのまま使用。差はcandidateQuotes配列順だけ。','順序：指定順→逆順、逆順→指定順、指定順→逆順。計6回直列。ウォームアップ・追加試行なし。速度比較ではない。','Ollama0.40.18 / qwen3.5:9b、digest一致、temperature0、seed42、num_predict512、think=false、stream=false。','同条件の一時ポート11435、並列設定2/context32768。']
for variant in requests:
 selected=[r for r in rows if r['variant']==variant];assert len(selected)==3
 for r in selected:
  assert read(r['folder']+'/request.json')==requests[variant]
  assert read(r['folder']+'/completion.json')['complete']
 summary[variant]={'passCount':sum(r['pass'] for r in selected),'selections':[r.get('selection') for r in selected]}
 lines.append(f"\n{variant}: {summary[variant]['passCount']}/3")
 for r in selected:lines.append(f"set-{r['set']}: {r.get('selection')} 合否={r['pass']}")
reproduced=summary['Y-document-pick-specified']['passCount']==0 and summary['Y-document-pick-reversed']['passCount']==3
lines.extend(['',f'前回の指定順不合格・逆順合格が全3組で再現: {reproduced}','固定seed・同一設定での反復。独立乱数条件、別文、一般的候補順依存や原因への一般化は未確認。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
