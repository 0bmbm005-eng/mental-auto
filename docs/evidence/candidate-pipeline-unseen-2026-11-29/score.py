"""Offline scoring; no HTTP and no changes to annotations."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;E=ROOT.parent
sys.path.insert(0,str(E/'candidate-selection-position-id-model-forty-2026-11-28'))
import adapter_v2
def read(n):return json.loads((ROOT/n).read_text())
assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in read('pre-run-freeze.json')['files'].items())
gold=read('expected.PRIVATE.json');bound=read('bound.json');rows=[]
for r in read('generated.json'):
    cid=r['caseId'];g=gold[cid];request=bound[cid];adapter_v2.validate(request)
    row=dict(caseId=cid,candidateCount=len(r['candidates']),generationPass=any(all(c[k]==g[k] for k in g) for c in r['candidates']),selectionPass=False)
    try:
        response=read('responses/'+cid+'.response.raw.json')
        assert response['done'] is True and response.get('done_reason')=='stop','Incomplete response'
        decoded=adapter_v2.decode(request,response['message']['content'])
        row.update(selection=decoded,selectionPass=decoded['selectedQuote']==g['quote'] and decoded['start']==g['start'] and decoded['end']==g['end'])
    except Exception as error:row['error']=str(error)
    rows.append(row)
summary=dict(cases=len(rows),generationPass=sum(r['generationPass'] for r in rows),selectionPass=sum(r['selectionPass'] for r in rows),multipleCandidates=sum(r['candidateCount']>1 for r in rows),multipleCandidateSelectionPass=sum(r['selectionPass'] for r in rows if r['candidateCount']>1),failed=[r['caseId'] for r in rows if not(r['generationPass'] and r['selectionPass'])],freezeVerified=True,rows=rows)
if '--write' in sys.argv:
    (ROOT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='rows'},ensure_ascii=False))
