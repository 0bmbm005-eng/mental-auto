# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-main-time-counterexample-eight-ab-2026-11-28';out.mkdir(exist_ok=False);src=base/'candidate-selection-nested-example-eight-ab-2026-11-28';qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text())
example='例：原文「先週、翌日読む予定だった資料を机に置いた。」の対象「資料」について、候補が「先週、翌日読む予定だった」「翌日読む予定だった」「読む予定だった」の場合は「翌日読む予定だった」を選びます。「先週」は置いた時点なので除き、「翌日」は読む予定の時点なので残します。'
requests={};gold={}
for key,q in qs.items():
 if not key.endswith('-nested'):continue
 case=key.split('-')[0];n=copy.deepcopy(q);s=q['messages'][0]['content'];assert example not in s and s.count('候補順に意味はありません。')==1;n['messages'][0]['content']=s.replace('候補順に意味はありません。',example+'候補順に意味はありません。');a=copy.deepcopy(n);a['messages'][0]['content']=a['messages'][0]['content'].replace(example,'');assert a==q
 d=json.loads(q['messages'][1]['content']);g=gs[key];assert d['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
 for tag,v in [('control',q),('counterexample',n)]:requests[case+'-'+tag]=v;gold[case+'-'+tag]=g
assert len(requests)==16
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('前回の時間場所例+入れ子例版を対照とし、別語彙の主節時間除外例を1つ追加。固定8件、各条件1回、計16回直列。指示の追加例以外、原文・対象ID・候補・順序・モデル・生成設定・Schemaは同一。期待値は採点のみ、コードポイント範囲は事前照合。例示の正解は例示内だけで評価8件の正解は記載しない。8/8かつ退行なしを必要条件とし、未達で43件には進めない。本体採用なし。追加試行なし。\n追加例: '+example+'\n')
print('8 pairs frozen; only one added example')
