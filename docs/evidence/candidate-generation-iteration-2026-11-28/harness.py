"""Versioned generation process and separate offline scoring; never loads gold in generate mode."""
import argparse,collections,datetime,hashlib,importlib,importlib.metadata,json,statistics,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
def lock(folder,variant):
    import janome
    folder.mkdir(exist_ok=False)
    files=[variant+".py","previous.py","control.py","baseline.py","harness.py"]
    if variant!="v4":files.append("v4.py")
    package=Path(janome.__file__).parent
    save(folder/"generator-lock.json",{"timeUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "variant":variant,"python":sys.version,"janomeVersion":importlib.metadata.version("Janome"),
        "files":{n:digest(ROOT/n) for n in files},"janomeRoot":str(package),
        "janomeFiles":{str(p.relative_to(package)):digest(p) for p in sorted(package.rglob("*")) if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc"}})
def verify(folder):
    locked=read(folder/"generator-lock.json")
    assert all(digest(ROOT/n)==h for n,h in locked["files"].items())
    assert all(digest(Path(locked["janomeRoot"])/n)==h for n,h in locked["janomeFiles"].items())
    return locked
def freeze(folder):
    verify(folder)
    assert not (folder/"raw.json").exists()
    inputs,gold=read(folder/"inputs.json"),read(folder/"expected.PRIVATE.json")
    assert len(inputs)==len(gold)==len({v["caseId"] for v in inputs})
    for v in inputs:
        assert set(v)=={"caseId","source","target"}
        s,t=v["source"],v["target"]
        assert s[t["start"]:t["end"]]==t["coreQuote"]
        for g in gold[v["caseId"]]["accepted"]:
            assert s[g["start"]:g["end"]]==g["quote"] and g["end"]<=t["start"]
    save(folder/"pre-run-freeze.json",{"timeUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "files":{n:digest(folder/n) for n in ["generator-lock.json","inputs.json","expected.PRIVATE.json","case-review.json"]}})
def generate(folder):
    locked=verify(folder)
    # No expected-value file is read in this mode.
    frozen=read(folder/"pre-run-freeze.json")
    assert digest(folder/"inputs.json")==frozen["files"]["inputs.json"]
    assert not (folder/"raw.json").exists(),"No additional generation trials"
    module=importlib.import_module(locked["variant"])
    rows=[]
    for v in read(folder/"inputs.json"):
        t=time.perf_counter(); out=module.generate(v);out["elapsedSeconds"]=time.perf_counter()-t;rows.append(out)
    save(folder/"raw.json",{"variant":locked["variant"],"inputSha256":digest(folder/"inputs.json"),"results":rows})
def score(folder):
    verify(folder)
    frozen=read(folder/"pre-run-freeze.json")
    assert all(digest(folder/n)==h for n,h in frozen["files"].items())
    inputs,gold,raw=read(folder/"inputs.json"),read(folder/"expected.PRIVATE.json"),read(folder/"raw.json")
    assert raw["inputSha256"]==digest(folder/"inputs.json")
    assert [r["caseId"] for r in raw["results"]]==[v["caseId"] for v in inputs]
    rows=[]
    for v,r in zip(inputs,raw["results"]):
        g=gold[v["caseId"]];s,t=v["source"],v["target"]
        cs=r["candidates"];spans=[(c["start"],c["end"]) for c in cs]
        valid=len(set(spans))==len(spans) and spans==sorted(spans) and r["status"]==("candidates" if cs else "abstain") and r["budgetExceeded"]==(len(cs)>8)
        for i,c in enumerate(cs,1):valid &= (type(c["start"]) is int and type(c["end"]) is int and 0<=c["start"]<c["end"]<=t["start"] and s[c["start"]:c["end"]]==c["quote"] and c["candidateId"]==f"c{i:02d}")
        readings=[{"expected":a,"ranks":[i for i,c in enumerate(cs,1) if all(c[k]==a[k] for k in ["quote","start","end"])]} for a in g["accepted"]]
        matched=any(x["ranks"] for x in readings) if readings else not cs and r["status"]=="abstain"
        issues=[{"quote":c["quote"],"starts":[i for i in range(len(s)) if s.startswith(c["quote"],i)]} for c in cs if sum(s.startswith(c["quote"],i) for i in range(len(s)))!=1]
        rows.append({"caseId":v["caseId"],"source":s,"target":t,"group":g["group"],"readings":readings,
            "pass":bool(matched and valid and len(cs)<=8),"matched":matched,"valid":bool(valid),"withinBudget":len(cs)<=8,
            "candidateCount":len(cs),"status":r["status"],"candidates":cs,"adapterIssues":issues})
    groups={}
    for g in dict.fromkeys(x["group"] for x in rows):
        rs=[x for x in rows if x["group"]==g];groups[g]={"cases":len(rs),"pass":sum(x["pass"] for x in rs),"failed":[x["caseId"] for x in rs if not x["pass"]]}
    main=[x for x in rows if x["group"] in list("ABCDEFGH")]
    gate=bool(main) and all(x["pass"] for x in main) and all(x["pass"] for x in rows if x["group"]!="ambiguousReading")
    summary={"variant":raw["variant"],"cases":len(rows),"groups":groups,"mainPass":sum(x["pass"] for x in main),"mainCases":len(main),
        "valid":sum(x["valid"] for x in rows),"withinBudget":sum(x["withinBudget"] for x in rows),
        "candidateCounts":{"median":statistics.median(x["candidateCount"] for x in rows),"max":max(x["candidateCount"] for x in rows),"total":sum(x["candidateCount"] for x in rows)},
        "failed":[x["caseId"] for x in rows if not x["pass"]],"adapterIncompatible":[x["caseId"] for x in rows if x["adapterIssues"]],
        "generationGatePass":gate,"modelRequests":0,"selectionExecuted":False,"freezeVerified":True}
    save(folder/"scoring.json",rows);save(folder/"summary.json",summary)
    (folder/"REPORT.txt").write_text("候補生成のみの固定集合評価\n"+json.dumps(summary,ensure_ascii=False)+"\n"+"\n".join(json.dumps(x,ensure_ascii=False) for x in rows)+"\n")
    print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["lock","freeze","generate","score"]);p.add_argument("folder");p.add_argument("variant",nargs="?")
    a=p.parse_args();folder=ROOT/a.folder
    if a.mode=="lock":lock(folder,a.variant)
    else:globals()[a.mode](folder)
