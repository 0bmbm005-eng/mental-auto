import pathlib,json,hashlib,subprocess
O=pathlib.Path(__file__).parent
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
text=read('input.json')['logs'][0]['content'];correction=text.split('。',1)[1]
for name in ['A','B']:
 r=read(name+'-response.raw.json');v=json.loads(r['message']['content']);save(name+'-output.json',v)
 scope={'__file__':str(O/'structural-validator.py')};exec((O/'structural-validator.py').read_text(),scope);scope['validate'](v,read('schema.json'))
 days=v['logs'];cs=[c for d in days for c in d['candidates']];later=[c for c in cs if '今日拭いた' in c['evidenceQuote']];errors=[]
 for d in days:
  for c in d['candidates']:
   for key in ['targetQuote','evidenceQuote','actorQuote']:
    q=c[key]
    if key=='actorQuote' and q=='':continue
    if d['date']!='2026-11-02' or not q or q not in text:errors.append({'field':key,'quote':q})
 main={'modifiedTargetPreserved':any(c['targetQuote']=='今日拭いた鏡' for c in later),'noFollowingComparisonInTarget':bool(later) and all(not any(s in c['targetQuote'] for s in ['とは','別物','は昨日']) for c in later),'fullCorrectionEvidence':any(c['evidenceQuote']==correction for c in later)}
 separate={'candidateCount':len(cs),'expectedTwoMentions':len(cs)==2,'detectedActions':[c['action'] for c in cs],'actionDetectedPerCandidate':[c['action'] in ['拭いた','拭く'] and '拭いた' in c['evidenceQuote'] for c in cs],'modifierActionDetected':any(c['action'] in ['拭いた','拭く'] for c in later),'dictionaryForm':all(c['action']=='拭く' for c in cs) if cs else None,'initialTarget':any(c['targetQuote']=='昨日と同じ鏡' and '昨日と同じ鏡を拭いた' in c['evidenceQuote'] for c in cs),'actorsUnknown':bool(cs) and all(c['actor']=='不明' and c['actorQuote']=='' for c in cs)}
 common={'structure':not scope['errors'],'date':[d['date'] for d in days]==['2026-11-02'],'quotesExact':not errors,'normalCompletion':r.get('done') is True and r.get('done_reason')=='stop'}
 save(name+'-evaluation.json',{'trial':name,'runs':1,'main':main,'separate':separate,'common':common,'structureErrors':scope['errors'],'quoteErrors':errors,'semanticReviewPending':True,'execution':{k:r.get(k) for k in ['model','created_at','done','done_reason','total_duration','load_duration','prompt_eval_count','prompt_eval_cached_count','eval_count']}})
 print(name,json.dumps(v,ensure_ascii=False));print(json.dumps({'main':main,'separate':separate},ensure_ascii=False))
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
(O/'status-after-before-save.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
assert (O/'status-before.txt').read_bytes()==(O/'status-after-before-save.txt').read_bytes()
save('preservation-result.json',{'existingFilesUnchanged':True,'frozenFilesUnchanged':True,'statusUnchangedBeforeSave':True})
