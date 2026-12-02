"""Audit original v3 reproduction, unchanged cases/gold and candidate positions."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
freeze=read(ROOT/"pre-run-freeze.json")
assert all(digest(ROOT/n)==h for n,h in freeze["files"].items())
assert all(digest(Path(freeze["janomeRoot"])/n)==h for n,h in freeze["janomeFiles"].items())
origin=ROOT.parent/"candidate-generation-development-v3-2026-11-28"
assert digest(ROOT/"previous.py")==digest(origin/"generate.py")
for n in ["control.py","baseline.py"]:assert digest(ROOT/n)==digest(origin/n)
inputs=read(ROOT/"inputs.json"); gold=read(ROOT/"expected.PRIVATE.json")
control=read(ROOT/"raw-v3.json")["results"]
v4=read(ROOT/"raw-v4.json")["results"]
assert len(inputs)==len(control)==len(v4)==143
origins={}
for folder,filename in [(origin,"raw-v3.json"),(ROOT.parent/"candidate-generation-v3-heldout-forty-2026-11-28","raw-generated.json")]:
    origins[folder.name]={"inputs":{v["caseId"]:v for v in read(folder/"inputs.json")},
        "gold":read(folder/"expected.PRIVATE.json"),
        "results":{v["caseId"]:v for v in read(folder/filename)["results"]}}
def content(r):return {k:v for k,v in r.items() if k not in ["caseId","elapsedSeconds"]}
for i,ref in enumerate(read(ROOT/"provenance.json")):
    original=origins[ref["folder"]]; oid=ref["originalCaseId"]
    value=inputs[i]
    assert value["caseId"]==control[i]["caseId"]==v4[i]["caseId"]==ref["caseId"]
    assert value["source"]==original["inputs"][oid]["source"]
    assert value["target"]==original["inputs"][oid]["target"]
    assert content(control[i])==content(original["results"][oid])
    g=original["gold"][oid]
    expected=g["accepted"] if "accepted" in g else [] if g["expectedQuote"] is None else [{"quote":g["expectedQuote"],"start":g["expectedSpan"][0],"end":g["expectedSpan"][1]}]
    assert gold[value["caseId"]]["accepted"]==expected
    source,end=value["source"],value["target"]["start"]
    left=max([source.rfind(c,0,end) for c in "。！？\n"]+[-1])+1
    prefix=source[left:end]; cursor=0
    for t in v4[i]["tokens"]:
        assert cursor<=t["start"]<t["end"]<=len(prefix)
        assert not prefix[cursor:t["start"]].strip()
        assert prefix[t["start"]:t["end"]]==t["surface"]
        cursor=t["end"]
    assert not prefix[cursor:].strip()
summary=read(ROOT/"summary.json")
assert not summary["regressed"] and not summary["remainingFailures"]
assert len(summary["improved"])==7
assert read(ROOT/"duplicate-audit.json")["uniqueSourceTargets"]==142
audit={"frozenFilesAndDictionaryVerified":True,"originalV3AndDependenciesUnchanged":True,
    "sourceTargetGoldUnchangedAll143References":True,"v3OutputsReproducePriorIgnoringIdsAndTiming":True,
    "v4TokenCodepointSpansValid":True,"references":143,"uniqueSourceTargets":142,
    "improvements":7,"regressions":0,"modelRequests":0,"newHeldoutEvaluation":False}
(ROOT/"verification.json").write_text(json.dumps(audit,indent=2)+"\n")
print(json.dumps(audit))
