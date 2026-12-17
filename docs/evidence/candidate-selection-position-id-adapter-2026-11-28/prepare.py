"""Import immutable generated candidates, without reading any gold file."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PRIOR=ROOT.parent/"candidate-generation-iteration-2026-11-28"
rows=[];provenance=[]
for folder,prefix in [("v6-development",""),("cycle3-v6-heldout","FINAL-")]:
    p=PRIOR/folder
    xs=json.loads((p/"inputs.json").read_text())
    raw=json.loads((p/"raw.json").read_text())
    assert [x["caseId"] for x in xs]==[r["caseId"] for r in raw["results"]]
    for value,generated in zip(xs,raw["results"]):
        assert not generated["budgetExceeded"]
        assert generated["status"]==("candidates" if generated["candidates"] else "abstain")
        payload={"caseId":prefix+value["caseId"],"source":value["source"],"target":value["target"],
            "candidates":[{k:c[k] for k in ["candidateId","quote","start","end"]} for c in generated["candidates"]]}
        rows.append(payload)
        provenance.append({"caseId":payload["caseId"],"originalCaseId":value["caseId"],"folder":folder,
            "inputsSha256":hashlib.sha256((p/"inputs.json").read_bytes()).hexdigest(),
            "rawSha256":hashlib.sha256((p/"raw.json").read_bytes()).hexdigest()})
assert len(rows)==len({r["caseId"] for r in rows})==263
for name,data in [("payloads.json",rows),("provenance.json",provenance)]:
    (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
print("Imported 263 saved payloads; generator and gold were not invoked/read")
