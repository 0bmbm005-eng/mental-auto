"""Score saved generation only; gold is never imported by the generator."""
import collections,hashlib,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(n):return json.loads((ROOT/n).read_text())
def save(n,v):(ROOT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
freeze=read("pre-run-freeze.json")
lock=read("generator-lock.json")
assert all(digest(ROOT/n)==h for n,h in freeze["files"].items())
assert all(digest(ROOT/n)==h for n,h in lock["files"].items())
assert all(digest(Path(lock["janomeRoot"])/n)==h for n,h in lock["janomeFiles"].items())
inputs,gold,raw=read("inputs.json"),read("expected.PRIVATE.json"),read("raw-generated.json")
assert raw["inputSha256"]==freeze["files"]["inputs.json"]
for key,name in [("generatorSha256","generate.py"),("controlSha256","control.py"),("baselineSha256","baseline.py")]:
    assert raw[key]==lock["files"][name]
assert raw["janomeVersion"]==lock["janomeVersion"]=="0.5.0"
assert len(inputs)==40 and [x["caseId"] for x in inputs]==[x["caseId"] for x in raw["results"]]
rows=[]
for value,output in zip(inputs,raw["results"]):
    case,source,target=value["caseId"],value["source"],value["target"]
    annotation=gold[case]
    assert source[target["start"]:target["end"]]==target["coreQuote"]
    cs=output["candidates"]
    spans=[(c["start"],c["end"]) for c in cs]
    valid=(len(spans)==len(set(spans)) and spans==sorted(spans) and
        output["budgetExceeded"]==(len(cs)>8) and output["status"]==("candidates" if cs else "abstain"))
    for i,c in enumerate(cs,1):
        valid &= (type(c["start"]) is int and type(c["end"]) is int and
            0<=c["start"]<c["end"]<=target["start"] and source[c["start"]:c["end"]]==c["quote"] and
            c["candidateId"]==f"c{i:02d}")
    readings=[]
    for expected in annotation["accepted"]:
        assert source[expected["start"]:expected["end"]]==expected["quote"]
        matches=[i for i,c in enumerate(cs,1) if all(c[k]==expected[k] for k in ["quote","start","end"])]
        readings.append({"expected":expected,"covered":bool(matches),"rank":matches[0] if matches else None})
    abstained=output["status"]=="abstain" and not cs
    matched=any(r["covered"] for r in readings) if readings else abstained
    repeated=[]
    for c in cs:
        occurrences=[i for i in range(len(source)) if source.startswith(c["quote"],i)]
        if len(occurrences)!=1:repeated.append({"candidateId":c["candidateId"],"quote":c["quote"],"sourceStarts":occurrences})
    # All candidates end at target by this generator's construction; suffix-chain only structural eligibility.
    suffix_chain=bool(cs) and all(c["end"]==target["start"] for c in cs) and all(
        cs[i]["quote"].endswith(cs[i+1]["quote"]) for i in range(len(cs)-1))
    rows.append({"caseId":case,"source":source,"target":target,"group":annotation["group"],"main":annotation["main"],
        "readings":readings,"exactMatched":matched,"valid":bool(valid),"withinBudget":len(cs)<=8,
        "pass":bool(matched and valid and len(cs)<=8),"candidateCount":len(cs),"status":output["status"],
        "adapterUniqueQuotes":not repeated,"adapterIssue":repeated,
        "structuralSuffixChainEligible":suffix_chain,"candidates":cs,
        "failure":None if matched else "abstention_failed" if not readings else "expected_start_boundary_missing"})
save("scoring.json",rows)
main=[r for r in rows if r["main"]]
diagnostic={k:[r for r in rows if r["group"]==k] for k in ["unmodified","repeatedModifierString","ambiguousReading","unicode"]}
groups={}
for group in list("ABCDEFGH")+list(diagnostic):
    subset=[r for r in rows if r["group"]==group]
    groups[group]={"cases":len(subset),"pass":sum(r["pass"] for r in subset),
        "valid":sum(r["valid"] for r in subset),"failed":[r["caseId"] for r in subset if not r["pass"]]}
gates={"mainCoverage32":sum(r["exactMatched"] for r in main)==32,
    "mainValidAndBudget32":all(r["valid"] and r["withinBudget"] for r in main),
    "unmodified2":all(r["pass"] for r in diagnostic["unmodified"]),
    "repeatedPosition2":all(r["pass"] for r in diagnostic["repeatedModifierString"]),
    "unicode2":all(r["pass"] for r in diagnostic["unicode"])}
summary={"scope":"synthetic heldout after generator freeze; author annotated",
    "main":{"cases":32,"coverage":sum(r["exactMatched"] for r in main),"pass":sum(r["pass"] for r in main),
        "valid":sum(r["valid"] for r in main),"withinBudget":sum(r["withinBudget"] for r in main),
        "failed":[r["caseId"] for r in main if not r["pass"]]},
    "groups":groups,"generationGates":gates,"eligibleForSelection":all(gates.values()),
    "candidateCounts":{"median":statistics.median(r["candidateCount"] for r in rows),"max":max(r["candidateCount"] for r in rows),"total":sum(r["candidateCount"] for r in rows)},
    "ambiguousReadings":{"covered":sum(x["covered"] for r in diagnostic["ambiguousReading"] for x in r["readings"]),"total":4},
    "mainAdapterUniqueQuoteCases":sum(r["adapterUniqueQuotes"] for r in main),
    "adapterIncompatibleCases":[r["caseId"] for r in rows if not r["adapterUniqueQuotes"]],
    "modelRequests":0,"selectionExecuted":False,"generatorModified":False,
    "freezeAndDictionaryHashesVerified":True,"unexecuted":0}
save("summary.json",summary)
lines=["候補生成v3：規則固定後の新規40件評価",json.dumps(summary,ensure_ascii=False),
    "32主評価と8診断を生成前に固定し、全40件を1回生成。正解は生成後の採点だけに使用。",
    "曖昧2文は各読みの被覆を別集計し、主32件に含めない。",
    "生成ゲート不合格なら選択モデルを実行せず、規則修正と未見評価を混在させない。",
    "原文、全候補、引用、位置、正解被覆/順位、複数出現問題はscoring.jsonとraw-generated.json。"]
for r in rows:lines.append(json.dumps(r,ensure_ascii=False))
(ROOT/"REPORT.txt").write_text("\n".join(lines)+"\n")
print(json.dumps(summary,ensure_ascii=False))
