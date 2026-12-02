from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda p:json.loads((O/p).read_text())
rows=read('results.json');assert len(rows)==30
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read('cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
requests=read('requests.json');gold=read('expected.PRIVATE.json');groups=read('preflight.json')['groups']
for r in rows:
 n=r['variant'];assert read(n+'/completion.json')['complete'];assert read(n+'/request.json')==requests[n]
reg=[r for r in rows if groups[r['variant']]=='regression'];assert len(reg)==22
holds=[r for r in rows if groups[r['variant']]=='holdout'];assert len(holds)==8
rp=sum(r['pass'] for r in reg);cp=sum(r['pass'] for r in holds if r['variant'].endswith('-control'));bp=sum(r['pass'] for r in holds if r['variant'].endswith('-balanced'))
summary=dict(regressionPass=rp,regressionTotal=22,holdoutControlPass=cp,holdoutBalancedPass=bp,holdoutTotal=4,regressionFailed=[r['variant'] for r in reg if not r['pass']])
lines=['除外/保持の2例追加版：既存22条件回帰と未見4ケース比較','既存=過去14条件+E1-E4の3候補+F1-F4の複合修飾。新規H1-H4は変更を作る際に使用していない。','評価用の原文・候補・順序・期待値を送信前固定。例に評価文や評価正解は含めていない。期待値は採点専用。','Ollama0.40.18/qwen3.5:9b、digest一致。temperature0/seed42/num_predict512/think=false/stream=false、Schema固定。','一時ポート11435、並列設定2/context32768。各条件1回、計30回直列。ウォームアップ・追加試行なし。速度評価ではない。',f'既存回帰 {rp}/22。未見ケース：基準 {cp}/4、2例版 {bp}/4。']
for r in rows:
 n=r['variant'];lines.extend(['',n+': '+json.loads(requests[n]['messages'][1]['content'])['quote'],'期待 '+str(gold[n]),'実際 '+str(r.get('selection'))+' 合否='+str(r['pass'])])
regressed=[];improved=[]
for id in ['H1','H2','H3','H4']:
 a=next(r for r in holds if r['variant']==id+'-control');b=next(r for r in holds if r['variant']==id+'-balanced')
 if a['pass'] and not b['pass']:regressed.append(id)
 if not a['pass'] and b['pass']:improved.append(id)
eligible=rp==22 and bp==4 and bool(improved) and not regressed
summary.update(improved=improved,regressed=regressed,eligible=eligible)
lines.extend(['',f'未見の改善 {improved}、退行 {regressed}。採用候補条件を満たす: {eligible}','各条件1回の限定結果。反復再現性・並行方式・未知入力一般への品質は未確認。','不一致がある版は本体や開発用の固定リクエストへ取り込まない。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))
(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
