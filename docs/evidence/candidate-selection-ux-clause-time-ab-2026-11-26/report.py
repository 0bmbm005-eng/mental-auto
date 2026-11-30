from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==4
requests=read('requests.json');verification=read('request-verification.json');sentence=verification['sentence']
for case in ['U','X']:
 a=requests[case+'-control'];b=json.loads(json.dumps(requests[case+'-added']));b['messages'][0]['content']=b['messages'][0]['content'].replace(sentence,'',1);assert a==b
for row in rows:
 assert read(row['variant']+'/completion.json')['complete']
 assert read(row['variant']+'/request.json')==requests[row['variant']]
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
lines=['U・X：修飾節内の時間表現を保持する1文の比較','前回保存済み単件を対照とし、systemの「候補順に意味はありません。」直前に指定1文だけ追加。','追加文：'+sentence,'入力・候補文言と順序・モデル・生成設定・Schemaは固定。期待値は採点専用。','前回と同じOllama 0.40.18 / qwen3.5:9b、digest一致。別ポート11435、並列設定2、context32768。','各ケースで対照→追加版を各1回、計4回直列。ウォームアップ・追加試行なし。速度比較ではない。','']
gold=read('expected.PRIVATE.json')
for case in ['U','X']:
 control=next(r for r in rows if r['variant']==case+'-control');added=next(r for r in rows if r['variant']==case+'-added')
 lines.append(f"{case}: 期待 {gold[case]['expectedQuote']} {gold[case]['expectedSpan']} (候補{gold[case]['expectedRank']}位)")
 for r in [control,added]:
  s=r.get('selection');lines.append(f"  {r['variant']}: {s} 合否={r['pass']}")
 if not control['pass'] and added['pass']:lines.append('このケースの今回の1組で改善を観測。')
 elif control['pass']:lines.append('対照で過去の誤選択が再現せず、指示追加の効果は判定保留。')
 else:lines.append('追加版でも不合格。今回の1組では改善を確認できず。')
lines.extend(['','今回の評価は固定候補からの選択に限る。未見入力全般の精度・再現性は未確認。','一時サーバー停止済み、通常設定変更なし。本体変更・commit・pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
