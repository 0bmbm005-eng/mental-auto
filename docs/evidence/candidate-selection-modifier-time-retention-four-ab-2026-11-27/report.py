from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');assert len(rows)==8
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualVersionUnchanged']
req=read('requests.json');gold=read('expected.PRIVATE.json')
lines=['修飾動作の時間表現保持ルール：固定4ケース比較','対照は前回の2例追加版。比較版はDESIGN.txtの1文だけを追加。','モデル・設定・Schema・原文・候補と順序固定。各1回、計8回直列。期待値は採点専用。']
counts={v:0 for v in ['control','retention']}
for r in rows:
 name=r['variant'];assert read(name+'/completion.json')['complete'];assert read(name+'/request.json')==req[name]
 counts[name.split('-')[1]]+=int(r['pass'])
 lines.append(name+' 期待='+str(gold[name])+' 実際='+str(r.get('selection'))+' 合否='+str(r['pass']))
lines.extend(['対照 '+str(counts['control'])+'/4、比較 '+str(counts['retention'])+'/4。','各1回の限定結果。失敗の原因・一般化は判定保留。全件合格でも本体へ採用しない。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n')
(O/'summary.json').write_text(json.dumps(counts,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
print('\n'.join(lines))
