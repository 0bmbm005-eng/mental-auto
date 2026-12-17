# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');gold=load('expected.PRIVATE.json');q=load('requests.json');c=load('cleanup.json');assert len(r)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
example='例：原文「一昨日倉庫で見つけた工具を今朝磨いた。」の対象「工具」について、候補が「倉庫で見つけた」「一昨日倉庫で見つけた」の場合は「一昨日倉庫で見つけた」を選びます。「一昨日」と「倉庫で」はともに工具を見つけた動作にかかり、「今朝」は磨いた時点です。'
control={x['caseId']:x for x in r if x['variant'].endswith('-control')};candidate={x['caseId']:x for x in r if x['variant'].endswith('-example')}
for case in control:
 n=copy.deepcopy(q[case+'-example']);assert n['messages'][0]['content'].count(example)==1;n['messages'][0]['content']=n['messages'][0]['content'].replace(example,'');assert n==q[case+'-control']
s={'controlPass':sum(x['pass'] for x in control.values()),'examplePass':sum(x['pass'] for x in candidate.values()),'totalPerCondition':8,'improved':[k for k in control if not control[k]['pass'] and candidate[k]['pass']],'regressed':[k for k in control if control[k]['pass'] and not candidate[k]['pass']],'adopted':False}
lines=['時間と場所を含む修飾全体の選択例を1つ追加（固定8件、各条件1回）',json.dumps(s,ensure_ascii=False),'差分はsystemの例示1つのみ。候補内容・順序・入力・対象ID・Schema・モデル・生成設定は固定。期待値は採点のみ。評価対象と異なる語彙を使う例示で、時間保持の候補を2位に配置。']
for x in r:
 raw=load(x['variant']+'/response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
 a=x['selection'];g=gold[x['variant']];assert x['pass']==(a['selectedQuote']==g['expectedQuote'] and [a['start'],a['end']]==g['expectedSpan']);lines.append(f"{x['variant']}: {a['selectedQuote']} [{a['start']},{a['end']}) / 候補{a['rank']}位 / {'合格' if x['pass'] else '不合格'}")
lines+=['この8件は既知の予備評価。8/8未達または退行があれば後続43件へ進めず採用保留。全件合格でも共通43件・未見例での検証が必要。','一時サーバー停止済み。通常設定・本体変更、追加試行、commit、pushなし。']
(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
