"""Score saved v3/v4 outputs, with independent component denominators."""
import collections,hashlib,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(n):return json.loads((ROOT/n).read_text())
def save(n,v):(ROOT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
freeze=read("pre-run-freeze.json")
assert all(digest(ROOT/n)==h for n,h in freeze["files"].items())
assert all(digest(Path(freeze["janomeRoot"])/n)==h for n,h in freeze["janomeFiles"].items())
inputs,gold=read("inputs.json"),read("expected.PRIVATE.json")
raw={v:read("raw-"+v+".json") for v in ["v3","v4"]}
for v,out in raw.items():
    assert out["inputSha256"]==freeze["files"]["inputs.json"]
    assert out["generatorSha256"]==freeze["files"]["previous.py" if v=="v3" else "generate.py"]
    assert [r["caseId"] for r in out["results"]]==[x["caseId"] for x in inputs]
assert raw["v4"]["previousSha256"]==freeze["files"]["previous.py"]
rows=[]
for index,value in enumerate(inputs):
    case=value["caseId"]; g=gold[case]; source=value["source"]; target=value["target"]
    assert source[target["start"]:target["end"]]==target["coreQuote"]
    for a in g["accepted"]:assert source[a["start"]:a["end"]]==a["quote"]
    row={"caseId":case,"source":source,"target":target,"annotation":g,"group":g["group"]}
    for v,out in raw.items():
        r=out["results"][index]; cs=r["candidates"]
        spans=[(c["start"],c["end"]) for c in cs]
        valid=(spans==sorted(spans) and len(spans)==len(set(spans)) and
            r["status"]==("candidates" if cs else "abstain") and r["budgetExceeded"]==(len(cs)>8))
        for i,c in enumerate(cs,1):
            valid &= (type(c["start"]) is int and type(c["end"]) is int and
                0<=c["start"]<c["end"]<=target["start"] and
                source[c["start"]:c["end"]]==c["quote"] and c["candidateId"]==f"c{i:02d}")
        readings=[{"expected":a,"ranks":[i for i,c in enumerate(cs,1) if
            c["quote"]==a["quote"] and c["start"]==a["start"] and c["end"]==a["end"]]} for a in g["accepted"]]
        matched=any(a["ranks"] for a in readings) if readings else not cs and r["status"]=="abstain"
        ambiguous=[]
        for c in cs:
            occurrences=[i for i in range(len(source)) if source.startswith(c["quote"],i)]
            if len(occurrences)!=1:ambiguous.append({"candidateId":c["candidateId"],"quote":c["quote"],"starts":occurrences})
        row[v]={"pass":bool(matched and valid and len(cs)<=8),"matched":matched,"valid":bool(valid),
            "withinBudget":len(cs)<=8,"candidateCount":len(cs),"readings":readings,"status":r["status"],
            "adapterUniqueQuotes":not ambiguous,"adapterIssues":ambiguous,"candidates":cs}
    row["change"]="improved" if not row["v3"]["pass"] and row["v4"]["pass"] else "regressed" if row["v3"]["pass"] and not row["v4"]["pass"] else "unchanged"
    rows.append(row)
save("scoring.json",rows)
summary={"scope":"development_only; former heldout consumed", "references":len(rows),
    "uniqueSourceTargets":read("duplicate-audit.json")["uniqueSourceTargets"],"groups":{},
    "improved":[r["caseId"] for r in rows if r["change"]=="improved"],
    "regressed":[r["caseId"] for r in rows if r["change"]=="regressed"],
    "remainingFailures":[r["caseId"] for r in rows if not r["v4"]["pass"]],
    "adapterIncompatibleV4":[r["caseId"] for r in rows if not r["v4"]["adapterUniqueQuotes"]],
    "frozenRulesInputsGoldDictionaryVerified":True,"modelRequests":0,"newHeldoutCasesRun":0,"selectionExecuted":False}
for group in ["known86","development17","formerMain32","diagnostic8"]:
    subset=[r for r in rows if r["group"]==group]; summary["groups"][group]={}
    for v in raw:
        counts=[r[v]["candidateCount"] for r in subset]
        summary["groups"][group][v]={"cases":len(subset),"pass":sum(r[v]["pass"] for r in subset),
            "valid":sum(r[v]["valid"] for r in subset),"withinBudget":sum(r[v]["withinBudget"] for r in subset),
            "candidateCounts":{"median":statistics.median(counts),"max":max(counts),"total":sum(counts)}}
summary["diagnostics"]={k:{v:sum(r[v]["pass"] for r in rows if r["annotation"].get("diagnosticType")==k) for v in raw} for k in ["unmodified","repeatedModifierString","ambiguousReading","unicode"]}
save("summary.json",summary)
lines=["候補生成v4：主題句・対比の開始境界と棄権の開発比較",json.dumps(summary,ensure_ascii=False),
    "同一143参照（異なる原文/対象位置142条件）を各方式1回。正解は生成後の採点のみ。",
    "前回未見40件は開発集合に移した。今回を新たな未見合格とは呼ばない。",
    "引用/範囲/順位/全候補はscoring.json、生出力はraw-v3.json/raw-v4.json。",
    "モデルによる候補選択、接続Schema変更、通常CLI変更なし。"]
for r in rows:
    if r["change"]!="unchanged":lines.append(json.dumps(r,ensure_ascii=False))
(ROOT/"REPORT.txt").write_text("\n".join(lines)+"\n")
print(json.dumps(summary,ensure_ascii=False))
