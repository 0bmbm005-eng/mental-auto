import pathlib,json,hashlib,subprocess
O=pathlib.Path(__file__).parent
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=read('response.raw.json');v=json.loads(r['message']['content']);save('output.json',v)
scope={'__file__':str(O/'structural-validator.py')};exec((O/'structural-validator.py').read_text(),scope);scope['validate'](v,read('schema.json'))
text=read('input.json')['logs'][0]['content'];days=v['logs'];cs=[c for d in days for c in d['candidates']]
quoteErrors=[]
for c in cs:
 for key in ['targetQuote','evidenceQuote','actorQuote']:
  q=c[key]
  if key=='actorQuote' and q=='':continue
  if not q or q not in text:quoteErrors.append({'field':key,'quote':q})
checks={'structure':not scope['errors'],'date':[d['date'] for d in days]==['2026-11-02'],'modifierCandidate':any(c['action']=='拭く' and c['targetQuote']=='今日拭いた鏡' and '今日拭いた鏡' in c['evidenceQuote'] for c in cs),'initialCandidate':any(c['action']=='拭く' and c['targetQuote']=='昨日と同じ鏡' and '昨日と同じ鏡を拭いた' in c['evidenceQuote'] for c in cs),'quotesExact':not quoteErrors,'actorsUnknown':bool(cs) and all(c['actor']=='不明' and c['actorQuote']=='' for c in cs),'actions':bool(cs) and all(c['action']=='拭く' for c in cs),'normalCompletion':r.get('done') is True and r.get('done_reason')=='stop'}
save('evaluation.json',{'diagnosticTrials':1,'candidateCount':len(cs),'checks':checks,'structuralErrors':scope['errors'],'quoteErrors':quoteErrors,'semanticReviewPending':True,'execution':{k:r.get(k) for k in ['model','created_at','done','done_reason','total_duration','load_duration','prompt_eval_count','prompt_eval_cached_count','eval_count']},'notComparableToPriorAB':True})
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
(O/'status-after-before-save.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
assert (O/'status-before.txt').read_bytes()==(O/'status-after-before-save.txt').read_bytes()
save('preservation-result.json',{'existingFilesUnchanged':True,'frozenFilesUnchanged':True,'statusUnchangedBeforeSave':True})
print(json.dumps(v,ensure_ascii=False,indent=2));print(json.dumps(checks,ensure_ascii=False,indent=2))
