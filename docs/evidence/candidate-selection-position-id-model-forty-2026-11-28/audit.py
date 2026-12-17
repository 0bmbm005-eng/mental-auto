"""Completion audit for fixed serial requests; no model or generation calls."""
import hashlib,json
from pathlib import Path
import adapter_v2
ROOT=Path(__file__).resolve().parent
def read(n):return json.loads((ROOT/n).read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
plan,bound,requests,gold=read("plan.json"),read("bound-inputs.json"),read("requests.json"),read("expected.PRIVATE.json")
freeze=read("pre-run-freeze.json")
assert all(digest(ROOT/n)==h for n,h in freeze["files"].items())
assert len(bound)==len(gold)==40 and len(requests)==38
assert set(plan["order"])==set(requests) and len(plan["order"])==len(set(plan["order"]))==38
assert set(bound)-set(requests)==set(plan["skippedGenerationAbstentions"])
original=ROOT.parent/"candidate-selection-position-id-adapter-2026-11-28"
for name in ["adapter.py","adapter_v2.py"]:assert digest(ROOT/name)==digest(original/name)
original_bound={p["caseId"]:p for p in json.loads((original/"v2-bound-inputs.json").read_text())}
source_gold=json.loads((ROOT.parent/"candidate-generation-iteration-2026-11-28"/"cycle3-v6-heldout"/"expected.PRIVATE.json").read_text())
for cid,p in bound.items():
    assert p==original_bound[cid]
    assert gold[cid]==source_gold[cid.removeprefix("FINAL-")]
    adapter_v2.validate(p)
    if cid not in requests:continue
    r=requests[cid]
    assert all(r[k]==plan[k] for k in ["model","think","stream","options"])
    assert len(r["messages"])==2 and r["messages"][1]["role"]=="user"
    assert json.loads(r["messages"][1]["content"])==p
    assert r["format"]==adapter_v2.response_schema(p)
seen=[];completed_flags=[];last_receive=None
for cid in plan["order"]:
    raw=ROOT/"responses"/(cid+".response.raw.json")
    if not raw.exists():continue
    wire=ROOT/"responses"/(cid+".request-wire.json")
    meta=json.loads((ROOT/"responses"/(cid+".metadata.json")).read_text())
    response=json.loads(raw.read_text())
    assert json.loads(wire.read_text())==requests[cid] and digest(wire)==meta["requestSha256"]
    assert meta["transportComplete"] and meta["httpStatus"]==200
    if last_receive is not None:assert meta["sentAtUTC"]>=last_receive
    last_receive=meta["receivedAtUTC"]
    completed_flags.append(response.get("done") is True and response.get("done_reason")=="stop" and
        response.get("model")==plan["model"] and 0<response.get("prompt_eval_count",0)<32768 and
        0<response.get("eval_count",0)<plan["options"]["num_predict"])
    seen.append(cid)
cleanup=read("cleanup.json") if (ROOT/"cleanup.json").exists() else None
worker=read("worker-complete.json") if (ROOT/"worker-complete.json").exists() else None
launch=read("temporary-launch.json")
assert launch["binarySha256"]==plan["expectedBinarySha256"]
assert launch["processOnlyEnvironmentOverrides"]==plan["serverOverrides"]
preflight=read("preflight.json")
assert preflight["version"]==plan["expectedOllamaVersion"] and preflight["digest"]==plan["expectedModelDigest"]
post_lines=[s for s in (ROOT/"temporary-server.raw.log").read_text(errors="replace").splitlines() if "POST" in s and '"/api/chat"' in s]
audit={"frozenArtifactsVerified":True,"originalBoundInputsAndGoldPreserved":True,
    "originalAdapterUnchanged":True,"sameModelVersionDigestAndSettings":True,"wireBodiesAndHashesVerified":True,
    "received":len(seen),"unexecuted":[c for c in plan["order"] if c not in seen],
    "allReceivedGenerationsCompleteWithinLimits":all(completed_flags),"serialTimingVerified":True,
    "serverChatPostLogCount":len(post_lines),"expectedRequests":38,
    "workerCompleted":worker is not None and worker["received"]==38 and worker["order"]==plan["order"],
    "temporaryServerStopped":cleanup is not None and cleanup["temporaryPortClosed"],
    "normalVersionAvailableAndUnchanged":cleanup is not None and cleanup["usualServerAvailable"] and cleanup["usualVersionUnchanged"],
    "semanticAccuracySeparate":True}
audit["completeAndAudited"]=bool(len(seen)==38 and all(completed_flags) and audit["workerCompleted"] and
    audit["temporaryServerStopped"] and audit["normalVersionAvailableAndUnchanged"] and len(post_lines)==38)
(ROOT/"completion-audit.json").write_text(json.dumps(audit,indent=2)+"\n")
print(json.dumps(audit))
