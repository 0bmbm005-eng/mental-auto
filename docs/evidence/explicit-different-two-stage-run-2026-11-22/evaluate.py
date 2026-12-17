import pathlib,json,hashlib,subprocess
O=pathlib.Path(__file__).parent
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=read('response.raw.json');v=json.loads(r['message']['content']);save('output.json',v)
scope={'__file__':str(O/'structural-validator.py')};exec((O/'structural-validator.py').read_text(),scope);scope['validate'](v,read('request.json')['format'])
cs=v['candidates'];sources={x['sourceId']:x for x in read('stage1.quotes.actual.json')['sources']};expected=read('expected-before.proposed.json')['expectedCandidatesUnordered'];quoteErrors=[];resolved=[]
for c in cs:
 s=sources.get(c['sourceId']);resolved.append({'candidate':c,'source':s})
 for k in ['targetQuote','actionQuote','actorQuote']:
  q=c[k]
  if k=='actorQuote' and q=='':continue
  if not s or not q or q not in s['quote']:quoteErrors.append({'sourceId':c['sourceId'],'field':k,'quote':q})
s2=[c for c in cs if c['sourceId']=='s2'];s1=[c for c in cs if c['sourceId']=='s1']
checks={'structure':not scope['errors'],'candidateCountTwo':len(cs)==2,'sourceIdsOnceEach':sorted(c['sourceId'] for c in cs)==['s1','s2'],'s1Target':len(s1)==1 and s1[0]['targetQuote']=='昨日と同じ鏡','s2TargetWithModifier':len(s2)==1 and s2[0]['targetQuote']=='今日拭いた鏡','s2NoComparisonInTarget':bool(s2) and all(not any(x in c['targetQuote'] for x in ['とは','別物','は昨日']) for c in s2),'actionDetected':bool(cs) and all(c['actionQuote']=='拭いた' for c in cs),'dictionaryForm':bool(cs) and all(c['action']=='拭く' for c in cs),'quotesExact':not quoteErrors,'actorUnknown':bool(cs) and all(c['actor']=='不明' and c['actorQuote']=='' for c in cs),'resolvedCorrectionQuote':len(s2)==1 and sources.get(s2[0]['sourceId'],{}).get('quote')==read('expected-before.proposed.json')['sources'][1]['quote'],'exactExpectedCandidates':sorted(cs,key=lambda x:json.dumps(x,sort_keys=True))==sorted(expected,key=lambda x:json.dumps(x,sort_keys=True)),'normalCompletion':r.get('done') is True and r.get('done_reason')=='stop'}
save('resolved-evidence.json',resolved)
save('stage2-evaluation.json',{'diagnosticRuns':1,'candidateCount':len(cs),'checks':checks,'structureErrors':scope['errors'],'quoteErrors':quoteErrors,'semanticReviewPending':True,'execution':{k:r.get(k) for k in ['model','created_at','done','done_reason','total_duration','load_duration','prompt_eval_count','prompt_eval_cached_count','eval_count']},'creditNote':'根拠本文は段階1が提供したもの。段階2ではsource紐付けを評価し、全文抽出能力の成功とはしない。'})
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
(O/'status-after-before-save.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
assert (O/'status-before.txt').read_bytes()==(O/'status-after-before-save.txt').read_bytes()
save('preservation-result.json',{'existingFilesUnchanged':True,'frozenFilesUnchanged':True,'statusUnchangedBeforeSave':True})
print(json.dumps(v,ensure_ascii=False,indent=2));print(json.dumps(checks,ensure_ascii=False,indent=2))
