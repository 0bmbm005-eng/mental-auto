# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-time-place-example-eight-ab-2026-11-28';out.mkdir(exist_ok=False);src=base/'candidate-selection-event-time-two-stage-eight-ab-2026-11-27';controls=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text())
example='例：原文「一昨日倉庫で見つけた工具を今朝磨いた。」の対象「工具」について、候補が「倉庫で見つけた」「一昨日倉庫で見つけた」の場合は「一昨日倉庫で見つけた」を選びます。「一昨日」と「倉庫で」はともに工具を見つけた動作にかかり、「今朝」は磨いた時点です。'
requests={};gold={}
for key,q in controls.items():
 case=key.split('-')[0];n=copy.deepcopy(q);s=q['messages'][0]['content'];assert s.count('候補順に意味はありません。')==1 and example not in s;n['messages'][0]['content']=s.replace('候補順に意味はありません。',example+'候補順に意味はありません。');revert=copy.deepcopy(n);revert['messages'][0]['content']=revert['messages'][0]['content'].replace(example,'');assert revert==q
 d=json.loads(q['messages'][1]['content']);g=gs[case];assert d['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote'];assert '工具' not in d['quote']
 for tag,v in [('control',q),('example',n)]:requests[case+'-'+tag]=v;gold[case+'-'+tag]=g
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
old=base/'candidate-selection-time-place-retention-rule-eight-ab-2026-11-27'
for f in ['run-temporary.py','benchmark.mjs']:(out/f).write_bytes((old/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('時間と場所を含む修飾全体の選択例を1つ追加するAB。既知固定8件T1/T2/B3/I/M/F4/H1/B1、各版各1回・計16回直列。対照の選択指示・原文・対象ID・候補・順序・モデル・生成設定・Schemaは不変。比較ではsystemの候補順の文の直前に例示1文だけを追加。例示は評価対象と異なる語彙で時間保持候補を2位に配置。採点期待値は送信しない。コードポイント範囲と追加部分除去後の全リクエスト一致を事前照合。8/8未達または既存成功例の退行で本体採用を見送り、後続43件を実行しない。追加試行なし。追加した例示: '+example+'\n')
print('8 cases; 16 requests frozen; only added example differs')
