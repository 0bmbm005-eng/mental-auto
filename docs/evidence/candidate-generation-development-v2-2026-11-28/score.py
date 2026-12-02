"""Score already-saved candidate sets; never invokes either generator."""
import hashlib
import json
import statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(name):return json.loads((ROOT/name).read_text())
def save(name,v):(ROOT/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
freeze=read("pre-run-freeze.json")["files"]
for name,digest in freeze.items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
inputs=read("inputs.json")
gold=read("expected.PRIVATE.json")
outputs={v:read("raw-"+v+".json") for v in ["v1","v2"]}
for v,out in outputs.items():
    assert out["inputSha256"]==freeze["inputs.json"]
    assert out["generatorSha256"]==freeze["baseline.py" if v=="v1" else "generate.py"]
    assert [r["caseId"] for r in out["results"]]==[r["caseId"] for r in inputs]
assert outputs["v2"]["baselineSha256"]==freeze["baseline.py"]
rows=[]
for index,value in enumerate(inputs):
    case_id=value["caseId"]
    expected=gold[case_id]
    source,target=value["source"],value["target"]
    assert source[target["start"]:target["end"]]==target["coreQuote"]
    if expected["expectedSpan"] is not None:
        assert source[slice(*expected["expectedSpan"])]==expected["expectedQuote"]
    row={"caseId":case_id,"source":source,"target":target,"expected":expected,
         "scope":"known86" if case_id.startswith("DEV") else "development17"}
    for v,out in outputs.items():
        generated=out["results"][index]
        cs=generated["candidates"]
        spans=[(c["start"],c["end"]) for c in cs]
        valid=(len(set(spans))==len(spans) and spans==sorted(spans) and
            generated["status"]==("candidates" if cs else "abstain") and
            generated["budgetExceeded"]==(len(cs)>8))
        for i,c in enumerate(cs,1):
            valid &= (type(c["start"]) is int and type(c["end"]) is int and
                0<=c["start"]<c["end"]<=target["start"] and
                source[c["start"]:c["end"]]==c["quote"] and c["candidateId"]==f"c{i:02d}")
        if expected["expectedQuote"] is None:
            match=generated["status"]=="abstain" and not cs
            rank=None
        else:
            hits=[i for i,c in enumerate(cs,1) if c["quote"]==expected["expectedQuote"] and
                  [c["start"],c["end"]]==expected["expectedSpan"]]
            match=bool(hits)
            rank=hits[0] if hits else None
        row[v]={"pass":bool(valid and len(cs)<=8 and match),"matched":match,"valid":bool(valid),
                "candidateCount":len(cs),"goldRank":rank,"budgetExceeded":len(cs)>8,
                "status":generated["status"],"candidates":cs}
    row["change"]="improved" if not row["v1"]["pass"] and row["v2"]["pass"] else \
        "regressed" if row["v1"]["pass"] and not row["v2"]["pass"] else "unchanged"
    rows.append(row)
save("scoring.json",rows)
summary={"scope":"development_only_not_heldout", "inputBodiesIdentical":True,
    "frozenArtifactsVerified":True,"modelRequests":0,"groups":{},
    "improved":[r["caseId"] for r in rows if r["change"]=="improved"],
    "regressed":[r["caseId"] for r in rows if r["change"]=="regressed"],
    "remainingFailures":[r["caseId"] for r in rows if not r["v2"]["pass"]]}
for group in ["known86","development17"]:
    subset=[r for r in rows if r["scope"]==group]
    summary["groups"][group]={}
    for v in outputs:
        counts=[r[v]["candidateCount"] for r in subset]
        summary["groups"][group][v]={"total":len(subset),"pass":sum(r[v]["pass"] for r in subset),
            "valid":sum(r[v]["valid"] for r in subset),"budgetExceeded":sum(r[v]["budgetExceeded"] for r in subset),
            "candidateCount":{"median":statistics.median(counts),"max":max(counts),"total":sum(counts)}}
save("summary.json",summary)
lines=["候補生成v2：無修飾の棄権・読点なしの節境界の開発比較",json.dumps(summary,ensure_ascii=False),
    "事前固定の同一入力をv1/v2へ各1回。正解は両生成出力保存後の採点だけに使用。",
    "既知86件と開発用17件を分離。後者は未見40件の代わりではなく、既知失敗に基づく開発資料。",
    "candidate被覆・棄権を評価した。モデルによる候補選択の精度や一般精度は未測定。",
    "全生候補はraw-v1.json/raw-v2.json、完全一致/順位/範囲はscoring.json。"]
for r in rows:
    if r["scope"]=="development17" or r["change"]!="unchanged":
        lines.append(json.dumps(r,ensure_ascii=False))
(ROOT/"REPORT.txt").write_text("\n".join(lines)+"\n")
print(json.dumps(summary,ensure_ascii=False))
