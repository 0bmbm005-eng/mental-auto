"""Analyze scored responses without altering inputs, gold or model requests."""
import json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
rows=json.loads((ROOT/"scoring.json").read_text())
failures=[];times=[];tokens=[]
for r in rows:
    if not r["executed"]:continue
    meta=ROOT/"responses"/(r["caseId"]+".metadata.json")
    if meta.exists():times.append(json.loads(meta.read_text())["elapsedSeconds"])
    raw=ROOT/"responses"/(r["caseId"]+".response.raw.json")
    if raw.exists():
        response=json.loads(raw.read_text());tokens.append({"caseId":r["caseId"],"prompt":response.get("prompt_eval_count"),"output":response.get("eval_count"),"doneReason":response.get("done_reason")})
    if r["pass"]:continue
    detail={"caseId":r["caseId"],"source":r["source"],"expected":r["expected"],"actual":r["selected"],"error":r["error"]}
    selected=r["selected"]
    if selected and len(r["expected"])==1:
        g=r["expected"][0]
        if selected["end"]==g["end"]:
            if selected["start"]<g["start"]:detail.update(kind="extra_left_prefix",extra=r["source"][selected["start"]:g["start"]])
            elif selected["start"]>g["start"]:detail.update(kind="missing_left_prefix",missing=r["source"][g["start"]:selected["start"]])
            else:detail.update(kind="quote_or_identity_error")
        else:detail.update(kind="wrong_span_end_or_occurrence")
    else:detail.update(kind="schema_or_incomplete_response" if not selected else "ambiguous_reading_outside_fixed_acceptance")
    failures.append(detail)
analysis={"received":sum(r["executed"] for r in rows),"failures":failures,
    "mainSingleCandidateCases":[r["caseId"] for r in rows if r["group"] in list("ABCDEFGH") and r["candidateCount"]==1],
    "requestTimingSeconds":{"sum":sum(times),"median":statistics.median(times) if times else None},
    "tokenCounts":tokens,"speedComparison":False,"noGoldOrRequestEdits":True,
    "limits":["Previously generated/annotated synthetic cases; not fresh semantic holdout for this discussion", "Single-candidate Schema cases do not establish discrimination accuracy", "Prompt and Schema/input changed; no controlled old/new AB claim", "No prefix-role fallback in this phase"]}
(ROOT/"analysis.json").write_text(json.dumps(analysis,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({"received":analysis["received"],"failed":len(failures),"failureDetails":failures},ensure_ascii=False))
