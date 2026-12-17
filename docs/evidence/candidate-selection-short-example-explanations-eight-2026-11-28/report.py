# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');g=load('expected.PRIVATE.json');c=load('cleanup.json');removed=load('removed-explanations.json');assert len(r)==24 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
modes=['control','short-nested','short-both'];by={mode:{x['caseId']:x for x in r if x['variant']==x['caseId']+'-'+mode} for mode in modes};summary={}
for mode in modes:
 rs=by[mode];summary[mode]={'pass':sum(x['pass'] for x in rs.values()),'total':len(rs),'improved':[k for k in rs if mode!='control' and not by['control'][k]['pass'] and rs[k]['pass']],'regressed':[k for k in rs if mode!='control' and by['control'][k]['pass'] and not rs[k]['pass']]}
 for case in rs:
  original=copy.deepcopy(qs[case+'-control']);s=original['messages'][0]['content']
  for key in ([] if mode=='control' else ['nested'] if mode=='short-nested' else ['nested','location']):assert s.count(removed[key])==1;s=s.replace(removed[key],'')
  original['messages'][0]['content']=s;assert original==qs[case+'-'+mode]
lines=['例の説明文だけを短縮する比較（固定8件、3条件各1回）',json.dumps(summary,ensure_ascii=False),'評価原文・候補・順序・Schema・モデル・設定と例示の原文/候補/選択結果は不変。short-nestedは入れ子例の説明のみ削除、short-bothは入れ子例と時間場所例の説明を削除。期待値は採点のみ。']
for x in r:
 raw=load(x['variant']+'/response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
 z=x['selection'];e=g[x['variant']];assert x['pass']==(z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);lines.append(f"{x['variant']}: {z['selectedQuote']} [{z['start']},{z['end']}) / {'合格' if x['pass'] else '不合格'}")
eligible=[m for m in modes[1:] if summary[m]['pass']==8 and not summary[m]['regressed']];summary['eligibleFor43']=eligible;lines+=['43件へ進む条件を満たす案: '+str(eligible),'事前に固定した優先順はshort-nested→short-both。8/8未達の案は43件に進めず採用しない。既知例・各1回で一般精度の証明ではない。','一時サーバー停止済み。通常設定・本体変更、追加試行、commit、pushなし。']
(p/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
