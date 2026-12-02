from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==4
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
gold=read('expected.PRIVATE.json');req=read('requests.json')
lines=['それから：同一文型での名詞×動詞2×2診断','名詞=財布/書類、動詞=拾った/受け取った。主節「翌日に届けた」と対比側「それまでに見つけた」を固定。','各ケースとも時間表現を含む候補1位を期待値とし、候補2位は時間表現だけを除いた連続範囲。','指示・Schema・ID・モデル・生成設定固定。名詞/動詞と派生位置のみ変更しコードポイント照合。','Ollama0.40.18 / qwen3.5:9b、digest一致、temperature0、seed42、num_predict512、think=false、stream=false。','一時ポート11435、並列数2/context32768。各条件1回、計4回直列。ウォームアップ・追加試行なし。速度評価ではない。','期待値は採点専用。全入力と期待値は送信前固定。']
for r in rows:
 name=r['variant'];assert read(name+'/completion.json')['complete'];assert read(name+'/request.json')==req[name]
 lines.extend(['',name+': '+json.loads(req[name]['messages'][1]['content'])['quote'],'期待 '+str(gold[name]),'実際 '+str(r.get('selection'))+' 合否='+str(r['pass'])])
lines.extend(['','各セル1回の選択結果であり、名詞/動詞の一般的な効果や因果・反復再現性は未確認。','前回Zとは対比側と主節動詞が異なるため、前回Zの再現性試験ではない。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
