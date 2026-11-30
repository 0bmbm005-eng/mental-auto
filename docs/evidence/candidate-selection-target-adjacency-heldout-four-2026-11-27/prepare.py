# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');old=base/'candidate-selection-target-adjacency-filter-2026-11-27';out=base/'candidate-selection-target-adjacency-heldout-four-2026-11-27';out.mkdir(exist_ok=False)
template=list(json.loads((old/'requests.json').read_text()).values())[0]
cases=[('A1','昨日棚にあった箱を開けて、今朝玄関にあった箱を運んだ。','箱','昨日棚にあった','今朝玄関にあった','玄関にあった',None),('A2','昨夜机にあった本を読み、その後、今朝鞄にあった本を返した。','本','昨夜机にあった','今朝鞄にあった','鞄にあった','その後、今朝鞄にあった'),('A3','先週倉庫にあった椅子を磨き、昨日廊下にあった椅子を片付けた。','椅子','先週倉庫にあった','昨日廊下にあった','廊下にあった',None),('A4','昨日届いた荷物を開けて、それから、今朝届いた荷物を棚に置いた。','荷物','昨日届いた','今朝届いた','届いた','それから、今朝届いた')]
req={};gold={};fixed=[]
for cid,quote,noun,wrong,right,short,prefix in cases:
 # Choose unique shortened candidate; A4 has repeated 届いた, so use a distinct verb for the earlier noun before freezing.
 if cid=='A4':quote='昨日受け取った荷物を開けて、それから、今朝届いた荷物を棚に置いた。';wrong='昨日受け取った'
 start=quote.rindex(noun);end=start+len(noun);candidates=[wrong]+([prefix] if prefix else [])+[right,short]
 for c in candidates: assert quote.count(c)==1,(cid,c)
 data={'sourceId':cid,'quote':quote,'nounMentions':[{'mentionId':cid.lower()+'001','coreQuote':noun,'start':start,'end':end}],'spanConvention':'quote先頭を0とするUnicodeコードポイント単位、startを含みendを含まない','selectionTargetId':cid.lower()+'001','candidateQuotes':candidates}
 keep=[c for c in candidates if quote.index(c)+len(c)==start];assert right in keep
 span=[quote.index(right),quote.index(right)+len(right)];assert quote[slice(*span)]==right and quote[start:end]==noun
 for variant,cs in [('control',candidates),('adjacent',keep)]:
  q=copy.deepcopy(template);d=copy.deepcopy(data);d['candidateQuotes']=cs;q['messages'][1]['content']=json.dumps(d,ensure_ascii=False);q['format']['properties']['selectedQuote']['enum']=cs
  k=cid+'-'+variant;req[k]=q;gold[k]={'expectedQuote':right,'expectedSpan':span,'expectedRank':cs.index(right)+1}
 fixed.append({'caseId':cid,'input':data,'expectedQuote':right,'expectedSpan':span,'filteredCandidates':keep,'filteredExpectedRank':keep.index(right)+1})
for f,v in [('requests.json',req),('expected.PRIVATE.json',gold),('fixed-cases.PRIVATE.json',fixed)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((old/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','fixed-cases.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('新規4ケースを結果を見る前に固定。各対照・比較1回、8リクエスト直列、追加試行なし。期待値は採点のみ。比較は対象名詞直前で終わる候補に限定、候補順維持、Schema enumも対応。A2/A4は比較後も正解2位。主節の接続表現を含む過剰候補が1位に残る。全候補の原文内出現が一意、範囲はPython Unicodeコードポイント単位で照合。A4の準備中、短い候補が原文に重複するため先行動詞を受け取ったに変更してから固定。変更はモデル送信前。通常設定・本体変更なし。\n')
print(json.dumps(fixed,ensure_ascii=False,indent=2))
