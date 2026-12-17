"""Invariants and provenance audit; no model invocation."""
import hashlib
import json
from pathlib import Path
import generate
ROOT=Path(__file__).resolve().parent
old=ROOT.parent/"candidate-generation-development-v1-2026-11-28"
def read(path):return json.loads(path.read_text())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
assert digest(ROOT/"baseline.py")==digest(old/"generate.py")
assert digest(ROOT/"known-inputs.json")==digest(old/"inputs.json")
assert digest(ROOT/"known-expected.PRIVATE.json")==digest(old/"expected.PRIVATE.json")
old_rows=read(old/"raw-generated.json")["results"]
new_rows=read(ROOT/"raw-v1.json")["results"][:86]
def without_time(rows):
    return [{k:v for k,v in r.items() if k!="elapsedSeconds"} for r in rows]
assert without_time(old_rows)==without_time(new_rows)

source="昨日、"*10+"洗った袋を運んだ。"
start=source.index("袋")
value={"caseId":"overflow-check","source":source,"target":{
    "mentionId":"t","coreQuote":"袋","start":start,"end":start+1}}
result=generate.generate(value)
assert result["budgetExceeded"] and len(result["candidates"])>8
assert result["reasonCode"]=="budget_exceeded"
rejected=False
try:
    generate.generate({**value,"expectedQuote":"x"})
except ValueError:
    rejected=True
assert rejected
bad={**value,"target":{**value["target"],"start":start+1}}
rejected=False
try:
    generate.generate(bad)
except ValueError:
    rejected=True
assert rejected

freeze=read(ROOT/"pre-run-freeze.json")["files"]
assert all(digest(ROOT/n)==h for n,h in freeze.items())
summary=read(ROOT/"summary.json")
assert summary["groups"]["known86"]["v2"]["pass"]==86
assert not summary["regressed"]
audit={"baselineMatchesOriginal":True,"knownInputsAndGoldUnchanged":True,
    "baseline86OutputsMatchOriginalIgnoringTiming":True,"originalFreezeStillValid":True,
    "overflowDetectedWithoutTruncation":True,"goldKeyRejected":True,"invalidTargetRejected":True,
    "known86CoverageMaintained":True,"developmentRegressions":0,
    "newHoldoutOrSelectionNotRun":True}
(ROOT/"verification.json").write_text(json.dumps(audit,indent=2)+"\n")
print(json.dumps(audit))
