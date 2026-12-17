# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-example-order-and-cleanup-eight-2026-11-28';out.mkdir(exist_ok=False);src=base/'candidate-selection-nested-example-eight-ab-2026-11-28';qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text())
location='例：原文「一昨日倉庫で見つけた工具を今朝磨いた。」の対象「工具」について、候補が「倉庫で見つけた」「一昨日倉庫で見つけた」の場合は「一昨日倉庫で見つけた」を選びます。「一昨日」と「倉庫で」はともに工具を見つけた動作にかかり、「今朝」は磨いた時点です。'
nested='例：原文「先月買った箱に入っていた写真を今朝整理した。」の対象「写真」について、候補が「箱に入っていた」「先月買った箱に入っていた」の場合は「先月買った箱に入っていた」を選びます。「先月買った」は箱を限定し、その箱に入っていたことが写真を限定するため、入れ子の修飾全体を残します。'
requests={};gold={}
for key,q in qs.items():
 if not key.endswith('-nested'):continue
 case=key.split('-')[0];s=q['messages'][0]['content'];assert s.count(location)==1 and s.count(nested)==1 and location+nested in s
 swap=copy.deepcopy(q);swap['messages'][0]['content']=s.replace(location+nested,nested+location)
 clean=copy.deepcopy(q);clean['messages'][0]['content']=s.replace(nested,nested.replace('写真を今朝整理した。','写真を整理した。'))
 assert swap['messages'][0]['content'].replace(nested+location,location+nested)==s
 assert clean['messages'][0]['content'].replace(nested.replace('写真を今朝整理した。','写真を整理した。'),nested)==s
 for variant,r in [('control',q),('swap',swap),('clean',clean)]:
  a=copy.deepcopy(r);a['messages'][0]=q['messages'][0];assert a==q
  requests[case+'-'+variant]=r;gold[case+'-'+variant]=gs[key]
assert len(requests)==24
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('事前固定3条件。control=時間場所例+入れ子例の保存済み7/8版。swap=追加した2例の順序だけ交換し文字列内容は保持。clean=順序維持、入れ子例の原文写真を今朝整理した。の今朝だけ削除。評価入力T1/T2/B3/I/M/F4/H1/B1の原文・候補・順序・対象ID・モデル・設定・出力Schemaは全条件固定。期待値は採点のみ。各ケースcontrol→swap→cleanで各1回、計24回直列、追加試行なし。比較案は互いに独立に対照から作成。8/8かつ既存成功例の退行ゼロの案のみ共通43件へ進む候補。既知8件での成績は一般精度ではない。本体変更・通常設定変更なし。\n')
print('24 requests fixed; swap and clean diffs verified')
