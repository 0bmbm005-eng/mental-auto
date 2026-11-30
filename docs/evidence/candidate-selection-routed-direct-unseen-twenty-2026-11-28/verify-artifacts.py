import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent
def load(f):return json.loads((p/f).read_text())
rows=load('results.json');qs=load('requests.json');fs=load('fallback-requests.json');gold=load('expected-for-run.PRIVATE.json');checks=[]
assert [r['variant'] for r in rows]==list(qs)[:len(rows)]
previousComplete=None
for row in rows:
 k=row['variant'];inp=json.loads(qs[k]['messages'][1]['content']);target=next(m for m in inp['nounMentions'] if m['mentionId']==inp['selectionTargetId']);trigger=p/k/'trigger.json'
 assert load(k+'/primary.request.json')==qs[k]
 assert row['caseId']==inp['sourceId'] and row['requestsSent']==1+int(row['usedFallback'])
 if previousComplete:assert previousComplete<=row['sendUtc']
 previousComplete=row['completeUtc']
 if trigger.exists():
  t=load(k+'/trigger.json');raw=load(k+'/primary.response.raw.json');v=json.loads(raw['message']['content']);start=inp['quote'].index(v['selectedQuote']);end=start+len(v['selectedQuote'])
  assert t['fallbackTriggered']==(end!=target['start']) and t['usesExpectedAnswer'] is False
  assert row['usedFallback']==t['fallbackTriggered']
 if row['usedFallback']:assert load(k+'/fallback.request.json')==fs[k]
 for stage in ['primary']+(['fallback'] if row['usedFallback'] else []):
  rawfile=p/k/(stage+'.response.raw.json')
  if rawfile.exists():
   raw=load(k+'/'+stage+'.response.raw.json');c=load(k+'/'+stage+'.completion.json')
   complete=c['status']==200 and raw.get('done') is True and raw.get('done_reason')=='stop' and 0<raw.get('prompt_eval_count',0)<32768 and raw.get('eval_count',4096)<4096
   assert c['complete']==complete
   if row['ok']:assert complete
  elif row['ok']:raise AssertionError('Missing response for successful selection')
 selection=row.get('selection');g=gold[k]
 assert inp['quote'][g['expectedSpan'][0]:g['expectedSpan'][1]]==g['expectedQuote']
 if row['ok']:
  primary=json.loads(load(k+'/primary.response.raw.json')['message']['content'])
  assert set(primary)=={'mentionId','selectedQuote'} and primary['mentionId']==inp['selectionTargetId']
  quote=primary['selectedQuote']
  if row['usedFallback']:
   role=json.loads(load(k+'/fallback.response.raw.json')['message']['content']);chain=load('chains.json')[k[:-6]]
   assert set(role)=={'mentionId','prefixRoles'} and role['mentionId']==inp['selectionTargetId']
   assert len(role['prefixRoles'])==len(chain)-1
   roles={r['pairIndex']:r['role'] for r in role['prefixRoles']}
   assert sorted(roles)==list(range(1,len(chain))) and all(v in ['modifier','main','connector'] for v in roles.values())
   chosen=next((i for i in range(len(chain)-1) if roles[i+1]=='modifier'),len(chain)-1);quote=chain[chosen]
  assert selection['selectedQuote']==quote and selection['mentionId']==inp['selectionTargetId']
  assert selection['end']==target['start'] and inp['quote'][selection['start']:selection['end']]==quote and selection['rank']==inp['candidateQuotes'].index(quote)+1
 assert row['pass']==bool(row['ok'] and selection and selection['selectedQuote']==g['expectedQuote'] and [selection['start'],selection['end']]==g['expectedSpan'])
 checks.append({'key':k,'verified':True,'requestsSent':row['requestsSent'],'fallbackUsed':row['usedFallback']})
(p/'artifact-verification.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n')
(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},ensure_ascii=False,indent=2)+'\n')
print('Verified',len(checks),'executed conditions')
