from pathlib import Path
import json,hashlib,itertools
O=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_text())
rows=read(O/'results.json');assert len(rows)==12
for f,h in read(O/'frozen-hashes.json').items():assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
c=read(O/'cleanup.json');assert c['temporaryPortClosed'] and c['usualServerAvailable'] and c['usualVersionUnchanged']
previous=O.with_name('candidate-selection-three-candidates-rotation-2026-11-27');prior_rows=read(previous/'results.json');assert len(prior_rows)==12
requests=read(O/'requests.json');prior_req=read(previous/'requests.json');gold=read(O/'expected.PRIVATE.json');prior_gold=read(previous/'expected.PRIVATE.json');summary={}
lines=['3候補：残り3順列の確認と全6順列の保存結果集計','今回：[0,2,1],[2,1,0],[1,0,2]を各ケース各1回、計12回直列。','前回：[0,1,2],[1,2,0],[2,0,1]の12件を保存結果として参照。前回条件の再実行なし。','入力・候補文言・指示・モデル・生成設定・Schema固定。期待値は採点専用。','Ollama0.40.18/qwen3.5:9b、digest一致。temperature0/seed42/num_predict512/think=false/stream=false。','一時ポート11435、並列設定2/context32768。ウォームアップ・追加試行なし。速度評価ではない。']
for case in ['E1','E2','E3','E4']:
 combined=[(r,requests,gold,O) for r in rows if r['caseId']==case]+[(r,prior_req,prior_gold,previous) for r in prior_rows if r['caseId']==case];assert len(combined)==6
 orders=[];baseline=None;case_pass=0;lines.append('\n'+case)
 for r,req,expected,folder in combined:
  n=r['variant'];assert read(folder/n/'completion.json')['complete'];assert read(folder/n/'request.json')==req[n]
  u=json.loads(req[n]['messages'][1]['content']);orders.append(tuple(u['candidateQuotes']));normalized=json.loads(json.dumps(req[n]));u['candidateQuotes']=sorted(u['candidateQuotes']);normalized['messages'][1]['content']=json.dumps(u,ensure_ascii=False)
  if baseline is None:baseline=normalized
  else:assert baseline==normalized
  q=json.loads(read(folder/n/'response.raw.json')['message']['content']);g=expected[n];s,e=g['expectedSpan'];positions=[i for i in range(len(u['quote'])) if q['selectedQuote'] and u['quote'].startswith(q['selectedQuote'],i)]
  matched=q['mentionId']==u['selectionTargetId'] and q['selectedQuote']==g['expectedQuote'] and positions==[s] and len(q['selectedQuote'])==e-s;assert matched==r['pass'];case_pass+=matched
  lines.append(('今回 ' if folder==O else '前回保存結果 ')+n+': '+str(r.get('selection'))+' 合否='+str(r['pass']))
 assert len(set(orders))==6 and set(orders)==set(itertools.permutations(orders[0]));summary[case]={'passCount':case_pass,'total':6,'allSixPermutationsVerified':True}
current=sum(r['pass'] for r in rows);total=sum(v['passCount'] for v in summary.values());lines.extend(['',f'今回 {current}/12合格。前回保存結果と合わせて {total}/24合格。','全4ケースで全6順列合格。' if total==24 else '全6順列には不一致が残った。','前回と今回を合わせた保存結果の集計であり、単一セッションの24試行ではない。各順列1回のみ。','別入力・候補数・モデル・seedへの一般化、反復再現性は未確認。','一時サーバー停止済み。本体・通常設定変更、commit、pushなし。'])
(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines))
(O/'summary.json').write_text(json.dumps(dict(currentPass=current,currentTotal=12,combinedPass=total,combinedTotal=24,cases=summary),indent=2)+'\n')
(O/'manifest.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2)+'\n')
