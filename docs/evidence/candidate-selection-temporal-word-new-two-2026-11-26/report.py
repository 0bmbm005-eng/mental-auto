from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==4
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
gold=read('expected.PRIVATE.json');requests=read('requests.json');summary={}
lines=['それから／そのあと：新規2ケースの固定候補比較','Y: 財布・拾った・届けた。Z: 書類・受け取った・保管した。入力・候補順・期待値は送信前固定。','各ケースの差は原文と候補のそれから→そのあとだけ。両版とも長い候補1位を採点期待値とした。','前回対照版と同じ指示、Schema、qwen3.5:9b、temperature0、seed42、num_predict512、think=false、stream=false。','Ollama0.40.18、digest一致、一時ポート11435、並列設定2/context32768。各版各1回、計4回直列。','期待値は採点専用。ウォームアップ・追加試行なし。速度評価ではない。']
for case in ['Y','Z']:
 lines.append('\nケース'+case)
 pair=[r for r in rows if r['caseId']==case];assert len(pair)==2
 for r in pair:
  name=r['variant'];assert read(name+'/completion.json')['complete'];assert read(name+'/request.json')==requests[name]
  text=json.loads(requests[name]['messages'][1]['content'])['quote'];lines.extend([name+': '+text,'期待 '+str(gold[name]),'実際 '+str(r.get('selection'))+' 合否='+str(r['pass'])])
 summary[case]={'originalPass':pair[0]['pass'],'afterPass':pair[1]['pass']}
 if not pair[0]['pass'] and pair[1]['pass']:lines.append('この新規ケースの1組でも「それから不合格・そのあと合格」を観測。')
 else:lines.append('この新規ケースの1組では、前回と同じ合否差は観測されなかった。')
lines.extend(['','対象名詞と動詞を変えた同型の限定2ケースの評価。多様な構文・一般的語彙依存・因果・反復再現性は未確認。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
