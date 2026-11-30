from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==12
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
requests=read('requests.json');gold=read('expected.PRIVATE.json');summary={};improved=[];regressed=[]
lines=['対比による時間限定の1文追加：固定6ケースの比較','対照は保存済み本文をそのまま使用。比較版はsystemの候補順指示直前に1文だけ追加。','追加文：'+read('requests.json')['X-added']['messages'][0]['content'].split('「AではなくB」')[1].split('候補順に意味')[0] if False else '追加文はDESIGN.txtを参照。','候補順・文言・入力・モデル・生成設定・Schemaは固定。期待値は採点専用。','Ollama0.40.18/qwen3.5:9b、digest一致。temperature0/seed42/num_predict512/think=false/stream=false。','一時ポート11435、並列設定2/context32768。各版各1回、計12回直列。ウォームアップ・追加試行なし。']
for id in ['X','Y','D','M','T','Z']:
 pair=[r for r in rows if r['variant'].split('-')[0]==id];assert len(pair)==2
 lines.append('\n'+id+' 期待 '+str(gold[id+'-control']))
 for r in pair:
  name=r['variant'];assert read(name+'/completion.json')['complete'];assert read(name+'/request.json')==requests[name]
  lines.append(name+': '+str(r.get('selection'))+' 合否='+str(r['pass']))
 a,b=pair;summary[id]={'controlPass':a['pass'],'addedPass':b['pass']}
 if not a['pass'] and b['pass']:improved.append(id)
 if a['pass'] and not b['pass']:regressed.append(id)
control=sum(v['controlPass'] for v in summary.values());added=sum(v['addedPass'] for v in summary.values());eligible=added==6 and bool(improved) and not regressed
lines.extend(['',f'対照 {control}/6、追加版 {added}/6。改善 {improved}、退行 {regressed}。',f'送信前に固定した採用検討条件を満たす: {eligible}', '各1組の限定比較。意味の一般化・反復再現性は未検証。成功でも既存全ケースへの回帰が必要。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(dict(cases=summary,controlPass=control,addedPass=added,improved=improved,regressed=regressed,eligibleForRegression=eligible),indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
