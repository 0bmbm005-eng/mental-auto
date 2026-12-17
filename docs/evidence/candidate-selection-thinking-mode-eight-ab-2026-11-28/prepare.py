# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-thinking-mode-eight-ab-2026-11-28';out.mkdir(exist_ok=False);src=base/'candidate-selection-nested-example-eight-ab-2026-11-28';qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text());suite=base/'candidate-selection-frozen-common-suite-2026-11-27';sq=json.loads((suite/'requests.json').read_text());sg=json.loads((suite/'expected.PRIVATE.json').read_text());requests={};gold={};template=qs['T1-nested']
for case in ['T8','T1','T2','B3','I','M','F4','H1']:
 if case=='T8':
  key=next(k for k,g in sg.items() if g['caseId']=='T8');q=copy.deepcopy(sq[key]);q['messages'][0]=copy.deepcopy(template['messages'][0]);g=sg[key]
 else:q=copy.deepcopy(qs[case+'-nested']);g=gs[case+'-nested']
 # Both arms receive the same enlarged cap; only the think field differs.
 q['options']['num_predict']=2048
 for label,think in [('control',False),('thinking',True)]:
  n=copy.deepcopy(q);n['think']=think;requests[case+'-'+label]=n;gold[case+'-'+label]=g
 d=json.loads(q['messages'][1]['content']);assert d['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
 a=copy.deepcopy(requests[case+'-thinking']);a['think']=False;assert a==requests[case+'-control']
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'run-temporary.py').write_bytes((src/'run-temporary.py').read_bytes())
s=(src/'benchmark.mjs').read_text().replace('raw.eval_count<512','raw.eval_count<2048').replace('AbortSignal.timeout(120000)','AbortSignal.timeout(300000)');(out/'benchmark.mjs').write_text(s)
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('think false/true比較。対照と比較をともにnum_predict2048に揃え、各ペアの唯一の差分はthink。過去512上限の結果とは別実験。T8/T1/T2/B3/I/M/F4/H1の8件各1回・計16回直列。原文・候補・順序・選択指示・Schema・モデル・temperature0・seed42は同一。各送信タイムアウト300秒。期待値は採点のみ。全応答を保存しthinking有無/トークン数も記録。打切り・不完了・不正は不合格、補正/再試行なし。8/8かつ退行なしの場合のみ43件へ進む。本体・通常設定変更なし。\n')
print('8 pairs frozen, only think differs; both num_predict=2048')
