"""Generation uses only frozen source/target; scoring is separate."""
import copy, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent; E=ROOT.parent
sys.path.insert(0,str(E/'candidate-generation-iteration-2026-11-28'))
sys.path.insert(0,str(E/'candidate-selection-position-id-model-forty-2026-11-28'))
import v6, adapter_v2
def save(n,v): (ROOT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
freeze=json.loads((ROOT/'freeze.json').read_text())
assert all(hashlib.sha256((E/n).read_bytes()).hexdigest()==h for n,h in freeze['files'].items())
assert not (ROOT/'generated.json').exists()
inputs=json.loads((ROOT/'inputs.json').read_text()); template=json.loads((ROOT/'template.json').read_text())
rows=[];requests={};bound={}
for value in inputs:
    out=v6.generate(value);rows.append(out)
    p={**value,'candidates':[{k:c[k] for k in ['candidateId','quote','start','end']} for c in out['candidates']]}
    request=adapter_v2.bind(p);bound[value['caseId']]=request
    if not p['candidates']:continue
    body=copy.deepcopy(template);body['messages'][1]['content']=json.dumps(request,ensure_ascii=False,separators=(',',':'))
    body['format']=adapter_v2.response_schema(request);requests[value['caseId']]=body
save('generated.json',rows);save('bound.json',bound);save('requests.json',requests)
print('Generated',len(rows),'inputs;',len(requests),'selection requests')
