"""Read fixed requests and saved responses; never posts or repairs model output."""
import hashlib,json,statistics
from pathlib import Path
import adapter_v2
ROOT=Path(__file__).resolve().parent
def read(n):return json.loads((ROOT/n).read_text())
def save(n,v):(ROOT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
frozen=read("pre-run-freeze.json")
assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in frozen["files"].items())
plan,requests,bound,gold=read("plan.json"),read("requests.json"),read("bound-inputs.json"),read("expected.PRIVATE.json")
rows=[]
for cid,p in bound.items():
    annotation=gold[cid];accepted=annotation["accepted"]
    row={"caseId":cid,"source":p["source"],"target":p["target"],"group":annotation["group"],
        "candidateCount":len(p["candidates"]),"expected":accepted,"selected":None,
        "executed":False,"pass":False,"error":None}
    if not p["candidates"]:
        assert cid in plan["skippedGenerationAbstentions"]
        row.update(status="generation_abstained_no_model_request",passGenerationAbstention=not accepted)
    else:
        path=ROOT/"responses"/(cid+".response.raw.json")
        if not path.exists():row.update(status="unexecuted_or_transport_incomplete")
        else:
            row["executed"]=True
            try:
                metadata=json.loads((ROOT/"responses"/(cid+".metadata.json")).read_text())
                wire=(ROOT/"responses"/(cid+".request-wire.json")).read_bytes()
                assert json.loads(wire)==requests[cid]
                assert hashlib.sha256(wire).hexdigest()==metadata["requestSha256"]
                response=json.loads(path.read_text())
                prompt=response.get("prompt_eval_count");tokens=response.get("eval_count")
                complete=(metadata["transportComplete"] and metadata["httpStatus"]==200 and
                    response.get("done") is True and response.get("done_reason")=="stop" and
                    response.get("model")==plan["model"] and type(prompt) is int and 0<prompt<32768 and
                    type(tokens) is int and 0<tokens<plan["options"]["num_predict"])
                row.update(responseComplete=bool(complete),promptTokens=prompt,outputTokens=tokens,
                    doneReason=response.get("done_reason"),elapsedSeconds=metadata["elapsedSeconds"])
                if not complete:raise ValueError("Incomplete, truncated or mismatched-model response")
                selected=adapter_v2.decode(p,response["message"]["content"])
                match=any(selected["selectedQuote"]==g["quote"] and selected["start"]==g["start"] and selected["end"]==g["end"] for g in accepted)
                row.update({"selected":selected,"pass":match,"status":"pass" if match else "selection_mismatch"})
            except Exception as error:row.update(status="invalid_or_incomplete_response",error=repr(error))
    rows.append(row)
save("scoring.json",rows)
main=[r for r in rows if r["group"] in list("ABCDEFGH")]
selected=[r for r in rows if r["candidateCount"]]
multi=[r for r in main if r["candidateCount"]>1]
compat=[r for r in rows if r["caseId"] in ["FINAL-E3","FINAL-G1","FINAL-R1","FINAL-R2"]]
summary={"method":"direct positional candidate ID; no fallback", "plannedModelRequests":38,
    "receivedResponses":sum(r["executed"] for r in rows),"unexecuted":[r["caseId"] for r in selected if not r["executed"]],
    "main":{"cases":32,"pass":sum(r["pass"] for r in main),"failed":[r["caseId"] for r in main if r["executed"] and not r["pass"]]},
    "mainMultipleCandidates":{"cases":len(multi),"executed":sum(r["executed"] for r in multi),"pass":sum(r["pass"] for r in multi)},
    "diagnostics":{k:{"cases":len([r for r in rows if r["group"]==k]),"modelPass":sum(r["pass"] for r in rows if r["group"]==k)} for k in ["repeatedModifierString","ambiguousReading","unicode"]},
    "generationAbstentions":{"cases":2,"pass":sum(r.get("passGenerationAbstention",False) for r in rows)},
    "formerlyIncompatible":{"cases":len(compat),"executed":sum(r["executed"] for r in compat),"pass":sum(r["pass"] for r in compat)},
    "failed":[r["caseId"] for r in selected if r["executed"] and not r["pass"]],
    "workerComplete":(ROOT/"worker-complete.json").exists(),"cleanup":read("cleanup.json") if (ROOT/"cleanup.json").exists() else None,
    "notNewSemanticHoldout":True,"generatorModified":False,"newSelectionFormat":True}
save("summary.json",summary)
(ROOT/"REPORT.txt").write_text("位置付き候補IDの実モデル評価\n"+json.dumps(summary,ensure_ascii=False)+"\n"+"\n".join(json.dumps(r,ensure_ascii=False) for r in rows)+"\n")
print(json.dumps(summary,ensure_ascii=False))
