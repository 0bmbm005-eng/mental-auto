import pathlib,json,hashlib,subprocess,shutil
O=pathlib.Path(__file__).parent
D=pathlib.Path.cwd()/'docs/evidence/explicit-different-role-ab-2026-11-22'
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
texts={d['date']:d['content'] for d in read('input.json')['logs']};correction=texts['2026-11-02'].split('。',1)[1]
rows=[]
for name in ['A','B']:
 r=read(name+'-response.raw.json');v=json.loads(r['message']['content']);save(name+'-output.json',v)
 scope={'__file__':str(O/'structural-validator.py')};exec((O/'structural-validator.py').read_text(),scope);scope['validate'](v,read('schema.json'))
 quotes=[]
 for d in v['logs']:
  for kind,key in [('performedClaims','targetQuote'),('excludedClaims','claimQuote')]:
   for c in d[kind]:
    quotes.extend(q for q in [c[key]]+c['evidenceQuotes'] if not q or q not in texts.get(d['date'],''))
 days={d['date']:d for d in v['logs']};a=days['2026-11-01'];b=days['2026-11-02'];p=a['performedClaims'];later=b['performedClaims'];exc=b['excludedClaims']
 checks={'schema':not scope['errors'],'dates':sorted(d['date'] for d in v['logs'])==sorted(texts),'quotesExact':not quotes,'dictionaryForm':all(c['action']=='拭く' for d in v['logs'] for c in d['performedClaims']),'previousOnePreserved':len(p)==1 and p[0]['targetQuote']=='洗面所の鏡' and '洗面所の鏡を拭いた。' in p[0]['evidenceQuotes'],'laterExactlyOne':len(later)==1,'correctedTarget':len(later)==1 and later[0]['targetQuote']=='今日拭いた鏡','noOldActiveTarget':all('昨日と同じ' not in c['targetQuote'] for c in later),'correctionEvidence':len(later)==1 and correction in later[0]['evidenceQuotes'],'noNonperformed':not any(c['reason']=='nonperformed' for c in exc),'correctionNotRetracted':not any(c['reason']=='retracted' and ('この説明は誤り' in c['claimQuote'] or '今日拭いた鏡' in c['claimQuote'] or '別物だ' in c['claimQuote']) for c in exc),'normalCompletion':r.get('done') is True and r.get('done_reason')=='stop'}
 row={'trial':name,'newTrialCount':1,'checks':checks,'structuralErrors':scope['errors'],'quoteErrors':quotes,'excludedClaimsForSemanticReview':exc,'execution':{k:r.get(k) for k in ['model','created_at','done','done_reason','total_duration','load_duration','prompt_eval_count','prompt_eval_cached_count','eval_count']},'semanticReviewPending':True}
 save(name+'-evaluation.json',row);rows.append(row)
assert all(sha(O/n)==h for n,h in read('frozen-manifest.json').items())
assert all(pathlib.Path(p).is_file() and sha(pathlib.Path(p))==h for p,h in read('preservation-before.json').items())
(O/'status-after-before-save.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
assert (O/'status-before.txt').read_bytes()==(O/'status-after-before-save.txt').read_bytes()
save('preservation-result.json',{'existingFilesUnchanged':True,'frozenFilesUnchanged':True,'gitStatusUnchangedBeforeEvidenceSave':True})
print(json.dumps(rows,ensure_ascii=False,indent=2))
