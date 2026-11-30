"""Structural round trips and a stale-response diagnostic. No model inference."""
import copy,hashlib,json
from pathlib import Path
import adapter
ROOT=Path(__file__).resolve().parent
payloads=json.loads((ROOT/"payloads.json").read_text())
records=[];rejections=[]
def reject(label,callback):
    try:callback()
    except (ValueError,TypeError,KeyError):rejections.append({"check":label,"rejected":True})
    else:raise AssertionError(label)
for p in payloads:
    adapter.validate(p)
    if not p["candidates"]:
        records.append({"caseId":p["caseId"],"status":"generation_abstained_no_request"})
        continue
    for rank,c in enumerate(p["candidates"],1):
        response={"caseId":p["caseId"],"mentionId":p["target"]["mentionId"],"candidateId":c["candidateId"]}
        selected=adapter.decode(p,json.dumps(response))
        assert [selected[k] for k in ["selectedQuote","start","end","rank"]]==[c["quote"],c["start"],c["end"],rank]
        records.append({"caseId":p["caseId"],"mockResponse":response,"mapped":selected})
p=next(x for x in payloads if x["candidates"])
r={"caseId":p["caseId"],"mentionId":p["target"]["mentionId"],"candidateId":p["candidates"][0]["candidateId"]}
for field,value in [("caseId","wrong-case"),("mentionId","wrong-target"),("candidateId","absent")]:
    reject("response_"+field,lambda field=field,value=value:adapter.decode(p,json.dumps({**r,field:value})))
reject("duplicate_json_key",lambda:adapter.decode(p,json.dumps(r)[:-1]+',"candidateId":"c01"}'))
for label,mutate in [
    ("quote_tamper",lambda q:q["candidates"][0].update(quote="wrong")),
    ("boolean_position",lambda q:q["candidates"][0].update(start=True)),
    ("duplicate_candidate",lambda q:q["candidates"].append(copy.deepcopy(q["candidates"][0]))),
    ("over_budget",lambda q:q.update(candidates=q["candidates"]*9)),
]:
    q=copy.deepcopy(p);mutate(q);reject(label,lambda q=q:adapter.validate(q))
# Same case/target, but a revised candidate set reuses c01: a v1 response can be replayed.
source="青い袋と赤い袋を運んだ。"
original={"caseId":"replay","source":source,"target":{"mentionId":"t","coreQuote":"袋","start":6,"end":7},"candidates":[{"candidateId":"c01","quote":"青い","start":0,"end":2}]}
changed=copy.deepcopy(original);changed["candidates"]=[{"candidateId":"c01","quote":"赤い","start":4,"end":6}]
response=json.dumps({"caseId":"replay","mentionId":"t","candidateId":"c01"})
a=adapter.decode(original,response);b=adapter.decode(changed,response)
assert a["selectedQuote"]!=b["selectedQuote"]
result={"mockOnly":True,"payloads":len(payloads),"roundTripCandidates":sum("mapped" in r for r in records),
    "abstentionCases":sum("mapped" not in r for r in records),"rejectionChecks":rejections,
    "staleResponseRejected":False,"staleResponseExample":{"original":a,"replayedAgainstChangedCandidates":b},"modelRequests":0}
(ROOT/"v1-roundtrips.json").write_text(json.dumps(records,ensure_ascii=False,indent=2)+"\n")
(ROOT/"v1-summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(result,ensure_ascii=False))
