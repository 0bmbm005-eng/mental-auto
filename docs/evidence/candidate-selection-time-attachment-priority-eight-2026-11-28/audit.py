import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());qs=load('requests.json');fs=load('fallback-requests.json');diff=load('diff-check.json');rows=load('results.json');assert len(rows)==16
for d in diff:
 case=d['caseId'];a=qs[case+'-control'];b=copy.deepcopy(qs[case+'-reworded']);assert b['messages'][0]['content'].count(d['after'])==1;b['messages'][0]['content']=b['messages'][0]['content'].replace(d['after'],d['before'],1);assert a==b
for key,q in qs.items():
 f=copy.deepcopy(fs[key]);f['format']['properties']['rankedQuotes'].pop('enum');assert f==q
for r in rows:
 key=r['variant'];assert load(key+'/primary.request.json')==qs[key]
 stages=['primary','fallback'] if r['usedFallback'] else ['primary'];assert r['requestsSent']==len(stages)
 if r['usedFallback']:assert load(key+'/fallback.request.json')==fs[key]
 for stage in stages:
  raw=load(key+'/'+stage+'.response.raw.json');completion=load(key+'/'+stage+'.completion.json');assert completion['complete'] and raw['done'] is True and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512;assert (p/key/(stage+'.content.raw.txt')).read_text()==raw['message']['content']
result={'conditionsAudited':len(qs),'pairsWithOnlyOpeningSentenceChange':len(diff),'allSentBodiesMatchFrozenRequests':True,'allResponsesComplete':True,'allRawContentsPreserved':True,'newInferenceRequests':0}
(p/'integrity-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
