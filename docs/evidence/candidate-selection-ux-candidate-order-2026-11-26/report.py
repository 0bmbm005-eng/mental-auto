from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==4
req=read('requests.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
lines=['U・X：固定候補の指定順／逆順診断','元の指示（前回効果がなかった修飾節の追加文は不使用）。候補順だけを変更。','入力・候補文言・モデル・生成設定・Schema固定。Ollama0.40.18 / qwen3.5:9b、digest一致。','一時ポート11435、並列設定2、context32768。全4回直列。ウォームアップ・追加試行なし。','期待値は採点専用。速度比較ではない。']
for case in ['U','X']:
 lines.append(f"\n{case}: 期待 {gold[case]['expectedQuote']} {gold[case]['expectedSpan']}")
 for row in [r for r in rows if r['caseId']==case]:
  assert read(row['variant']+'/completion.json')['complete']
  lines.append(f"{row['variant']}: {row.get('selection')} 合否={row['pass']}")
 a,b=[r for r in rows if r['caseId']==case]
 if a['ok'] and b['ok']:
  same=a['selection']['selectedQuote']==b['selection']['selectedQuote']
  lines.append('両順で同じ引用を選択。今回の1組では候補順による選択変化を観測せず。' if same else '今回の1組で候補順に伴う選択変化を観測。候補順への一般的な依存は未確定。')
lines.extend(['','一時サーバー停止済み。通常設定・本体変更・commit・pushなし。','各条件1回の固定候補診断であり、一般化や因果機序を確定しない。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
