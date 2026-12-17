# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');g=load('expected.PRIVATE.json');q=load('requests.json');c=load('cleanup.json');assert len(r)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
example=(p/'DESIGN.txt').read_text().split('追加例: ',1)[1].strip();controls={x['caseId']:x for x in r if x['variant'].endswith('-control')};nested={x['caseId']:x for x in r if x['variant'].endswith('-counterexample')}
for case in controls:
 a=copy.deepcopy(q[case+'-counterexample']);assert a['messages'][0]['content'].count(example)==1;a['messages'][0]['content']=a['messages'][0]['content'].replace(example,'');assert a==q[case+'-control']
s={'controlPass':sum(x['pass'] for x in controls.values()),'counterexamplePass':sum(x['pass'] for x in nested.values()),'casesPerCondition':8,'improved':[k for k in controls if not controls[k]['pass'] and nested[k]['pass']],'regressed':[k for k in controls if controls[k]['pass'] and not nested[k]['pass']],'adopted':False}
lines=['主節の時間を除外する対照例を1つ追加（固定8件、各条件1回）',json.dumps(s,ensure_ascii=False),'対照は前回の時間場所例と入れ子修飾例の追加版。差分はsystemの主節時間を除く対照例1つだけ。原文・対象ID・候補文言・順序・Schema・モデル・生成設定は固定。期待値は採点のみ。T2は既存の入れ子修飾全体の採点方針を維持。']
for x in r:
 raw=load(x['variant']+'/response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
 a=x['selection'];e=g[x['variant']];assert x['pass']==(a['selectedQuote']==e['expectedQuote'] and [a['start'],a['end']]==e['expectedSpan']);lines.append(f"{x['variant']}: {a['selectedQuote']} [{a['start']},{a['end']}) / 候補{a['rank']}位 / {'合格' if x['pass'] else '不合格'}")
lines+=['8/8未達または退行で後続43件には進めず採用保留。既知例の各1回の局所比較であり、一般精度や再現性の証明ではない。','一時サーバー停止済み。通常設定・本体変更、追加試行、commit、pushなし。開発ノートへの追記は再試行していない。']
(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
