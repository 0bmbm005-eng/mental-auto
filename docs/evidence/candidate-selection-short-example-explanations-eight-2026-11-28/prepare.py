# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-short-example-explanations-eight-2026-11-28';out.mkdir(exist_ok=False);src=base/'candidate-selection-nested-example-eight-ab-2026-11-28';qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text())
nestedExplanation='「先月買った」は箱を限定し、その箱に入っていたことが写真を限定するため、入れ子の修飾全体を残します。'
locationExplanation='「一昨日」と「倉庫で」はともに工具を見つけた動作にかかり、「今朝」は磨いた時点です。'
requests={};gold={}
for key,q in qs.items():
 if not key.endswith('-nested'):continue
 case=key.split('-')[0];s=q['messages'][0]['content'];assert s.count(nestedExplanation)==1 and s.count(locationExplanation)==1
 for variant,removals in [('control',[]),('short-nested',[nestedExplanation]),('short-both',[nestedExplanation,locationExplanation])]:
  n=copy.deepcopy(q)
  for text in removals:n['messages'][0]['content']=n['messages'][0]['content'].replace(text,'')
  a=copy.deepcopy(n);a['messages'][0]=q['messages'][0];assert a==q
  requests[case+'-'+variant]=n;gold[case+'-'+variant]=gs[key]
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('removed-explanations.json',{'nested':nestedExplanation,'location':locationExplanation})]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','removed-explanations.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('例示の原文・候補・選択結果はそのままに説明文だけ短縮する3条件。control=7/8の保存版、short-nested=入れ子例の説明1文のみ削除、short-both=入れ子例と時間場所例の説明を削除。評価入力・候補順・指示の残り・Schema・モデル・設定は固定。8件各条件1回、24リクエスト直列。期待値は採点のみ。前の条件付き指示試験が8/8未達の場合にだけ実行する。8/8かつ退行なしの案だけ43件へ進める。複数該当時はshort-nestedを優先し、評価結果を見て新条件や追加試行を足さない。本体採用なし。\n')
print('Next 24 requests frozen; not sent')
