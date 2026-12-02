from pathlib import Path
import json,hashlib
O=Path(__file__).resolve().parent
read=lambda f:json.loads((O/f).read_text())
rows=read('results.json');pre=read('preflight.json');requests=read('requests.json');original=read('original-requests.json');maps=read('filter-mappings.json');gold=read('expected.PRIVATE.json')
for f,h in read('frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
cleanup=read('cleanup.json');assert cleanup['temporaryPortClosed'] and cleanup['usualServerAvailable'] and cleanup['usualVersionUnchanged']
summary={'requests':len(rows),'groups':{},'failed':[]};lines=['位置情報による候補除外方式の検証','対象名詞の位置範囲と重なる候補を除外。保持候補の相対順と指示・原文・モデル・生成設定・Schema固定。','候補集合が変わる別方式の評価。元の固定候補をそのまま使った精度改善とは区別。期待値は採点専用。','ゲート16件→全件合格なら回帰30件+候補順24件→全54件合格なら未見比較8件。各条件各版1回。最大78件。','Ollama0.40.18/qwen3.5:9b、同一digest・temperature0/seed42/num_predict512/think=false/stream=false、直列。']
for row in rows:
 n=row['variant'];request=requests[n];g=gold[n];assert read(n+'/request.json')==request;assert read(n+'/completion.json')['complete']
 assert row['pass']==(row['ok'] and row['selection']['selectedQuote']==g['expectedQuote'] and [row['selection']['start'],row['selection']['end']]==g['expectedSpan'])
 u=json.loads(request['messages'][1]['content']);v=json.loads(original[n]['messages'][1]['content']);assert request['messages'][0]==original[n]['messages'][0]
 a=dict(u);a['candidateQuotes']=v['candidateQuotes'];assert a==v
 for field in ['model','options','format','think','stream']:assert request[field]==original[n][field]
 if maps[n]:
  target=next(m for m in v['nounMentions'] if m['mentionId']==v['selectionTargetId']);retained=[]
  for item in maps[n]:
   q=item['quote'];assert v['quote'].count(q)==1;s=v['quote'].index(q);e=s+len(q);assert item['excluded']==(s<target['end'] and e>target['start'])
   if not item['excluded']:retained.append(q)
  assert retained==u['candidateQuotes']
 selected=row.get('selection');originalRank=v['candidateQuotes'].index(selected['selectedQuote'])+1 if selected else None
 group=pre['groups'][n];counts=summary['groups'].setdefault(group,{'pass':0,'total':0});counts['pass']+=int(row['pass']);counts['total']+=1
 if not row['pass']:summary['failed'].append(n)
 lines.append(n+' 期待='+str(g)+' 実際='+str(selected)+' 元候補内順位='+str(originalRank)+' 送信候補数='+str(len(u['candidateQuotes']))+' 合否='+str(row['pass']))
 if not row['ok']:lines.append('生の選択応答 '+(O/n/'content.raw.txt').read_text())
gate=[r for r in rows if pre['groups'][r['variant']]=='gate-filtered'];assert len(gate)==8;gatePass=all(r['pass'] for r in gate);summary['gatePassed']=gatePass
validation=[r for r in rows if pre['groups'][r['variant']] in ['regression','orders']];assert len(validation)==(54 if gatePass else 0)
hold=[r for r in rows if pre['groups'][r['variant']].startswith('holdout-')];validationPass=gatePass and all(r['pass'] for r in validation);assert len(hold)==(8 if validationPass else 0)
summary['eligibleForFurtherValidation']=validationPass and all(r['pass'] for r in hold if pre['groups'][r['variant']]=='holdout-filtered')
summary['singleCandidateRequests']=sum(len(json.loads(requests[r['variant']]['messages'][1]['content'])['candidateQuotes'])==1 for r in rows)
summary['uniqueOrderRequests']=len({json.dumps(requests[r['variant']],ensure_ascii=False,sort_keys=True) for r in rows if pre['groups'][r['variant']]=='orders'})
lines.append('K3は「それから」が主節のつなぎとも修飾動作の順序とも読める可能性がある。事前固定の期待値は変更せず両版不合格として記録。曖昧さが誤選択の原因かは判定保留。')
lines.extend(['集計 '+json.dumps(summary,ensure_ascii=False),'各条件1回の限定結果。候補集合変更の影響を含む。未知入力全般・反復・並行処理の品質は未確認。本体取り込みなし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
