from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==2 and {r['caseId'] for r in rows}=={'U','X'}
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
req=read('requests.json');gold=read('expected.PRIVATE.json');inputs=read('inputs.json')
lines=['U・X：係り先を明確にした対照文の固定候補選択', '前回対照版のsystem、モデルqwen3.5:9b、temperature0、seed42、num_predict512、think=false、stream=false、Schemaを維持。', 'Ollama0.40.18、モデルdigest一致。並列数2/context32768の一時サーバー11435で各1回、計2回直列。', 'ウォームアップ・追加試行なし。候補の文言と順序は元のまま。期待値は採点専用。', '原文の読み・根拠・引用範囲・変更点はREADINGS.txtに送信前固定。入力・全候補・期待値のコードポイント範囲を照合済み。','']
for r in rows:
 case=r['caseId'];g=gold[case];u=inputs[case];assert read(r['variant']+'/completion.json')['complete'];assert read(r['variant']+'/request.json')==req[r['variant']]
 lines.extend([case+' 対照文：'+u['quote'],f"期待：{g['expectedQuote']} {g['expectedSpan']} 候補{g['expectedRank']}位",f"実際：{r.get('selection')} 合否={r['pass']}", '係り先を明確にした文で時間表現を保持できた（今回1回）。' if r['pass'] else '係り先を明確にした文でも時間表現の欠落が残った（今回1回）。',''])
lines.extend(['文の曖昧さが元の誤選択の原因だったかは判定保留。対比・主語・主動作時点の追加も影響し得る。','今回の固定2ケース・各1回の選択評価に限る。一般化や反復再現性は未確認。','一時サーバー停止済み。通常設定・本体変更・commit・pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n\n'+(O/'READINGS.txt').read_text());print('\n'.join(lines))
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
