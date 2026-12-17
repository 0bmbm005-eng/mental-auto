"""Offline development comparison. Original UD expectations and model responses stay intact."""
import datetime, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[2]
sys.path.insert(0,str(REPO/'src/candidate_generation'))
import v10, v11
fixture=REPO/'test/fixtures/candidate-selection/ud-boundaries.json'
values=json.loads(fixture.read_text())['cases']
def spans(result):return {(c['quote'],c['start'],c['end']) for c in result['candidates']}
rows=[]
for value in values:
    x,g=value['input'],value['expected'];before,after=v10.generate(x),v11.generate(x)
    expected=tuple(g[k] for k in ['quote','start','end'])
    rows.append(dict(caseId=x['caseId'],beforeCoverage=expected in spans(before),afterCoverage=expected in spans(after),
                     candidates=len(after['candidates']),reviewRequired=after.get('reviewRequired',False),reasonCode=after['reasonCode']))
    assert len(after['candidates'])<=8
    assert after.get('reviewRequired') or spans(before)<=spans(after)
    for c in after['candidates']:assert x['source'][c['start']:c['end']]==c['quote']
    if value.get('disposition')=='review':assert after.get('reviewRequired') and not after['candidates']
    else:assert expected in spans(after)
regression=[]
for name in ['v6-development','cycle3-v6-heldout']:
    p=REPO/'docs/evidence/candidate-generation-iteration-2026-11-28'/name
    gold=json.loads((p/'expected.PRIVATE.json').read_text())
    for x in json.loads((p/'inputs.json').read_text()):
        accepted=gold[x['caseId']]['accepted'];actual=spans(v11.generate(x))
        ok=any(tuple(g[k] for k in ['quote','start','end']) in actual for g in accepted) if accepted else not actual
        regression.append(dict(caseId=x['caseId'],passed=ok))
assert all(x['passed'] for x in regression)
summary=dict(timeUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),version=v11.VERSION,
             historicalRegression=dict(cases=len(regression),passed=sum(x['passed'] for x in regression)),
             udDevelopment=dict(cases=len(rows),beforeExactScopeCoverage=sum(x['beforeCoverage'] for x in rows),
                                afterExactScopeCoverage=sum(x['afterCoverage'] for x in rows),
                                reviewRequired=sum(x['reviewRequired'] for x in rows)),
             previousTwelve=dict(cases=12,beforeCoverage=sum(x['beforeCoverage'] for x in rows[-12:]),afterCoverage=sum(x['afterCoverage'] for x in rows[-12:])),
             limitations=['Development regression, not a blind or model-quality evaluation','Review is not an exact scope match or a corrected UD annotation'],rows=rows,regression=regression)
(ROOT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
paths=[fixture,Path(__file__),REPO/'src/index.ts',REPO/'src/candidate-pipeline.ts',REPO/'src/generate_candidates.py',REPO/'scripts/check-candidates.mjs',REPO/'scripts/check-candidate-scope.mjs']+list((REPO/'src/candidate_generation').glob('*.py'))
(ROOT/'implementation-hashes.json').write_text(json.dumps({str(p.relative_to(REPO)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2)+'\n')
print(json.dumps({k:summary[k] for k in ['historicalRegression','udDevelopment','previousTwelve']}))
