# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');src=base/'candidate-selection-time-place-example-eight-ab-2026-11-28';out=base/'candidate-selection-nested-example-eight-ab-2026-11-28';out.mkdir(exist_ok=False);qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text())
example='例：原文「先月買った箱に入っていた写真を今朝整理した。」の対象「写真」について、候補が「箱に入っていた」「先月買った箱に入っていた」の場合は「先月買った箱に入っていた」を選びます。「先月買った」は箱を限定し、その箱に入っていたことが写真を限定するため、入れ子の修飾全体を残します。'
requests={};gold={}
for key,q in qs.items():
 if not key.endswith('-example'):continue
 case=key.split('-')[0];n=copy.deepcopy(q);s=q['messages'][0]['content'];assert example not in s and s.count('候補順に意味はありません。')==1;n['messages'][0]['content']=s.replace('候補順に意味はありません。',example+'候補順に意味はありません。');a=copy.deepcopy(n);a['messages'][0]['content']=a['messages'][0]['content'].replace(example,'');assert a==q
 d=json.loads(q['messages'][1]['content']);g=gs[key];assert d['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
 for tag,v in [('control',q),('nested',n)]:requests[case+'-'+tag]=v;gold[case+'-'+tag]=g
assert len(requests)==16
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('前回の時間場所例示追加版を対照とし、別語彙の入れ子修飾例を1つだけsystemの候補順の文の直前に追加。T1/T2/B3/I/M/F4/H1/B1の固定8件。各版各1回、計16回直列。入力・候補文言・順序・対象ID・Schema・モデル・生成設定は固定。期待値は採点のみ。引用範囲を送信前コードポイント照合。例示の語彙は評価対象と異なり、正解例は2位に配置。T2は既存の入れ子修飾全体を含む採点方針を維持。8/8未達または退行時は全43件へ進めず採用保留。各条件1回の既知例で一般精度の証明ではない。追加試行・本体変更なし。\n追加例: '+example+'\n')
print('8 pairs frozen; exact additional example difference verified')
