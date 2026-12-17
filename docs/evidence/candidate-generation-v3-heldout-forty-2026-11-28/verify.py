"""Audit a completed single generation pass without regenerating candidates."""
import collections,datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(n):return json.loads((ROOT/n).read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
freeze,lock=read("pre-run-freeze.json"),read("generator-lock.json")
assert datetime.datetime.fromisoformat(lock["lockedAtUTC"])<=datetime.datetime.fromisoformat(freeze["lockedAtUTC"])
assert all(digest(ROOT/n)==h for n,h in freeze["files"].items())
assert all(digest(ROOT/n)==h for n,h in lock["files"].items())
assert all(digest(Path(lock["janomeRoot"])/n)==h for n,h in lock["janomeFiles"].items())
inputs,gold,raw=read("inputs.json"),read("expected.PRIVATE.json"),read("raw-generated.json")
assert len(inputs)==len(raw["results"])==40
assert len({v["caseId"] for v in inputs})==40
assert [v["caseId"] for v in inputs]==[v["caseId"] for v in raw["results"]]
assert collections.Counter(g["group"] for g in gold.values())=={**{x:4 for x in "ABCDEFGH"},**{x:2 for x in ["unmodified","repeatedModifierString","ambiguousReading","unicode"]}}
prior=json.loads((ROOT.parent/"candidate-generation-development-v2-2026-11-28"/"inputs.json").read_text())
assert not ({v["source"] for v in inputs}&{v["source"] for v in prior})
for value,row in zip(inputs,raw["results"]):
    assert set(value)=={"caseId","source","target"}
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
    for expected in gold[value["caseId"]]["accepted"]:
        assert source[expected["start"]:expected["end"]]==expected["quote"]
    for candidate in row["candidates"]:
        assert source[candidate["start"]:candidate["end"]]==candidate["quote"]
summary=read("summary.json")
assert summary["main"]["pass"]==26 and not summary["eligibleForSelection"]
assert not summary["selectionExecuted"] and summary["modelRequests"]==0
audit={"generatorAndDictionaryUnchanged":True,"caseAndGoldFreezeVerified":True,
    "caseIdsExactly40NoMissingOrDuplicate":True,"main32AndDiagnostic8":True,
    "noExactPrior103SourceMatch":True,"inputKeysExcludeGoldAndOldCandidates":True,
    "allInputGoldCandidateAndTokenCodepointSpansVerified":True,
    "evaluationCompleted":True,"generationPassed":False,"selectionNotRunDueToFailedGate":True,
    "casesNowDevelopmentForFutureRevision":True}
(ROOT/"verification.json").write_text(json.dumps(audit,indent=2)+"\n")
print(json.dumps(audit))
