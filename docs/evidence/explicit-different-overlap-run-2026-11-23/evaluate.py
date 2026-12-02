import pathlib,json,hashlib,subprocess
O=pathlib.Path(__file__).parent
R=pathlib.Path.cwd()
def read(n):return json.loads((O/n).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=read('response.raw.json');v=json.loads(r['message']['content']);save('output.json',v)
scope={'__file__':str(O/'structural-validator.py')};exec((O/'structural-validator.py').read_text(),scope);scope['validate'](v,read('request.json')['format'])
sources={s['sourceId']:s for s in read('stage1.quotes.actual.json')['sources']};expected={c['sourceId']:c for c in read('expected-before.proposed.json')['candidatesUnordered']};cs=v.get('candidates',[])
checks={'schema':not scope['errors'],'normalCompletion':r.get('done') is True and r.get('done_reason')=='stop','candidateCountTwo':len(cs)==2,'sourceIdsOnceEach':sorted(c.get('sourceId','') for c in cs)==['s1','s2']}
rows=[];restored=[]
for c in cs:
 sid=c.get('sourceId');s=sources.get(sid,{});e=expected.get(sid,{});mods=c.get('modifierQuotes',[]);target=''.join(mods)+c.get('coreQuote','');quote=s.get('quote','')
 fields=[c.get('coreQuote',''),c.get('actionQuote','')]+mods+([c['actorQuote']] if c.get('actorQuote') else [])
 row={'sourceId':sid,'coreCorrect':c.get('coreQuote')==e.get('coreQuote'),'modifiersCoverExpectedRange':''.join(mods)==''.join(e.get('modifierQuotes',[])) and bool(mods),'allQuotesExact':all(q and q in quote for q in fields),'actionOriginalCorrect':c.get('actionQuote')==e.get('actionQuote'),'dictionaryFormCorrect':c.get('action')==e.get('action'),'actorUnknown':c.get('actor')=='不明' and c.get('actorQuote')=='','restoredTargetExpected':target==read('expected-before.proposed.json')['restoredTargets'].get(sid),'restoredTargetContinuous':bool(target) and target in quote}
 rows.append(row);restored.append({'candidate':c,'source':s,'targetFromReturnedQuotesOnly':target,'candidateFormat':{'date':s.get('date'),'targetQuote':target,'action':c.get('action'),'evidenceQuote':quote,'actor':c.get('actor'),'actorQuote':c.get('actorQuote')},'finalPerformedClaimsConversion':'未実施。撤回・有効性・統合未判定'})
checks['allCandidateChecks']=bool(rows) and all(all(v for k,v in row.items() if k!='sourceId') for row in rows)
save('stage2-evaluation.json',{'checks':checks,'candidateChecks':rows,'schemaErrors':scope['errors'],'mechanicalPass':all(checks.values()),'semanticReview':'REPORT.txt参照。文字列一致と意味レビューは区別。','execution':{k:r.get(k) for k in ['model','created_at','done','done_reason','total_duration','load_duration','prompt_eval_count','eval_count']}})
save('resolved-evidence.json',restored)
print(json.dumps(v,ensure_ascii=False,indent=2));print(json.dumps(checks,ensure_ascii=False,indent=2));print(json.dumps(rows,ensure_ascii=False,indent=2))
