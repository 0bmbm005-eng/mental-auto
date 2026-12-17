"""Audit no candidate/generator edits and mock-only structural acceptance."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ORIGIN=ROOT.parent/"candidate-generation-iteration-2026-11-28"
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
frozen=read(ROOT/"v2-pre-run-freeze.json")
assert all(digest(ROOT/n)==h for n,h in frozen["files"].items())
prior_manifest=read(ORIGIN/"artifact-hashes.json")
assert all(digest(ORIGIN/n)==h for n,h in prior_manifest.items())
payloads=read(ROOT/"payloads.json");provenance=read(ROOT/"provenance.json")
assert len(payloads)==len(provenance)==263
assert len({p["caseId"] for p in payloads})==263
for p,ref in zip(payloads,provenance):
    folder=ORIGIN/ref["folder"]
    assert digest(folder/"inputs.json")==ref["inputsSha256"]
    assert digest(folder/"raw.json")==ref["rawSha256"]
    inputs={v["caseId"]:v for v in read(folder/"inputs.json")}
    raw={v["caseId"]:v for v in read(folder/"raw.json")["results"]}
    v=inputs[ref["originalCaseId"]];r=raw[ref["originalCaseId"]]
    assert p["caseId"]==ref["caseId"] and p["source"]==v["source"] and p["target"]==v["target"]
    assert p["candidates"]==[{k:c[k] for k in ["candidateId","quote","start","end"]} for c in r["candidates"]]
v1,v2=read(ROOT/"v1-summary.json"),read(ROOT/"v2-summary.json")
assert v1["roundTripCandidates"]==v2["roundTripCandidates"]==484
assert not v1["staleResponseRejected"] and v2["staleResponseRejected"]
assert v2["selectionEligiblePayloads"]+v2["abstentionCases"]==263
assert len(v2["formerlyIncompatibleCases"])==16
schemas={r["caseId"]:r["format"] for r in read(ROOT/"v2-response-schemas.json")}
requests={r["caseId"]:r for r in read(ROOT/"v2-bound-inputs.json")}
for row in read(ROOT/"v2-roundtrips.json"):
    if "mapped" not in row:continue
    schema=schemas[row["caseId"]];response=row["mockResponse"]
    assert set(response)==set(schema["required"])==set(schema["properties"])
    assert schema["additionalProperties"] is False
    assert all(isinstance(response[k],str) and response[k] in schema["properties"][k]["enum"] for k in response)
    request=requests[row["caseId"]]
    c=next(c for c in request["candidates"] if c["candidateId"]==response["candidateId"])
    assert [row["mapped"][k] for k in ["selectedQuote","start","end"]]==[c["quote"],c["start"],c["end"]]
audit={"originalGeneratorArtifactsUnchanged":True,"sourceTargetsCandidatesIdsOrderPreserved":True,
    "v2FreezeVerified":True,"mockSchemasAndDecodedValuesMatch":True,
    "payloadReferences":263,"uniqueSourceTargetPositions":len({(p["source"],p["target"]["start"],p["target"]["end"]) for p in payloads}),
    "candidateRoundTrips":484,"formerlyRejectedReferencesAccepted":16,"v1ReplayIssueFixedInV2":True,
    "modelRequests":0,"selectionAccuracyMeasured":False,"coreChanges":False}
(ROOT/"verification.json").write_text(json.dumps(audit,indent=2)+"\n")
print(json.dumps(audit))
