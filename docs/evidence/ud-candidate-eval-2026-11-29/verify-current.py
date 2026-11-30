"""Regenerate current coverage; original pre-run freezes/results are never overwritten."""
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[2]/'src/candidate_generation'))
import v10
def load(p):return json.loads(p.read_text())
def score(inputs,gold):
    rows=[]
    for x in inputs:
        r=v10.generate(x); expected=gold[x['caseId']]
        accepted=expected.get('accepted',[expected])
        spans={(c['quote'],c['start'],c['end']) for c in r['candidates']}
        ok=any((g['quote'],g['start'],g['end']) in spans for g in accepted) if accepted else not spans
        rows.append(dict(caseId=x['caseId'],passed=ok,candidateCount=len(spans)))
    return dict(cases=len(rows),passed=sum(r['passed'] for r in rows),rows=rows)
sets={}
for name in ['v6-development','cycle3-v6-heldout']:
    p=ROOT.parent/'candidate-generation-iteration-2026-11-28'/name
    sets[name]=score(load(p/'inputs.json'),load(p/'expected.PRIVATE.json'))
for name in ['.','heldout','heldout-next','final-heldout']:
    p=ROOT/name;sets['UD-'+name]=score(load(p/'inputs.json'),load(p/'expected.PRIVATE.json'))
result=dict(version=v10.VERSION,sets=sets)
(ROOT/'current-coverage.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:{a:v[a] for a in ['cases','passed']} for k,v in sets.items()}))
