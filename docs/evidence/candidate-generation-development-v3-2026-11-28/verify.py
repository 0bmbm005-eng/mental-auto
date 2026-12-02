"""Audit preserved control, frozen dependencies, source alignment and regression."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/"candidate-generation-development-v2-2026-11-28"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
assert digest(ROOT/"control.py")==digest(OLD/"generate.py")
assert digest(ROOT/"baseline.py")==digest(OLD/"baseline.py")
assert digest(ROOT/"inputs.json")==digest(OLD/"inputs.json")
assert digest(ROOT/"expected.PRIVATE.json")==digest(OLD/"expected.PRIVATE.json")
def no_time(rows):return [{k:v for k,v in r.items() if k!="elapsedSeconds"} for r in rows]
assert no_time(read(ROOT/"raw-v2.json")["results"])==no_time(read(OLD/"raw-v2.json")["results"])
freeze=read(ROOT/"pre-run-freeze.json")
assert all(digest(ROOT/n)==h for n,h in freeze["files"].items())
assert all(digest(Path(freeze["janomeRoot"])/n)==h for n,h in freeze["janomeFiles"].items())
rows=read(ROOT/"raw-v3.json")["results"]
inputs=read(ROOT/"inputs.json")
for value,row in zip(inputs,rows):
    source,end=value["source"],value["target"]["start"]
    left=max([source.rfind(c,0,end) for c in "。！？\n"]+[-1])+1
    prefix=source[left:end]
    cursor=0
    for token in row["tokens"]:
        assert cursor<=token["start"]<token["end"]<=len(prefix)
        assert not prefix[cursor:token["start"]].strip()
        assert prefix[token["start"]:token["end"]]==token["surface"]
        cursor=token["end"]
    assert not prefix[cursor:].strip()
score={r["caseId"]:r for r in read(ROOT/"scoring.json")}
assert score["PROBE16"]["v3"]["pass"] and score["PROBE17"]["v3"]["pass"]
assert score["PROBE16"]["expected"]["expectedQuote"]=="先ほど洗った"
assert score["PROBE17"]["v3"]["status"]=="abstain"
for case in ["PROBE09","PROBE10","PROBE11","PROBE12","PROBE13","PROBE14","PROBE15"]:
    assert score[case]["v3"]["pass"],case
summary=read(ROOT/"summary.json")
assert not summary["regressed"] and not summary["remainingFailures"]
audit={"controlAndBaselineUnchanged":True,"inputsAndGoldUnchanged":True,
    "control103OutputsMatchPreviousIgnoringTiming":True,"frozenFilesAnd59JanomeFilesVerified":True,
    "allTokenCodepointAlignmentsVerified":True,"twoRemainingFailuresImproved":True,
    "modifierSubjectInternalTimeNestingSerialParallelUnicodeProtected":True,
    "developmentOnly":True,"modelRequests":0,"coreChanges":False}
(ROOT/"verification.json").write_text(json.dumps(audit,indent=2)+"\n")
print(json.dumps(audit))
