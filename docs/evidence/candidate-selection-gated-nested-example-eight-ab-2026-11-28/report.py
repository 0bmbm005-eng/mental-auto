# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');g=load('expected.PRIVATE.json');c=load('cleanup.json');assert len(r)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged'];rule=(p/'DESIGN.txt').read_text().split('追加文: ',1)[1].strip();a={x['caseId']:x for x in r if x['variant'].endswith('-control')};b={x['caseId']:x for x in r if x['variant'].endswith('-gated')}
for case in a:
 q=copy.deepcopy(qs[case+'-gated']);q['messages'][0]['content']=q['messages'][0]['content'].replace(rule,'');assert q==qs[case+'-control']
s={'controlPass':sum(x['pass'] for x in a.values()),'gatedPass':sum(x['pass'] for x in b.values()),'total':8,'improved':[k for k in a if not a[k]['pass'] and b[k]['pass']],'regressed':[k for k in a if a[k]['pass'] and not b[k]['pass']],'adopted':False}
lines=['入れ子例の適用条件を1文追加する比較（8件、各1回）',json.dumps(s,ensure_ascii=False),'差分はsystemの1文のみ。入力・候補・順序・Schema・モデル・生成設定は固定。期待値は採点のみ。']
for x in r:
 raw=load(x['variant']+'/response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
 z=x['selection'];e=g[x['variant']];assert x['pass']==(z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);lines.append(f"{x['variant']}: {z['selectedQuote']} [{z['start']},{z['end']}) / {'合格' if x['pass'] else '不合格'}")
lines+=['8/8かつ退行なしを満たす場合だけ後続43件へ進む。既知例・各1回で一般精度の証明ではない。','一時サーバー停止済み。本体・通常設定変更、追加試行、commit、pushなし。']
(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');print('\n'.join(lines))
