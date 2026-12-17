from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==12
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
gold=read('expected.PRIVATE.json');requests=read('requests.json');summary={}
lines=['3候補の巡回順列：4ケース×3通り、各1回の比較','候補順は[0,1,2]→[1,2,0]→[2,0,1]。各候補が1位・2位・3位を1回ずつ占める。全6順列の網羅ではない。','候補文言・入力・位置・system・モデル・生成設定・Schema固定。期待値は採点専用。','Ollama0.40.18/qwen3.5:9b、digest一致。temperature0/seed42/num_predict512/think=false/stream=false。','一時ポート11435、並列設定2/context32768。全12回直列。ウォームアップ・追加試行なし。速度評価ではない。']
for case in ['E1','E2','E3','E4']:
 subset=[r for r in rows if r['caseId']==case];assert len(subset)==3
 lines.append('\n'+case)
 for r in subset:
  n=r['variant'];assert read(n+'/completion.json')['complete'];assert read(n+'/request.json')==requests[n]
  u=json.loads(requests[n]['messages'][1]['content']);s,e=gold[n]['expectedSpan'];assert u['quote'][s:e]==gold[n]['expectedQuote']
  raw=read(n+'/response.raw.json');actual=json.loads(raw['message']['content']);q=actual.get('selectedQuote');positions=[i for i in range(len(u['quote'])) if q and u['quote'].startswith(q,i)]
  matched=actual.get('mentionId')==u['selectionTargetId'] and q==gold[n]['expectedQuote'] and positions==[s] and len(q)==e-s;assert matched==r['pass']
  lines.extend([n+' 候補順='+str(u['candidateQuotes']),f"期待 {gold[n]['expectedQuote']} {gold[n]['expectedSpan']} {gold[n]['expectedRank']}位",'実際 '+str(r.get('selection'))+' 合否='+str(r['pass'])])
 summary[case]={'passCount':sum(r['pass'] for r in subset),'selections':[r.get('selection') for r in subset]}
passed=sum(r['pass'] for r in rows);failed=[r['variant'] for r in rows if not r['pass']]
lines.extend(['',f'合格 {passed}/12。不合格 {failed}。', '今回の3通りの候補順で全件合格。' if passed==12 else '今回の3通りの候補順には不一致が残った。','各条件1回の限定結果。全順列、別の候補集合、モデル・seed・入力全般への一般化は未確認。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(dict(passCount=passed,total=12,cases=summary,failed=failed),ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
