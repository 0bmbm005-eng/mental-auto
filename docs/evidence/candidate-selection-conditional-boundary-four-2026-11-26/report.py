from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==4
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
gold=read('expected.PRIVATE.json');requests=read('requests.json')
lines=['条件付き指示の新規4ケース確認','E1絵文字/主節つなぎ除外、E2でなく/拾得時点、E3対比なし/予定時点、E4形容修飾/名詞除外。','原文・候補順・期待値を送信前固定し、Unicodeコードポイント範囲を照合。期待値は採点専用。','条件付きsystem、Schema、モデル、生成設定は保存済みの版と同一。','Ollama0.40.18/qwen3.5:9b、digest一致。temperature0/seed42/num_predict512/think=false/stream=false。','一時ポート11435、並列設定2/context32768。各1回計4回直列、ウォームアップ・追加試行なし。速度評価ではない。']
for r in rows:
 n=r['variant'];assert read(n+'/completion.json')['complete'];assert read(n+'/request.json')==requests[n]
 lines.extend(['\n'+n+': '+json.loads(requests[n]['messages'][1]['content'])['quote'],'期待 '+str(gold[n]),'実際 '+str(r.get('selection'))+' 合否='+str(r['pass'])])
passed=sum(r['pass'] for r in rows);lines.extend(['',f'合格 {passed}/4','今回の各1回の固定候補選択に限る。自由抽出・候補生成・未知入力全般・反復再現性は未検証。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(dict(passCount=passed,total=4,failed=[r['variant'] for r in rows if not r['pass']]),indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
