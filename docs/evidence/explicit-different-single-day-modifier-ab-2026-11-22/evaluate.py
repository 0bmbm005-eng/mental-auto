import pathlib,json,hashlib,subprocess
O=pathlib.Path(__file__).parent
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
text=read('input.json')['logs'][0]['content'];correction=text.split('。',1)[1]
for name in ['A','B']:
 r=read(name+'-response.raw.json');v=json.loads(r['message']['content']);save(name+'-output.json',v)
 scope={'__file__':str(O/'structural-validator.py')};exec((O/'structural-validator.py').read_text(),scope);scope['validate'](v,read('schema.json'))
 days=v['logs'];p=[c for d in days for c in d['performedClaims']];exc=[c for d in days for c in d['excludedClaims']];errors=[]
 for d in days:
  for kind,key in [('performedClaims','targetQuote'),('excludedClaims','claimQuote')]:
   for c in d[kind]:
    errors.extend(q for q in [c[key]]+c['evidenceQuotes'] if d['date']!='2026-11-02' or not q or q not in text)
 checks={'structure':not scope['errors'],'exactDate':[d['date'] for d in days]==['2026-11-02'],'performedOne':len(p)==1,'target':len(p)==1 and p[0]['targetQuote']=='今日拭いた鏡','action':all(c['action']=='拭く' for c in p) if p else None,'correctionEvidence':len(p)==1 and correction in p[0]['evidenceQuotes'],'quotesExact':not errors,'correctionNotRetracted':not any(c['reason']=='retracted' and ('この説明は誤り' in c['claimQuote'] or '今日拭いた鏡' in c['claimQuote'] or '別物だ' in c['claimQuote']) for c in exc),'noNonperformed':not any(c['reason']=='nonperformed' for c in exc),'normalCompletion':r.get('done') is True and r.get('done_reason')=='stop'}
 save(name+'-evaluation.json',{'trial':name,'runs':1,'checks':checks,'quoteErrors':errors,'structuralErrors':scope['errors'],'excludedForSemanticReview':exc,'semanticReviewPending':True,'execution':{k:r.get(k) for k in ['model','created_at','done','done_reason','total_duration','load_duration','prompt_eval_count','prompt_eval_cached_count','eval_count']}})
 print(name,json.dumps(v,ensure_ascii=False));print(json.dumps(checks,ensure_ascii=False))
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
(O/'status-after-before-save.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
assert (O/'status-before.txt').read_bytes()==(O/'status-after-before-save.txt').read_bytes()
save('preservation-result.json',{'existingFilesUnchanged':True,'frozenFilesUnchanged':True,'statusUnchangedBeforeSave':True})
