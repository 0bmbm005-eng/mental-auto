from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==2
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
gold=read('expected.PRIVATE.json');requests=read('requests.json')
lines=['Xの時間表現置換比較（各1回、計2回直列）','前回の明確化文を対照とし、原文と候補の「それから」だけを「そのあと」へ置換。','両語句とも4コードポイントで、対象名詞の位置と候補の期待範囲[18,25)は同じ。','指示、候補順、ID、モデル、生成設定、Schema固定。期待値は採点専用。','Ollama0.40.18 / qwen3.5:9b、digest一致、並列設定2/context32768の一時ポート11435。','ウォームアップ・追加試行なし。速度比較ではない。']
for row in rows:
 name=row['variant'];assert read(name+'/completion.json')['complete']
 lines.extend(['',name+': '+json.loads(requests[name]['messages'][1]['content'])['quote'],f"期待 {gold[name]}",f"実際 {row.get('selection')} 合否={row['pass']}"])
a,b=rows
if a['ok'] and b['ok']:
 if not a['pass'] and b['pass']:lines.append('今回の1組では「そのあと」版で時間表現を保持できた。語句置換に伴う選択変化を観測。')
 elif a['pass']==b['pass']:lines.append('今回の1組では時間表現保持の合否に変化なし。')
 else:lines.append('今回の1組で合否に変化あり。')
lines.extend(['語句の意味・談話上の働きも変わり得るため、一般的な語彙依存や元の誤選択原因は判定保留。','固定候補の今回各1回に限る評価。指示変更の改善評価ではない。','一時サーバー停止済み。通常設定・本体変更・commit・pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
