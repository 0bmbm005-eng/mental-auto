# coding: utf-8
import pathlib,json
p=pathlib.Path(__file__).resolve().parent;src=p.with_name('candidate-selection-main-time-example-placement-ten-2026-11-28');qs=json.loads((src/'requests.json').read_text());fs=json.loads((src/'fallback-requests.json').read_text());rows=json.loads((src/'results.json').read_text());assert len(rows)==30;by={x['variant']:x for x in rows};out=[]
for key,q in qs.items():
 if not key.endswith('-control'):continue
 case=key.rsplit('-',1)[0];d=json.loads(q['messages'][1]['content']);hasComma=any('、' in s for s in d['candidateQuotes']);arm='late' if hasComma else 'control';chosen=case+'-'+arm;out.append({'caseId':case,'candidateContainsComma':hasComma,'sourceVariant':chosen,'selection':by[chosen].get('selection'),'pass':by[chosen]['pass']})
s={'pass':sum(x['pass'] for x in out),'total':len(out),'newInferenceRequests':0,'note':'Design-seen responses composed offline by an input-only rule. Not new accuracy evidence. Original condition scores are unchanged.','rows':out};(p/'offline-design-audit.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'offlinePass':s['pass'],'total':s['total'],'newInferenceRequests':0}))
