from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==14
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
requests=read('requests.json');gold=read('expected.PRIVATE.json')
lines=['対比用1文の適用を「ではなく」がある場合に限る条件付き指示：14条件の回帰確認','同一の追加文を既存L/M/V/I/P/Q/R/Sと、改善X/Y/Dの指定順・逆順へ適用。','各条件1回、計14回直列。対照再実行・ウォームアップ・追加試行なし。期待値は採点専用。','モデルqwen3.5:9b/Ollama0.40.18、digest一致。temperature0/seed42/num_predict512/think=false/stream=false、Schema固定。','一時ポート11435、並列設定2/context32768。速度・内部並列の比較ではない。']
for r in rows:
 name=r['variant'];assert read(name+'/completion.json')['complete'];assert read(name+'/request.json')==requests[name]
 lines.append(name+': '+str(r.get('selection'))+' 合否='+str(r['pass']))
passed=sum(r['pass'] for r in rows);failed=[r['variant'] for r in rows if not r['pass']]
lines.extend(['',f'合格 {passed}/14、不合格 {failed}', '成功は今回の各1回の固定候補回帰に限る。反復・並行方式・未知入力全般の品質は未確認。', '前段比較もこの回帰も、通常CLIや開発用固定リクエストの指示へ取り込みは行っていない。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(dict(passCount=passed,total=14,failed=failed),indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
