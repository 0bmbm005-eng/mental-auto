# coding: utf-8
import pathlib,json,copy,hashlib
b=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');src=b/'candidate-selection-target-sentence-eight-ab-2026-11-28';p=b/'candidate-selection-span-instruction-factorial-eight-2026-11-28';p.mkdir(exist_ok=False);qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text());requests={};gold={};audit=[]
sentence='引用の末尾がselectionTargetIdで指定された名詞の開始位置と一致する候補だけを選び、同じ名詞の別の出現に掛かる候補は選ばないでください。'
for case in ['T8','T1','T2','B3','I','M','F4','H1']:
 q=copy.deepcopy(qs[case+'-control']);d=json.loads(q['messages'][1]['content']);spans=[]
 for quote in d['candidateQuotes']:
  starts=[i for i in range(len(d['quote'])) if d['quote'].startswith(quote,i)];assert len(starts)==1;start=starts[0];spans.append({'quote':quote,'start':start,'end':start+len(quote)})
 for label,metadata,instruction in [('control',False,False),('metadata',True,False),('instruction',False,True),('both',True,True)]:
  n=copy.deepcopy(q)
  if metadata:
   nd=copy.deepcopy(d);nd['candidateSpans']=spans;n['messages'][1]['content']=json.dumps(nd,ensure_ascii=False)
  if instruction:n['messages'][0]['content']=sentence+n['messages'][0]['content']
  check=copy.deepcopy(n)
  if instruction:check['messages'][0]['content']=check['messages'][0]['content'][len(sentence):]
  if metadata:
   nd=json.loads(check['messages'][1]['content']);nd.pop('candidateSpans');assert nd==d;check['messages'][1]['content']=q['messages'][1]['content']
  assert check==q;key=case+'-'+label;requests[key]=n;gold[key]=copy.deepcopy(gs[case+'-control'])
 g=gs[case+'-control'];assert d['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote'];audit.append({'caseId':case,'metadata':spans,'instruction':sentence,'codepointsVerified':True})
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('diff-check.json',audit)]: (p/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(p/f).write_bytes((src/f).read_bytes())
(p/'DESIGN.txt').write_text('2x2比較。control、candidateSpans追加のみ、位置一致1文追加のみ、両方。位置情報は原文と候補の一意一致から機械算出し期待値を使わない。候補の除外なし。固定8件各4条件1回、計32回直列。原文・候補文言/順・残り指示・Schema・モデル・生成設定固定。temperature0 seed42 num_predict512 thinkfalse。不正/未完了/候補外は不合格。再試行/補正なし。両方8/8かつ対照から退行なしの場合のみ43件へ進む。過去の個別比較は参照のみで集計に混ぜない。一時サーバー停止。本体/通常設定/commit/push変更なし。\n');(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','diff-check.json']},indent=2)+'\n');(p/'prepare.py').write_bytes(pathlib.Path(__file__).read_bytes());print(p)
