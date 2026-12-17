# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-time-place-retention-rule-eight-ab-2026-11-27';out.mkdir(exist_ok=False)
sentence='修飾節内で時間表現と場所表現が同じ動作にかかる場合は、場所表現だけでなく時間表現も引用に残してください。'
sources=[('T1','candidate-selection-t1-location-time-factorial-2026-11-27','T1-place-1-main-1'),('B3','candidate-selection-b3-one-factor-lexical-2026-11-27','B3-baseline'),('B1','candidate-selection-location-time-heldout-three-2026-11-27','B1-place'),('B2','candidate-selection-location-time-heldout-three-2026-11-27','B2-place')]
suite=base/'candidate-selection-frozen-common-suite-2026-11-27';sq=json.loads((suite/'requests.json').read_text());sg=json.loads((suite/'expected.PRIVATE.json').read_text())
for case in ['I','M','F4','H1']:
 key=next(k for k,g in sg.items() if g['caseId']==case);sources.append((case,suite.name,key))
requests={};gold={};systems=set()
for case,folder,key in sources:
 p=base/folder;q=json.loads((p/'requests.json').read_text())[key];g=json.loads((p/'expected.PRIVATE.json').read_text())[key];n=copy.deepcopy(q);s=q['messages'][0]['content'];assert s.count('候補順に意味はありません。')==1 and sentence not in s;n['messages'][0]['content']=s.replace('候補順に意味はありません。',sentence+'候補順に意味はありません。');systems.add(s);assert n['messages'][0]['content'].replace(sentence,'')==s
 d=json.loads(q['messages'][1]['content']);assert d['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
 for tag,v in [('control',q),('rule',n)]:requests[case+'-'+tag]=v;gold[case+'-'+tag]=g
assert len(systems)==1
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('provenance.json',sources)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
src=base/'candidate-selection-b3-time-place-cross-2026-11-27'
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','provenance.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('時間場所保持1文追加AB。T1/B3の既知失敗例、B1/B2/I/M/F4/H1成功例の固定8件。各対照と比較1回、計16回直列。比較は選択基準の候補順の文の直前に指定1文を追加するだけ。他の全文・入力・候補順・モデル・設定・Schemaは同一。期待値は採点のみ。送信前にコードポイント範囲と同一systemを照合。8/8未達または既存成功例の退行で本体採用は保留。今回は既知例の予備比較で一般精度ではない。追加試行なし。追加文: '+sentence+'\n')
print('8 pairs frozen; exact one-sentence difference verified')
