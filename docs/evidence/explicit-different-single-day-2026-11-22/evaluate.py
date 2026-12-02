import pathlib,json,hashlib,subprocess,shutil
O=pathlib.Path(__file__).parent;D=pathlib.Path.cwd()/'docs/evidence/explicit-different-single-day-2026-11-22'
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=read('response.raw.json');v=json.loads(r['message']['content']);save('output.json',v)
scope={'__file__':str(O/'structural-validator.py')};exec((O/'structural-validator.py').read_text(),scope);scope['validate'](v,read('schema.json'))
text=read('input.json')['logs'][0]['content'];correction=text.split('。',1)[1];days=v['logs'];p=[c for d in days for c in d['performedClaims']];exc=[c for d in days for c in d['excludedClaims']]
quotes=[]
for d in days:
 for kind,key in [('performedClaims','targetQuote'),('excludedClaims','claimQuote')]:
  for c in d[kind]:
   quotes.extend(q for q in [c[key]]+c['evidenceQuotes'] if d['date']!='2026-11-02' or not q or q not in text)
checks={'structure':not scope['errors'],'singleInputDateOnly':[d['date'] for d in days]==['2026-11-02'],'performedCountOne':len(p)==1,'correctTarget':len(p)==1 and p[0]['targetQuote']=='今日拭いた鏡','dictionaryAction':all(c['action']=='拭く' for c in p),'correctionEvidence':len(p)==1 and correction in p[0]['evidenceQuotes'],'quotesExact':not quotes,'correctionNotRetracted':not any(c['reason']=='retracted' and ('この説明は誤り' in c['claimQuote'] or '今日拭いた鏡' in c['claimQuote'] or '別物だ' in c['claimQuote']) for c in exc),'noNonperformed':not any(c['reason']=='nonperformed' for c in exc),'normalCompletion':r.get('done') is True and r.get('done_reason')=='stop'}
save('evaluation.json',{'diagnosticTrials':1,'checks':checks,'structureErrors':scope['errors'],'quoteErrors':quotes,'excludedForSemanticReview':exc,'semanticReviewPending':True,'notDirectlyComparableToAB':True,'notImprovementEvidence':True,'execution':{k:r.get(k) for k in ['model','created_at','done','done_reason','total_duration','load_duration','prompt_eval_count','prompt_eval_cached_count','eval_count']}})
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
(O/'status-after-before-save.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
assert (O/'status-before.txt').read_bytes()==(O/'status-after-before-save.txt').read_bytes()
save('preservation-result.json',{'existingFileHashesUnchanged':True,'frozenFilesUnchanged':True,'gitStatusUnchangedBeforeSave':True})
print(json.dumps(v,ensure_ascii=False,indent=2));print(json.dumps(checks,ensure_ascii=False,indent=2))
