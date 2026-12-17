from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==8
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
requests=read('requests.json');gold=read('expected.PRIVATE.json');summary={}
lines=['主節と修飾節の別時点を示す例1つ：F4/I/F2/E3各1組', '基準指示に別原文の例1つだけ追加。失敗した追加文は使わない。全文はDESIGN.txt。','保存された前回追加版を対照とし、変更はsystemへの例1つ追加だけ。入力・候補と順序・Schema・モデル・生成設定固定。','Ollama0.40.18/qwen3.5:9b、digest一致。temperature0/seed42/num_predict512/think=false/stream=false。','一時ポート11435、並列設定2/context32768、各1回計8回直列、ウォームアップ・追加試行なし。期待値は採点専用。']
for id in ['F4','I','F2','E3']:
 pair=[r for r in rows if r['variant'].split('-')[0]==id];assert len(pair)==2
 lines.append('\n'+id+' 期待 '+str(gold[id+'-control']))
 for r in pair:
  name=r['variant'];assert read(name+'/completion.json')['complete'];assert read(name+'/request.json')==requests[name]
  lines.append(name+': '+str(r.get('selection'))+' 合否='+str(r['pass']))
 summary[id]={'controlPass':pair[0]['pass'],'examplePass':pair[1]['pass']}
eligible=all(r['examplePass'] for r in summary.values()) and not summary['F4']['controlPass']
lines.extend(['',f'次の回帰へ進む事前条件を満たす: {eligible}','今回の各1組のみの限定評価。一般化・反復再現性・因果は未確認。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(dict(cases=summary,eligibleForRegression=eligible),indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
