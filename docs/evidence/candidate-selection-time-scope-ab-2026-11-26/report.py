from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==8
req=read('requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
lines=['係り先の述語を先に判定する指示：固定4ケース比較', '静的点検で保存した提案リクエストと同一。変更はsystemの1文置換だけ。', '入力・候補と順序・モデル・生成設定・Schema固定。期待値は採点専用。', 'Ollama0.40.18 / qwen3.5:9b、モデルdigest一致。一時ポート11435、並列数2、context32768。', 'U→X→M→T、それぞれ対照→置換版を各1回、計8回直列。ウォームアップ・追加試行なし。速度評価ではない。', 'U/Xには係り先の読みの余地があり、保存した期待値への完全一致として採点する。']
for case in ['U','X','M','T']:
 lines.append(f"\n{case}: 期待 {gold[case]['expectedQuote']} {gold[case]['expectedSpan']}")
 pair=[r for r in rows if r['caseId']==case];assert len(pair)==2
 for r in pair:
  assert read(r['variant']+'/completion.json')['complete']
  assert read(r['variant']+'/request.json')==req[r['variant']]
  lines.append(f"{r['variant']}: {r.get('selection')} 合否={r['pass']}")
 a,b=pair
 if not a['pass'] and b['pass']:lines.append('今回の1組で期待値一致への改善を観測。')
 elif a['pass'] and not b['pass']:lines.append('今回の1組で期待値からの退行を観測。')
 elif a['pass'] and b['pass']:lines.append('両版合格。追加の効果は判定保留。')
 else:lines.append('両版不合格。改善を確認できず。')
lines.extend(['','固定候補選択の各1組に限る評価。一般化・反復再現性は未検証。','一時サーバー停止済み。通常設定・本体変更・commit・pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
