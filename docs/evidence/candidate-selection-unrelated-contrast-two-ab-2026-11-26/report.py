from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==4
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
gold=read('expected.PRIVATE.json');requests=read('requests.json');summary={}
lines=['条件付き指示：無関係な「ではなく」を含む後続文の影響','I・Vの原文末尾に「これは推測ではなく記録だ。」を追加。対象や修飾内容を変えるための文ではない。','候補文言・順序・名詞位置・期待範囲・system・Schema・モデル・生成設定固定。期待値は採点専用。','Ollama0.40.18/qwen3.5:9b、digest一致。temperature0/seed42/num_predict512/think=false/stream=false。','一時ポート11435、並列設定2/context32768、各版1回計4回直列。ウォームアップ・追加試行なし。']
for case in ['I','V']:
 pair=[r for r in rows if r['variant'].split('-')[0]==case];assert len(pair)==2
 lines.append('\n'+case+' 期待 '+str(gold[case+'-baseline']))
 for r in pair:
  n=r['variant'];assert read(n+'/completion.json')['complete'];assert read(n+'/request.json')==requests[n]
  lines.append(n+': '+str(r.get('selection'))+' 合否='+str(r['pass']))
 summary[case]={'baselinePass':pair[0]['pass'],'unrelatedPass':pair[1]['pass']}
 if pair[0]['pass'] and not pair[1]['pass']:lines.append('今回の1組で、無関係な対比文の追加に伴う不一致を観測。')
 elif all(r['pass'] for r in pair):lines.append('今回の1組では無関係な対比文の追加後も期待範囲を維持。')
 else:lines.append('上記の結果を記録。因果は未確定。')
lines.extend(['','これは原文追加の比較であり、条件付き指示が誤適用されたという内部原因を直接確認するものではない。','各1組の限定評価。一般化・反復再現性は未確認。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
