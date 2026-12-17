"""Offline scoring of saved outputs. No generator imports."""
import hashlib,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(name):return json.loads((ROOT/name).read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
freeze=read("pre-run-freeze.json")
for n,h in freeze["files"].items():assert digest(ROOT/n)==h,n
for n,h in freeze["janomeFiles"].items():assert digest(Path(freeze["janomeRoot"])/n)==h,n
inputs,gold=read("inputs.json"),read("expected.PRIVATE.json")
outputs={v:read("raw-"+v+".json") for v in ["v2","v3"]}
for v,out in outputs.items():
    assert out["inputSha256"]==freeze["files"]["inputs.json"]
    assert out["generatorSha256"]==freeze["files"]["control.py" if v=="v2" else "generate.py"]
    assert [r["caseId"] for r in out["results"]]==[r["caseId"] for r in inputs]
assert outputs["v3"]["janomeVersion"]==freeze["janomeVersion"]=="0.5.0"
assert outputs["v3"]["controlSha256"]==freeze["files"]["control.py"]
assert outputs["v3"]["baselineSha256"]==freeze["files"]["baseline.py"]
previous=ROOT.parent/"candidate-generation-development-v2-2026-11-28"
assert digest(ROOT/"inputs.json")==digest(previous/"inputs.json")
assert digest(ROOT/"expected.PRIVATE.json")==digest(previous/"expected.PRIVATE.json")
assert digest(ROOT/"control.py")==digest(previous/"generate.py")
assert digest(ROOT/"baseline.py")==digest(previous/"baseline.py")
def striptime(rows):return [{k:v for k,v in r.items() if k!="elapsedSeconds"} for r in rows]
assert striptime(outputs["v2"]["results"])==striptime(json.loads((previous/"raw-v2.json").read_text())["results"])
scoring=[]
for index,value in enumerate(inputs):
    case=value["caseId"]
    expected=gold[case]
    source,target=value["source"],value["target"]
    assert source[target["start"]:target["end"]]==target["coreQuote"]
    if expected["expectedSpan"] is not None:assert source[slice(*expected["expectedSpan"])]==expected["expectedQuote"]
    row={"caseId":case,"source":source,"target":target,"expected":expected,
        "group":"known86" if case.startswith("DEV") else "development17"}
    for v,out in outputs.items():
        r=out["results"][index]
        cs=r["candidates"]
        spans=[(c["start"],c["end"]) for c in cs]
        valid=(spans==sorted(spans) and len(spans)==len(set(spans)) and
            r["status"]==("candidates" if cs else "abstain") and r["budgetExceeded"]==(len(cs)>8))
        for i,c in enumerate(cs,1):
            valid &= (type(c["start"]) is int and type(c["end"]) is int and
                0<=c["start"]<c["end"]<=target["start"] and
                source[c["start"]:c["end"]]==c["quote"] and c["candidateId"]==f"c{i:02d}")
        rank=None
        if expected["expectedQuote"] is None:match=not cs and r["status"]=="abstain"
        else:
            hits=[i for i,c in enumerate(cs,1) if c["quote"]==expected["expectedQuote"] and [c["start"],c["end"]]==expected["expectedSpan"]]
            match=bool(hits)
            rank=hits[0] if hits else None
        row[v]={"pass":bool(match and valid and len(cs)<=8),"matched":match,"valid":bool(valid),
            "candidateCount":len(cs),"goldRank":rank,"budgetExceeded":len(cs)>8,
            "status":r["status"],"candidates":cs}
    row["change"]="improved" if not row["v2"]["pass"] and row["v3"]["pass"] else "regressed" if row["v2"]["pass"] and not row["v3"]["pass"] else "unchanged"
    scoring.append(row)
summary={"scope":"known_development_not_heldout","groups":{},"inputAndGoldUnchanged":True,
    "frozenFilesAndDictionaryVerified":True,"controlOutputsMatchPreviousIgnoringTiming":True,
    "improved":[r["caseId"] for r in scoring if r["change"]=="improved"],
    "regressed":[r["caseId"] for r in scoring if r["change"]=="regressed"],
    "remainingFailures":[r["caseId"] for r in scoring if not r["v3"]["pass"]],
    "modelRequests":0,"selectionAccuracyMeasured":False,"heldoutCasesRun":0}
for group in ["known86","development17"]:
    rows=[r for r in scoring if r["group"]==group]
    summary["groups"][group]={}
    for v in outputs:
        counts=[r[v]["candidateCount"] for r in rows]
        summary["groups"][group][v]={"total":len(rows),"pass":sum(r[v]["pass"] for r in rows),
            "valid":sum(r[v]["valid"] for r in rows),"budgetExceeded":sum(r[v]["budgetExceeded"] for r in rows),
            "candidateCounts":{"median":statistics.median(counts),"max":max(counts),"total":sum(counts)}}
for name,data in [("scoring.json",scoring),("summary.json",summary)]:
    (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
lines=["候補生成v2/v3：形態素解析による開発比較",json.dumps(summary,ensure_ascii=False),
    "同一の事前固定103件を各方式1回生成。引用とUnicodeコードポイント範囲の一致、無修飾の棄権を採点。",
    "既知86件と開発17件の結果を分離。候補被覆であり最終選択精度ではない。未見評価・モデル送信なし。",
    "Janomeは一時環境のみ。辞書/実装/入力/期待値のハッシュ検証とv2出力の再現を確認。"]
for r in scoring:
    if r["group"]=="development17":lines.append(json.dumps(r,ensure_ascii=False))
(ROOT/"REPORT.txt").write_text("\n".join(lines)+"\n")
print(json.dumps(summary,ensure_ascii=False))
