# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');prior=base/'candidate-selection-b3-one-factor-lexical-2026-11-27';out=base/'candidate-selection-b3-time-place-cross-2026-11-27';out.mkdir(exist_ok=False)
qs=json.loads((prior/'requests.json').read_text());q=copy.deepcopy(qs['B3-place']);d=json.loads(q['messages'][1]['content']);assert d['quote']=='先週室内で使った道具を今日磨いた。';d['quote']=d['quote'].replace('先週','昨日',1);d['candidateQuotes'][0]=d['candidateQuotes'][0].replace('先週','昨日',1)
for c in d['candidateQuotes']:assert d['quote'].count(c)==1
for m in d['nounMentions']:assert d['quote'][m['start']:m['end']]==m['coreQuote']
q['messages'][1]['content']=json.dumps(d,ensure_ascii=False);q['format']['properties']['selectedQuote']['enum']=d['candidateQuotes'];g={'expectedQuote':'昨日室内で使った','expectedSpan':[0,8],'expectedRank':1};assert d['quote'][:8]==g['expectedQuote']
for f,v in [('requests.json',{'B3-yesterday-indoor':q}),('expected.PRIVATE.json',{'B3-yesterday-indoor':g})]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((prior/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('時間語先週/昨日×場所句庭で/室内での4通り。既存3条件は前フォルダの各1回の生応答を参照し再実行しない。未実行の昨日室内で使った道具を今日磨いた。だけを1回実行。原文・候補・対象位置・enumの語句対応以外は保存条件と同じ。期待値は採点のみ。2候補、時間表現保持候補1位。Unicodeコードポイント範囲を事前照合。これは異なる実行時点の局所診断であり、同一セッション4回測定・一般精度・本体改善とは扱わない。追加試行なし。\n')
print(d['quote'],d['candidateQuotes'],g)
