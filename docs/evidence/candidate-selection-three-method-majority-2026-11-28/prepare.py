# coding: utf-8
import pathlib,json,copy,hashlib,collections
p=pathlib.Path(__file__).resolve().parent;base=p.parent
sources=[('word','candidate-selection-nested-example-eight-ab-2026-11-28','nested'),('short','candidate-selection-short-example-explanations-eight-2026-11-28','short-both'),('id','candidate-selection-candidate-id-eight-ab-2026-11-28','id')]
sourceData={};historical=[];hashes={}
for mode,folder,suffix in sources:
 f=base/folder;sourceData[mode]={'requests':json.loads((f/'requests.json').read_text()),'rows':{x['caseId']:x for x in json.loads((f/'results.json').read_text()) if x['variant'].endswith('-'+suffix)},'gold':json.loads((f/'expected.PRIVATE.json').read_text()),'suffix':suffix,'folder':folder}
 hashes[str((f/'results.json').resolve())]=hashlib.sha256((f/'results.json').read_bytes()).hexdigest()
for case in ['T1','T2','B3','I','M','F4','H1','B1']:
 votes=[];observed=[]
 for mode,f in sourceData.items():
  r=f['rows'][case];s=r.get('selection');votes.append(s['selectedQuote'] if s and not r.get('error') else None);observed.append({'mode':mode,'variant':r['variant'],'source':f['folder'],'selection':s})
 counts=collections.Counter(x for x in votes if x is not None);selected=counts.most_common(1)[0][0] if counts and counts.most_common(1)[0][1]>=2 else None;g=sourceData['word']['gold'][case+'-nested'];q=sourceData['word']['requests'][case+'-nested'];d=json.loads(q['messages'][1]['content']);at=d['quote'].index(selected) if selected else None;span=[at,at+len(selected)] if selected else None
 historical.append({'caseId':case,'votes':observed,'selectedQuote':selected,'span':span,'pass':selected==g['expectedQuote'] and span==g['expectedSpan']})
assert all(x['pass'] for x in historical),'Historical majority failed; do not proceed'
# Freeze genuinely new inputs before any inference. Gold is stored separately.
cases=[('EN1','昨日、明日使う予定だった工具を作業台に置いた。','工具',['昨日、明日使う予定だった','明日使う予定だった','使う予定だった'],'明日使う予定だった'),('EN2','今朝、昨夜読む予定だった冊子を鞄に入れた。','冊子',['今朝、昨夜読む予定だった','昨夜読む予定だった','読む予定だった'],'昨夜読む予定だった'),('EN3','先月納戸で見つけた古い地図を今日整理した。','地図',['先月納戸で見つけた古い','納戸で見つけた古い','古い'],'先月納戸で見つけた古い'),('EN4','先日修理した箱に入っていた鍵を今朝取り出した。','鍵',['箱に入っていた','先日修理した箱に入っていた','入っていた'],'先日修理した箱に入っていた')]
requests={};gold={};pre=[]
for case,quote,noun,candidates,right in cases:
 start=quote.index(noun);data={'sourceId':case,'quote':quote,'nounMentions':[{'mentionId':case.lower()+'001','coreQuote':noun,'start':start,'end':start+len(noun)}],'spanConvention':'quote先頭を0とするUnicodeコードポイント単位、startを含みendを含まない','selectionTargetId':case.lower()+'001','candidateQuotes':candidates};assert quote[start:start+len(noun)]==noun
 for text in candidates:assert quote.count(text)==1,(case,text)
 at=quote.index(right);g={'expectedQuote':right,'expectedSpan':[at,at+len(right)],'expectedRank':candidates.index(right)+1};gold[case]=g;pre.append({'caseId':case,'input':data,'expected':g})
 for mode,f in sourceData.items():
  q=copy.deepcopy(next(v for k,v in f['requests'].items() if k.endswith('-'+f['suffix'])))
  if mode=='id':
   d={k:v for k,v in data.items() if k!='candidateQuotes'};d['candidates']=[{'candidateId':'candidate_'+str(i+1),'quote':text} for i,text in enumerate(candidates)];q['format']['properties']['selectedCandidateId']['enum']=[x['candidateId'] for x in d['candidates']];s=q['messages'][0]['content'];pos=s.index('出力JSON Schema:');q['messages'][0]['content']=s[:pos]+'出力JSON Schema:\n'+json.dumps(q['format'],ensure_ascii=False,indent=2)
  else:d=data;q['format']['properties']['selectedQuote']['enum']=candidates
  q['messages'][1]['content']=json.dumps(d,ensure_ascii=False);requests[case+'-'+mode]=q
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('historical-eight.json',historical),('historical-source-hashes.json',hashes),('new-cases.PRIVATE.json',pre)]: (p/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(p/'run-temporary.py').write_bytes((base/sources[-1][1]/'run-temporary.py').read_bytes())
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','new-cases.PRIVATE.json']},indent=2)+'\n')
(p/'DESIGN.txt').write_text('3方式word/short/idを事前固定し、同じ候補文字列を2方式以上が選んだ場合だけその候補を採用。全不一致/不正は不合格、正解による選択補正・追加試行・決選投票なし。既知8件は保存応答からの多数決で8/8、新規推論ではない。組合せを過去結果から選んだ開発評価で、過適合の可能性がある。次の新規4ケースを結果前に固定し、各方式1回・計12リクエスト直列。原文・候補文言/順序・モデル・生成設定は3方式共通、プロンプト/出力形式は各方式の固定保存版。期待値は採点のみ。コードポイント範囲照合。ID方式の埋込Schema enumは新規候補数に対応。全4件合格かつword成功例退行なしの場合だけ共通43件へ進み、不合格なら採用保留。3倍の通信コストを記録。本体変更なし。\n')
print('Historical majority 8/8 (saved responses only); new 4 cases / 12 requests frozen')
