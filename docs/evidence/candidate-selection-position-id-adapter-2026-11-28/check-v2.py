"""Mock transport tests and saved-candidate mapping, not model accuracy."""
import copy,hashlib,json
from pathlib import Path
import adapter_v2 as adapter
ROOT=Path(__file__).resolve().parent
payloads=json.loads((ROOT/"payloads.json").read_text())
records=[];rejections=[];schemas=[]
def reject(label,callback):
    try:callback()
    except (ValueError,TypeError,KeyError):rejections.append({"check":label,"rejected":True})
    else:raise AssertionError(label)
requests=[]
for p in payloads:
    request=adapter.bind(p);requests.append(request);adapter.validate(request)
    if not p["candidates"]:
        reject("abstain_has_no_request_schema_"+p["caseId"],lambda request=request:adapter.response_schema(request))
        records.append({"caseId":p["caseId"],"status":"generation_abstained_no_request"})
        continue
    schemas.append({"caseId":p["caseId"],"format":adapter.response_schema(request)})
    for rank,c in enumerate(p["candidates"],1):
        r={"caseId":p["caseId"],"mentionId":p["target"]["mentionId"],"candidateId":c["candidateId"],"requestcow":"unused"}
        r.pop("requestcow");r["requestId"]=request["requestId"]
        result=adapter.decode(request,json.dumps(r))
        assert [result[k] for k in ["selectedQuote","start","end","rank"]]==[c["quote"],c["start"],c["end"],rank]
        records.append({"caseId":p["caseId"],"mockResponse":r,"mapped":result})
# A single payload with the same quote at two positions must remain distinguishable.
source="青い袋と青い袋を運んだ。"
repeat={"caseId":"same-text-different-position","source":source,
    "target":{"mentionId":"t","coreQuote":"袋","start":6,"end":7},
    "candidates":[{"candidateId":"c01","quote":"青い","start":0,"end":2},{"candidateId":"c02","quote":"青い","start":4,"end":6}]}
request=adapter.bind(repeat)
maps=[adapter.decode(request,json.dumps({"caseId":repeat["caseId"],"mentionId":"t","candidateId":c["candidateId"],"requestId":request["requestId"]})) for c in repeat["candidates"]]
assert [r["start"] for r in maps]==[0,4]
# Replay from a prior candidate set is now refused.
original=copy.deepcopy(repeat);original["caseId"]="replay";original["candidates"]=original["candidates"][:1]
changed=copy.deepcopy(original);changed["candidates"]=[{**repeat["candidates"][1],"candidateId":"c01"}]
old=adapter.bind(original);new=adapter.bind(changed)
response={"caseId":"replay","mentionId":"t","candidateId":"c01","requestId":old["requestId"]}
reject("stale_response_after_candidate_change",lambda:adapter.decode(new,json.dumps(response)))
assert old["requestId"]!=new["requestId"]
p=next(p for p in payloads if p["candidates"]);req=adapter.bind(p)
r={"caseId":p["caseId"],"mentionId":p["target"]["mentionId"],"candidateId":p["candidates"][0]["candidateId"],"requestId":req["requestId"]}
for field,value in [("caseId","wrong-case"),("mentionId","wrong-target"),("candidateId","unknown"),("requestId","wrong-request")]:
    reject("response_"+field,lambda field=field,value=value:adapter.decode(req,json.dumps({**r,field:value})))
reject("duplicate_json_key",lambda:adapter.decode(req,json.dumps(r)[:-1]+',"candidateId":"c01"}'))
reject("missing_request_id",lambda:adapter.decode(req,json.dumps({k:v for k,v in r.items() if k!="requestId"})))
reject("extra_output_field",lambda:adapter.decode(req,json.dumps({**r,"start":0})))
changed=copy.deepcopy(req);changed["source"]+="追加"
reject("source_mutated_after_binding",lambda:adapter.validate(changed))
changed=copy.deepcopy(req);changed["candidates"][0]["start"]=True
reject("boolean_position",lambda:adapter.validate(changed))
assert adapter.identity(json.loads(json.dumps(p,ensure_ascii=True)))==adapter.identity(p)
repeated_cases=[p["caseId"] for p in payloads if any(sum(p["source"].startswith(c["quote"],i) for i in range(len(p["source"])))>1 for c in p["candidates"])]
summary={"mockOnly":True,"payloads":len(payloads),"selectionEligiblePayloads":len(schemas),
    "roundTripCandidates":sum("mapped" in r for r in records),"abstentionCases":len(payloads)-len(schemas),
    "rejectionChecksPassed":len(rejections),"staleResponseRejected":True,
    "sameQuoteDistinctPositionsPreserved":True,"formerlyIncompatibleCases":repeated_cases,
    "structurallyAcceptedFormerlyIncompatible":len(repeated_cases),"modelRequests":0,"selectionAccuracyMeasured":False}
for n,v in [("v2-bound-inputs.json",requests),("v2-response-schemas.json",schemas),("v2-roundtrips.json",records),
    ("v2-summary.json",summary),("v2-rejection-checks.json",rejections),("same-quote-position-probe.json",maps)]:
    (ROOT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(summary,ensure_ascii=False))
