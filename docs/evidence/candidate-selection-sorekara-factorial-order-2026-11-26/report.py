from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==8
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
requests=read('requests.json');gold=read('expected.PRIVATE.json');summary={}
lines=['それから：名詞×動詞4条件の候補順比較','各条件の指定順は前回保存本文のまま。逆順はcandidateQuotesの配列順だけを反転。','指示、入力、候補文言、モデル、生成設定、Schema固定。期待値は採点専用。','Ollama0.40.18 / qwen3.5:9b、digest一致。temperature0、seed42、num_predict512、think=false、stream=false。','一時ポート11435、並列設定2/context32768。各順各1回、計8回直列。ウォームアップ・追加試行なし。速度評価ではない。']
for key in ['Y-wallet-pick','Y-wallet-receive','Y-document-pick','Y-document-receive']:
 pair=[r for r in rows if r['variant'].rsplit('-',1)[0]==key];assert len(pair)==2
 lines.append('\n'+key);lines.append('期待 '+str(gold[key+'-specified']))
 for r in pair:
  name=r['variant'];assert read(name+'/completion.json')['complete'];assert read(name+'/request.json')==requests[name]
  lines.append(name+': '+str(r.get('selection'))+' 合否='+str(r['pass']))
 same=all(r['ok'] for r in pair) and pair[0]['selection']['selectedQuote']==pair[1]['selection']['selectedQuote']
 summary[key]={'sameSelectionBothOrders':same,'specifiedPass':pair[0]['pass'],'reversedPass':pair[1]['pass']}
 lines.append('両順で同じ引用を選択。' if same else '今回の1組で選択が変化。')
lines.extend(['','各条件・各順1回の限定比較。一般的な動詞効果・因果・多様な入力への一般化は未確認。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
