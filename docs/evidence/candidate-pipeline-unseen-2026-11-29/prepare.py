"""Freeze new synthetic annotations before generation; no model calls."""
import copy, datetime, hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
E = ROOT.parent
GEN = E/'candidate-generation-iteration-2026-11-28'
OLD = E/'candidate-selection-position-id-model-forty-2026-11-28'
sys.path.insert(0, str(OLD))
import adapter_v2
def save(name, value):
    (ROOT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')
assert not (ROOT/'inputs.json').exists(), 'Never replace frozen cases'
# source, target, occurrence (zero based), expected modifier. Annotations are synthetic, not independent.
specs = [
 ('今日は、昨晩焼いた陶板を包んだ。','陶板',0,'昨晩焼いた'),
 ('私は今朝染めた手拭いを干した。','手拭い',0,'今朝染めた'),
 ('入口を開けて、先週届いた譜面を運んだ。','譜面',0,'先週届いた'),
 ('荷物を置いたあとで昨夜編んだ靴下を見せた。','靴下',0,'昨夜編んだ'),
 ('古い台車ではなく今朝修理した台車を押した。','台車',1,'今朝修理した'),
 ('昨夜届いた封筒を開け、今朝届いた封筒をしまった。','封筒',1,'今朝届いた'),
 ('昨日磨いた銅板を並べた。昨日磨いた銅板を包んだ。','銅板',1,'昨日磨いた'),
 ('先週組み立てた棚に載っていた標本を移した。','標本',0,'先週組み立てた棚に載っていた'),
 ('休憩が終わると昨日縫った前掛けを着けた。','前掛け',0,'昨日縫った'),
 ('雨が止んでから、昨秋拾った木の実を数えた。','木の実',0,'昨秋拾った'),
 ('🪶今日は、昨夜削ったへらを渡した。','へら',0,'昨夜削った'),
 ('それから、来週飾る予定だった切り絵をしまった。','切り絵',0,'来週飾る予定だった'),
]
inputs=[]; gold={}
for i,(source,noun,occ,quote) in enumerate(specs,1):
    cid=f'NEW-{i:02d}'; positions=[j for j in range(len(source)) if source.startswith(noun,j)]
    start=positions[occ]; qstart=source.rfind(quote,0,start)
    assert qstart>=0 and qstart+len(quote)==start
    inputs.append(dict(caseId=cid,source=source,target=dict(mentionId=cid+'-target',coreQuote=noun,start=start,end=start+len(noun))))
    gold[cid]=dict(quote=quote,start=qstart,end=start)
save('inputs.json',inputs); save('expected.PRIVATE.json',gold)
template=copy.deepcopy(next(iter(json.loads((OLD/'requests.json').read_text()).values())))
save('template.json',template)
files=[GEN/n for n in ['v6.py','v4.py','previous.py','control.py','baseline.py']]+[OLD/n for n in ['adapter.py','adapter_v2.py']]+[ROOT/n for n in ['inputs.json','expected.PRIVATE.json','template.json','prepare.py']]
save('freeze.json',dict(timeUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={str(p.relative_to(E)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},limitations='Synthetic author annotations; not independent blind evaluation. Fixed once before generation. No retries or case replacement.'))
print('Frozen 12 new inputs before generation')
