# coding: utf-8
import pathlib,json,copy,hashlib,itertools
p=pathlib.Path(__file__).resolve().parent;b=p.parent;src=b/'candidate-selection-structural-fallback-common43-2026-11-28';q=json.loads((src/'requests.json').read_text())['C038'];g=json.loads((src/'expected.PRIVATE.json').read_text())['C038'];d=json.loads(q['messages'][1]['content']);requests={};fallback={};gold={};changes=[]
for label,old,new in [('original','',''),('time','昨夜','昨日'),('verb','届ける','使う'),('noun','荷物','道具')]:
 n=copy.deepcopy(q);nd=copy.deepcopy(d)
 if old:
  nd['quote']=nd['quote'].replace(old,new);nd['candidateQuotes']=[x.replace(old,new) for x in nd['candidateQuotes']]
  for m in nd['nounMentions']:
   m['coreQuote']=m['coreQuote'].replace(old,new);m['start']=nd['quote'].index(m['coreQuote']);m['end']=m['start']+len(m['coreQuote'])
 n['messages'][1]['content']=json.dumps(nd,ensure_ascii=False);n['format']['properties']['rankedQuotes']['items']['enum']=nd['candidateQuotes'];requests[label]=n;f=copy.deepcopy(n);f['format']['properties']['rankedQuotes']['enum']=[list(x) for x in itertools.permutations(nd['candidateQuotes'])];fallback[label]=f;expected=g['expectedQuote'].replace(old,new) if old else g['expectedQuote'];start=nd['quote'].index(expected);gold[label]={'expectedQuote':expected,'expectedSpan':[start,start+len(expected)],'expectedRank':nd['candidateQuotes'].index(expected)+1};assert nd['quote'][start:start+len(expected)]==expected;changes.append({'condition':label,'changedLexemeFrom':old,'changedLexemeTo':new,'source':nd['quote'],'candidates':nd['candidateQuotes'],'note':'Input diagnosis, not a prompt/accuracy fix'})
for f,v in [('requests.json',requests),('fallback-requests.json',fallback),('expected.PRIVATE.json',gold),('changes.json',changes)]: (p/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','selection-guard.mjs','report.py']:(p/f).write_bytes((src/f).read_bytes())
(p/'run-temporary.py').write_bytes((b/'candidate-selection-structural-fallback-nine-2026-11-28'/'run-temporary.py').read_bytes())
(p/'DESIGN.txt').write_text('T3原文と時間語だけ昨夜から昨日、動詞だけ届けるから使う、対象名詞だけ荷物から道具の4条件。ケース固有の原文/候補/対象位置/enumは語彙変化に合わせ、候補順/既存指示/Schema型/モデル/生成設定/2段処理は固定。全条件と期待値を送信前固定、コードポイント照合。各処理1回、最大8リクエスト。形式不正時のみ事前固定の第2段を1回使い、意味正誤では追加送信しない。期待値は採点専用。原文の語彙を変える切分けであり、精度改善や一般因果の証明ではない。結果差替え/第2段後再試行/補正なし。本体/通常設定/commit/push変更なし。一時サーバー停止。\n');(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','fallback-requests.json','expected.PRIVATE.json','selection-guard.mjs','DESIGN.txt']},indent=2)+'\n');print('T3 original and three one-lexeme variants frozen')
