import pathlib,json,hashlib,copy
p=pathlib.Path(__file__).resolve().parent;b=p.parent
def load(d,f):return json.loads((d/f).read_text())
for f,h in load(p,'frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h,f
original={x['sourceId']:x for x in load(p,'inputs.json')};gold=load(p,'expected.PRIVATE.json');runGold=load(p,'expected-for-run.PRIVATE.json');primary=load(p,'requests.json');fallback=load(p,'fallback-requests.json');chains=load(p,'chains.json')
base=b/'candidate-selection-direct-adjacency-fallback-full-2026-11-28';basePrimary=next(iter(load(base,'requests.json').values()));baseRole=next(iter(load(base,'fallback-requests.json').values()))
templates=load(b/'candidate-selection-prefilter-single-ten-ab-2026-11-28','requests.json')
def settings(q):return {k:v for k,v in q.items() if k not in ['messages','format']}
checks=[]
assert len(primary)==len(fallback)==len(original)==20
for k,q in primary.items():
 r=fallback[k];inp=json.loads(q['messages'][1]['content']);c=inp['sourceId'];raw=original[c]
 assert q['messages'][1:]==r['messages'][1:] and settings(q)==settings(r)==settings(basePrimary)==settings(baseRole)
 actual=copy.deepcopy(inp);pairs=actual.pop('prefixComparisons');assert actual==raw
 assert set(inp)=={'sourceId','quote','nounMentions','selectionTargetId','spanConvention','candidateQuotes','prefixComparisons'}
 route='I-single' if any('、' in x for x in inp['candidateQuotes']) else 'A1-single'
 assert q['messages'][0]==templates[route]['messages'][0]
 assert q['format']['properties']['selectedQuote']['enum']==raw['candidateQuotes']
 assert r['messages'][0]['content'].split('出力JSON Schema:\n')[0]==baseRole['messages'][0]['content'].split('出力JSON Schema:\n')[0]
 chain=chains[c];target=next(m for m in inp['nounMentions'] if m['mentionId']==inp['selectionTargetId'])
 for m in inp['nounMentions']:assert inp['quote'][m['start']:m['end']]==m['coreQuote']
 for s in inp['candidateQuotes']:assert inp['quote'].count(s)==1
 assert chain==sorted([s for s in inp['candidateQuotes'] if inp['quote'].index(s)+len(s)==target['start']],key=len,reverse=True)
 assert len(pairs)==len(chain)-1 and r['format']['properties']['prefixRoles']['minItems']==len(pairs)==r['format']['properties']['prefixRoles']['maxItems']
 for i,pair in enumerate(pairs):assert pair=={'pairIndex':i+1,'longerQuote':chain[i],'shorterQuote':chain[i+1],'extraPrefix':chain[i][:-len(chain[i+1])]}
 g=gold[c];assert runGold[k]==g and inp['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote'] and inp['candidateQuotes'][g['expectedRank']-1]==g['expectedQuote']
 checks.append({'caseId':c,'inputAndCandidateOrderPreserved':True,'primaryAndFallbackInputIdentical':True,'modelAndSettingsMatchFrozenMethod':True,'codepointSpansVerified':True,'expectedAnswerOnlyInScoring':True,'candidateCount':len(inp['candidateQuotes']),'rolePairCount':len(pairs)})
(p/'preflight.json').write_text(json.dumps({'cases':20,'allVerified':True,'inferenceSentByThisCheck':False,'checks':checks},ensure_ascii=False,indent=2)+'\n')
print('20/20 preflight verified; no HTTP requests')
