# coding: utf-8
import pathlib,json,hashlib,copy
O=pathlib.Path(__file__).resolve().parent; P=O.with_name('candidate-selection-frozen-common-suite-2026-11-27')
req=json.loads((P/'requests.json').read_text()); gold=json.loads((P/'expected.PRIVATE.json').read_text()); requests={}; expected={}; audit=[]
for key,q in req.items():
 d=json.loads(q['messages'][1]['content']); target=next(n for n in d['nounMentions'] if n['mentionId']==d['selectionTargetId']); old=d['candidateQuotes']; keep=[c for c in old if d['quote'].index(c)+len(c)==target['start']]
 # No expected value is used to construct the filter.
 assert keep,(key,'no eligible candidate')
 g=gold[key]; assert g['expectedQuote'] in keep,(key,'gold lost')
 audit.append({'suiteId':key,'caseId':g['caseId'],'before':old,'after':keep,'changed':old!=keep,'goldRetained':True})
 if old==keep:continue
 requests[key+'-control']=q; expected[key+'-control']=g
 n=copy.deepcopy(q); d['candidateQuotes']=keep; n['messages'][1]['content']=json.dumps(d,ensure_ascii=False);n['format']['properties']['selectedQuote']['enum']=keep
 requests[key+'-adjacent']=n; expected[key+'-adjacent']={**g,'expectedRank':keep.index(g['expectedQuote'])+1}
for name,data in [('requests.json',requests),('expected.PRIVATE.json',expected),('preflight.json',audit)]: (O/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
(O/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((O/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','preflight.json']},indent=2)+'\n')
for f in ['run-temporary.py','benchmark.mjs']: (O/f).write_bytes((O.with_name('candidate-selection-canonical-unseen-eight-2026-11-27')/f).read_bytes())
print(json.dumps({'checked':len(audit),'changed':[x for x in audit if x['changed']],'requests':len(requests)},ensure_ascii=False,indent=2))
