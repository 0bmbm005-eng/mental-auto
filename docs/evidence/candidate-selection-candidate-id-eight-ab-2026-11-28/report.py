# coding: utf-8
import pathlib,json,hashlib,copy
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');g=load('expected.PRIVATE.json');c=load('cleanup.json');assert len(r)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged'];a={x['caseId']:x for x in r if x['variant'].endswith('-control')};b={x['caseId']:x for x in r if x['variant'].endswith('-id')}
for case in a:
 q1=qs[case+'-control'];q2=qs[case+'-id'];d1=json.loads(q1['messages'][1]['content']);d2=json.loads(q2['messages'][1]['content']);assert d1.pop('candidateQuotes')==[x['quote'] for x in d2.pop('candidates')];assert d1==d2
 for k in ['model','options','think','stream']:assert q1[k]==q2[k]
s={'controlPass':sum(x['pass'] for x in a.values()),'idPass':sum(x['pass'] for x in b.values()),'totalPerCondition':8,'improved':[k for k in a if not a[k]['pass'] and b[k]['pass']],'regressed':[k for k in a if a[k]['pass'] and not b[k]['pass']],'adopted':False}
lines=['候補文字列出力と候補ID出力の比較（固定8件、各条件1回）',json.dumps(s,ensure_ascii=False),'原文・対象ID・候補文言と順序・モデル・設定を保持。候補をID付きオブジェクトへ変換し、対応する選択指示と出力SchemaをID形式に調整。期待値は採点のみ。IDと引用の対応は候補順から機械的に付与し、モデル応答の補正・再試行なし。']
for x in r:
 raw=load(x['variant']+'/response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
 z=x['selection'];e=g[x['variant']];assert x['pass']==(x['error'] is None and z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);lines.append(f"{x['variant']}: {z['selectedQuote']} [{z['start']},{z['end']}) / 候補{z['rank']}位 / {'合格' if x['pass'] else '不合格'}")
lines+=['8/8かつ退行なしの案のみ共通43件へ進む。未達の案は採用しない。各条件1回の既知例であり一般精度の証明ではない。','一時サーバー停止済み。通常設定・本体変更、追加試行、commit、pushなし。']
(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
