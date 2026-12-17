# coding: utf-8
import pathlib,json,hashlib,copy
p=pathlib.Path(__file__).resolve().parent
r=json.loads((p/'results.json').read_text());qs=json.loads((p/'requests.json').read_text());g=json.loads((p/'expected.PRIVATE.json').read_text());c=json.loads((p/'cleanup.json').read_text());assert len(r)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
sentence='修飾節内で時間表現と場所表現が同じ動作にかかる場合は、場所表現だけでなく時間表現も引用に残してください。'
for case in ['T1','B3','B1','B2','I','M','F4','H1']:
 a=copy.deepcopy(qs[case+'-rule']);a['messages'][0]['content']=a['messages'][0]['content'].replace(sentence,'');assert a==qs[case+'-control']
control={x['caseId']:x for x in r if x['variant'].endswith('-control')};rule={x['caseId']:x for x in r if x['variant'].endswith('-rule')}
summary={'controlPass':sum(x['pass'] for x in control.values()),'rulePass':sum(x['pass'] for x in rule.values()),'totalPerCondition':8,'improved':[k for k in control if not control[k]['pass'] and rule[k]['pass']],'regressed':[k for k in control if control[k]['pass'] and not rule[k]['pass']]}
lines=['時間表現と場所表現を両方保持する1文の比較（既知8件、各条件1回）',json.dumps(summary,ensure_ascii=False),'差分はsystemの1文だけ。原文・対象ID・候補文言・順序・Schema・モデル・生成設定は固定。期待値は採点のみ。事前のコードポイント照合と事後の差分再照合を実施。']
for x in r:
 raw=json.loads((p/x['variant']/'response.raw.json').read_text());assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
 s=x['selection'];e=g[x['variant']];assert x['pass']==(s['selectedQuote']==e['expectedQuote'] and [s['start'],s['end']]==e['expectedSpan']);lines.append(f"{x['variant']}: {s['selectedQuote']} [{s['start']},{s['end']}) / {s['rank']}位 / {'合格' if x['pass'] else '不合格'}")
lines+=['8/8未達または退行があれば採用せず、後続の全件検証へ進めない。既知例の各1回の比較であり一般精度や再現性の確証ではない。','一時サーバー停止済み。通常設定・本体変更、追加試行、commit、pushなし。']
(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
