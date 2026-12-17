"""Offline development regression; never sends input to a model."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
sys.path.insert(0, str(REPO / 'src/candidate_generation'))
import v11, v12

def spans(result):
    return {(c['quote'], c['start'], c['end']) for c in result['candidates']}

rows = []
for filename in ['ud-boundaries.json', 'ud-followup-boundaries.json']:
    fixture = json.loads((REPO / 'test/fixtures/candidate-selection' / filename).read_text())
    for row in fixture['cases']:
        value, gold = row['input'], row['expected']
        before, after = v11.generate(value), v12.generate(value)
        expected = tuple(gold[k] for k in ['quote', 'start', 'end'])
        assert spans(before) <= spans(after)
        assert len(after['candidates']) <= 8
        for c in after['candidates']:
            assert value['source'][c['start']:c['end']] == c['quote']
        if row.get('disposition') == 'review':
            assert after.get('reviewRequired') and not after['candidates']
        else:
            assert expected in spans(after), value['caseId']
        rows.append(dict(caseId=value['caseId'], before=expected in spans(before), after=expected in spans(after), review=after.get('reviewRequired', False)))
regression = []
for name in ['v6-development', 'cycle3-v6-heldout']:
    folder = REPO / 'docs/evidence/candidate-generation-iteration-2026-11-28' / name
    gold = json.loads((folder / 'expected.PRIVATE.json').read_text())
    for value in json.loads((folder / 'inputs.json').read_text()):
        accepted, actual = gold[value['caseId']]['accepted'], spans(v12.generate(value))
        passed = any(tuple(g[k] for k in ['quote', 'start', 'end']) in actual for g in accepted) if accepted else not actual
        assert passed, value['caseId']
        regression.append(dict(caseId=value['caseId'], passed=passed))
result = dict(version=v12.VERSION, developmentCases=len(rows), beforeCoverage=sum(r['before'] for r in rows), afterCoverage=sum(r['after'] for r in rows), reviews=sum(r['review'] for r in rows), syntheticRegressionCases=len(regression), syntheticRegressionPassed=sum(r['passed'] for r in regression), rows=rows, regression=regression,
              limitation='All 72 public projections are now development data. Candidate coverage is not model selection quality; review is not a correct extraction.')
(ROOT / 'generation-v12-summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k:v for k,v in result.items() if k not in ['rows','regression']}))
