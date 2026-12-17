# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;src=b/'candidate-selection-ranked-adjacency-guard-common43-2026-11-28';assert not (p/'requests.json').exists();load=lambda d,f:json.loads((d/f).read_text());template=next(iter(load(src,'requests.json').values()));inputs={};gold={};provenance={}
old=b/'candidate-selection-target-adjacency-heldout-four-2026-11-27';oq=load(old,'requests.json');og=load(old,'expected.PRIVATE.json')
for case in ['A1','A3']:inputs[case]=json.loads(oq[case+'-control']['messages'][1]['content']);gold[case]=og[case+'-control'];provenance[case]='saved known difficult input; not unseen'
old=b/'candidate-selection-punctuation-filter-safety-audit-2026-11-28';jq=load(old,'new-inputs.json');jg=load(old,'new-expected.PRIVATE.json')
for case in ['J1','J2']:inputs[case]=jq[case];gold[case]=jg[case];provenance[case]='saved comma counterexample; not unseen'
for case,text,noun,candidates,expected in [
 ('RGN1','昨夜机にあった封筒を開け、今朝棚にあった封筒をしまった。','封筒',['昨夜机にあった','棚にあった','今朝棚にあった'],'今朝棚にあった'),
 ('RGN2','先週倉庫で使った脚立を磨き、昨日玄関で使った脚立を片付けた。','脚立',['玄関で使った','先週倉庫で使った','昨日玄関で使った'],'昨日玄関で使った'),
 ('RGN3','昨日、明後日使う予定だった鍋を台所に置いた。','鍋',['昨日、明後日使う予定だった','使う予定だった','明後日使う予定だった'],'明後日使う予定だった'),
 ('RGN4','先月修理した箱に入っていた写真を今朝整理した。','写真',['箱に入っていた','先月修理した箱に入っていた','入っていた'],'先月修理した箱に入っていた')]:
 start=text.rindex(noun);inputs[case]={'sourceId':case,'quote':text,'nounMentions':[{'mentionId':case.lower(),'coreQuote':noun,'start':start,'end':start+len(noun)}],'spanConvention':'quote先頭を0とするUnicodeコードポイント単位、startを含みendを含まない','selectionTargetId':case.lower(),'candidateQuotes':candidates};a=text.index(expected);gold[case]={'expectedQuote':expected,'expectedSpan':[a,a+len(expected)],'expectedRank':candidates.index(expected)+1};provenance[case]='newly designed source, existing example structures reused; not generalization proof'
requests={}
for case,d in inputs.items():
 q=copy.deepcopy(template);q['messages'][1]['content']=json.dumps(d,ensure_ascii=False);schema=copy.deepcopy(q['format']);rank=schema['properties']['rankedQuotes'];rank['minItems']=rank['maxItems']=len(d['candidateQuotes']);rank['items']['enum']=d['candidateQuotes'];q['format']=schema;embedded=copy.deepcopy(schema);embedded['properties']['rankedQuotes']['items'].pop('enum');q['messages'][0]['content']=q['messages'][0]['content'].split('出力JSON Schema:')[0]+'出力JSON Schema:\n'+json.dumps(embedded,ensure_ascii=False,indent=2)+'\n';requests[case]=q;g=gold[case];assert d['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote'];assert all(d['quote'].count(x)==1 for x in d['candidateQuotes'])
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('fixed-inputs.json',inputs),('provenance.json',provenance)]: (p/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['run-temporary.py','selection-guard.mjs']:(p/f).write_bytes((src/f).read_bytes())
s=(src/'benchmark.mjs').read_text();old="if(!row.pass){save('early-stop.json',{failedRequest:variant,executed:rows.length,unrun:Object.keys(requests).slice(rows.length)});break;}";assert old in s;s=s.replace(old,'');(p/'benchmark.mjs').write_text(s)
(p/'DESIGN.txt').write_text('共通43件が全件合格した場合のみ実行。順位付け＋対象位置制約を変更しない。既知A1/A3、読点を含む並列修飾J1/J2、新規設計RGN1-4を固定し各1回計8回直列。結果で差替えなし。新規4文にも既存例文と同構造があるため一般化証明ではない。原文/候補順/期待値を事前固定しコードポイント照合。RGN1-3の正解は3位。期待値は採点のみ。正解に基づく選択補正/再試行なし。全候補の完全な順位配列を検証し対象位置で終わる最上位を選ぶ。読点で候補を除外しない。1件でも不合格なら採用しない。本体/通常設定/commit/push変更なし。一時サーバー停止。\n');(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','selection-guard.mjs','DESIGN.txt']},indent=2)+'\n');print('8 challenge inputs frozen; only run if common43 passes all')
