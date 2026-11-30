# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');g=load('expected.PRIVATE.json');c=load('cleanup.json');assert len(r)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
a={x['caseId']:x for x in r if x['variant'].endswith('-control')};b={x['caseId']:x for x in r if x['variant'].endswith('-quote-first')}
for case in a:
 q1=copy.deepcopy(qs[case+'-control']);q2=copy.deepcopy(qs[case+'-quote-first']);s1=q1['messages'][0]['content'];s2=q2['messages'][0]['content'];at1=s1.index('出力JSON Schema:')+len('出力JSON Schema:');at2=s2.index('出力JSON Schema:')+len('出力JSON Schema:');assert s1[:at1]==s2[:at2];j1=json.loads(s1[s1.index('{',at1):]);j2=json.loads(s2[s2.index('{',at2):]);assert j1==j2;q2['messages'][0]=q1['messages'][0];assert q1==q2
s={'controlPass':sum(x['pass'] for x in a.values()),'quoteFirstPass':sum(x['pass'] for x in b.values()),'casesPerCondition':8,'improved':[k for k in a if not a[k]['pass'] and b[k]['pass']],'regressed':[k for k in a if a[k]['pass'] and not b[k]['pass']],'adopted':False}
lines=['出力Schemaのproperties順序のみ変更する比較（固定8件、各1回）',json.dumps(s,ensure_ascii=False),'指示本文・入力・候補順・型・required順・enum・モデル・生成設定を固定。APIと埋込Schemaのproperties順を引用→対象IDへ変更。期待値は採点のみ。JSONオブジェクトとしてのSchema同値とその他の全文一致を事後確認。']
for x in r:
 raw=load(x['variant']+'/response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
 z=x['selection'];e=g[x['variant']];assert x['pass']==(z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);order=list(json.loads(raw['message']['content']));lines.append(f"{x['variant']}: {z['selectedQuote']} [{z['start']},{z['end']}) / {'合格' if x['pass'] else '不合格'} / 応答項目順 {order}")
lines+=['Schemaの項目順はJSONの意味的制約ではないため、生応答の実際の項目順も記録。8/8かつ退行なしを満たす案のみ43件へ進む。既知例・各1回で一般精度の証明ではない。','一時サーバー停止済み。通常設定・本体変更、追加試行、commit、pushなし。']
(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
