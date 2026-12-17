from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==4
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
gold=read('expected.PRIVATE.json');requests=read('requests.json');summary={}
lines=['条件付き指示の対比表記差：ではなく／でなく','新規4ケース並行確認で使用したN1/N2の保存本文を基準に、対比表現の1文字と名詞の派生位置だけ変更。','候補の文言と順序、system指示、モデル、Schema、生成設定は固定。期待値は採点専用。','Ollama0.40.18/qwen3.5:9b、digest一致。temperature0/seed42/num_predict512/think=false/stream=false。','一時ポート11435、並列設定2/context32768、各版1回計4回直列。ウォームアップ・追加試行なし。']
for case in ['N1','N2']:
 pair=[r for r in rows if r['variant'].split('-')[0]==case];assert len(pair)==2
 lines.append('\n'+case)
 for r in pair:
  n=r['variant'];assert read(n+'/completion.json')['complete'];assert read(n+'/request.json')==requests[n]
  lines.extend([n+': '+json.loads(requests[n]['messages'][1]['content'])['quote'],'期待 '+str(gold[n]),'実際 '+str(r.get('selection'))+' 合否='+str(r['pass'])])
 summary[case]={'dewanakuPass':pair[0]['pass'],'denakuPass':pair[1]['pass']}
lines.extend(['','各1組の固定候補比較。一般的な表記差への頑健性・反復再現性は未確認。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
