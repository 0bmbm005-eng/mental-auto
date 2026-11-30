"""Audit all completed phases; never reruns generation or calls a model."""
import datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
folders=["cycle1-v4-heldout","v5-development","cycle2-v5-heldout","v6-development","cycle3-v6-heldout"]
audits=[]
for name in folders:
    p=ROOT/name;lock=read(p/"generator-lock.json");freeze=read(p/"pre-run-freeze.json")
    assert datetime.datetime.fromisoformat(lock["timeUTC"])<=datetime.datetime.fromisoformat(freeze["timeUTC"])
    assert all(digest(ROOT/n)==h for n,h in lock["files"].items())
    assert all(digest(Path(lock["janomeRoot"])/n)==h for n,h in lock["janomeFiles"].items())
    assert all(digest(p/n)==h for n,h in freeze["files"].items())
    xs,gold,raw,score=read(p/"inputs.json"),read(p/"expected.PRIVATE.json"),read(p/"raw.json"),read(p/"scoring.json")
    assert len(xs)==len(gold)==len(raw["results"])==len(score)
    assert len({v["caseId"] for v in xs})==len(xs)
    assert [v["caseId"] for v in xs]==[r["caseId"] for r in raw["results"]]==[r["caseId"] for r in score]
    assert raw["inputSha256"]==digest(p/"inputs.json")
    for x,r in zip(xs,raw["results"]):
        assert set(x)=={"caseId","source","target"}
        source,end=x["source"],x["target"]["start"]
        left=max([source.rfind(c,0,end) for c in "。！？\n"]+[-1])+1
        prefix=source[left:end];cursor=0
        for t in r["tokens"]:
            assert cursor<=t["start"]<t["end"]<=len(prefix)
            assert not prefix[cursor:t["start"]].strip()
            assert prefix[t["start"]:t["end"]]==t["surface"]
            cursor=t["end"]
        assert not prefix[cursor:].strip()
        for c in r["candidates"]:assert source[c["start"]:c["end"]]==c["quote"]
        for g in gold[x["caseId"]]["accepted"]:assert source[g["start"]:g["end"]]==g["quote"]
    audits.append({"phase":name,"cases":len(xs),"pass":sum(r["pass"] for r in score),
        "frozenAndPositionVerified":True})
prior=read(ROOT.parent/"candidate-generation-development-v4-2026-11-28"/"inputs.json")
seen={v["source"] for v in prior};novel=[]
for name in ["cycle1-v4-heldout","cycle2-v5-heldout","cycle3-v6-heldout"]:
    xs=read(ROOT/name/"inputs.json")
    sources={v["source"] for v in xs}
    assert len(sources)==40 and not sources&seen
    seen|=sources;novel.extend(xs)
    score=read(ROOT/name/"scoring.json")
    assert sum(len(r["readings"]) for r in score if r["group"]=="ambiguousReading")==4
    assert all(all(a["ranks"] for a in r["readings"]) for r in score if r["group"]=="ambiguousReading")
transitions=[]
for oldfolder,newfolder,prefix in [("cycle1-v4-heldout","v5-development","CYCLE1-"),("cycle2-v5-heldout","v6-development","CYCLE2-")]:
    old=read(ROOT/oldfolder/"scoring.json");new={r["caseId"]:r for r in read(ROOT/newfolder/"scoring.json")}
    improved=[];regressed=[]
    for r in old:
        n=new[prefix+r["caseId"]]
        assert r["source"]==n["source"] and r["target"]==n["target"]
        if not r["pass"] and n["pass"]:improved.append(r["caseId"])
        if r["pass"] and not n["pass"]:regressed.append(r["caseId"])
    assert not regressed
    transitions.append({"from":oldfolder,"to":newfolder,"improved":improved,"regressed":regressed})
# The shared earlier development cases must preserve both source/target and accepted annotations.
old_inputs=read(ROOT/"v5-development"/"inputs.json");new_inputs=read(ROOT/"v6-development"/"inputs.json")
assert new_inputs[:len(old_inputs)]==old_inputs
old_gold=read(ROOT/"v5-development"/"expected.PRIVATE.json");new_gold=read(ROOT/"v6-development"/"expected.PRIVATE.json")
assert all(new_gold[k]==v for k,v in old_gold.items())
assert all(r["pass"] for r in read(ROOT/"v5-development"/"scoring.json"))
assert all(r["pass"] for r in read(ROOT/"v6-development"/"scoring.json"))
review=read(ROOT/"cycle3-v6-heldout"/"summary.json")
assert review["mainPass"]==32 and review["generationGatePass"]
audit={"phases":audits,"transitions":transitions,"freshSourcesAcrossThreeCycles":len(novel),
    "lastFreshGenerationGatePass":True,"allFrozenInputsGoldRulesDependenciesVerified":True,
    "ambiguousReadingsCovered":"4/4 in each heldout cycle, excluded from main32",
    "selectionAccuracyMeasured":False,"modelRequests":0,"coreChanges":False}
(ROOT/"audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(audit,ensure_ascii=False))
