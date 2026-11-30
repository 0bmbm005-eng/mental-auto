# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-gated-nested-example-eight-ab-2026-11-28';out.mkdir(exist_ok=False);src=base/'candidate-selection-nested-example-eight-ab-2026-11-28';qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text())
rule='入れ子修飾の例は、修飾節内の名詞がさらに修飾されている場合に限って適用し、主節の時間表現や接続句まで引用を広げないでください。'
requests={};gold={}
for key,q in qs.items():
 if not key.endswith('-nested'):continue
 case=key.split('-')[0];n=copy.deepcopy(q);s=q['messages'][0]['content'];assert rule not in s and s.count('候補順に意味はありません。')==1;n['messages'][0]['content']=s.replace('候補順に意味はありません。',rule+'候補順に意味はありません。');a=copy.deepcopy(n);a['messages'][0]['content']=a['messages'][0]['content'].replace(rule,'');assert a==q
 for tag,v in [('control',q),('gated',n)]:requests[case+'-'+tag]=v;gold[case+'-'+tag]=gs[key]
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('保存済み7/8版が対照。比較は入れ子例の適用条件と引用を広げない指示1文だけ追加。固定8件各版1回、計16回直列。原文・候補・順序・Schema・モデル・設定は固定。期待値は採点のみ。8/8かつ退行なしの場合だけ43件へ進む。未達時は新しい案を別証拠フォルダで事前固定して検証し、今回の応答は再試行しない。本体採用なし。\n追加文: '+rule+'\n')
print('8 pairs frozen')
