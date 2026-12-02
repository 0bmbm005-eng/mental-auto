"""Merge preserved annotations and freeze a development comparison."""
import datetime,hashlib,json,sys
from pathlib import Path
from importlib.metadata import version
import janome
ROOT=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_text())
def save(n,x):(ROOT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not (ROOT/"raw-v3.json").exists() and not (ROOT/"raw-v4.json").exists()
prior=ROOT.parent/"candidate-generation-development-v3-2026-11-28"
heldout=ROOT.parent/"candidate-generation-v3-heldout-forty-2026-11-28"
assert digest(ROOT/"previous.py")==digest(prior/"generate.py")
for n in ["control.py","baseline.py"]:assert digest(ROOT/n)==digest(prior/n)
inputs=[]; gold={}; provenance=[]
for folder,label in [(prior,"known"),(heldout,"former-heldout")]:
    expected=load(folder/"expected.PRIVATE.json")
    for value in load(folder/"inputs.json"):
        old_id=value["caseId"];new_id=old_id if label=="known" else "FORMER-"+old_id
        g=expected[old_id]
        new={**value,"caseId":new_id}
        if label=="known":
            accepted=[] if g["expectedQuote"] is None else [{"quote":g["expectedQuote"],"start":g["expectedSpan"][0],"end":g["expectedSpan"][1]}]
            annotation={"group":"known86" if old_id.startswith("DEV") else "development17","accepted":accepted}
        else:
            annotation={"group":"formerMain32" if g["main"] else "diagnostic8","diagnosticType":g["group"],"accepted":g["accepted"]}
        inputs.append(new);gold[new_id]=annotation
        provenance.append({"caseId":new_id,"originalCaseId":old_id,"folder":folder.name,
            "inputSha256":digest(folder/"inputs.json"),"goldSha256":digest(folder/"expected.PRIVATE.json")})
assert len(inputs)==len({x["caseId"] for x in inputs})==143
identities={}
for x in inputs:
    identity=(x["source"],x["target"]["start"],x["target"]["end"])
    ids=identities.setdefault(identity,[])
    if ids:assert gold[ids[0]]["accepted"]==gold[x["caseId"]]["accepted"],"Conflicting duplicate annotations"
    ids.append(x["caseId"])
save("duplicate-audit.json",{"references":len(inputs),"uniqueSourceTargets":len(identities),
    "duplicateGroups":[v for v in identities.values() if len(v)>1],
    "policy":"Preserve historical group denominators, disclose duplicates; gold agreement required"})
for v in inputs:
    source,t=v["source"],v["target"]
    assert source[t["start"]:t["end"]]==t["coreQuote"]
    for g in gold[v["caseId"]]["accepted"]:assert source[g["start"]:g["end"]]==g["quote"]
save("inputs.json",inputs);save("expected.PRIVATE.json",gold);save("provenance.json",provenance)
package=Path(janome.__file__).parent
names=["generate.py","previous.py","control.py","baseline.py","prepare.py","RULES.txt","inputs.json","expected.PRIVATE.json","provenance.json","duplicate-audit.json"]
save("pre-run-freeze.json",{"lockedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "python":sys.version,"janomeVersion":version("Janome"),"janomeRoot":str(package),
    "janomeFiles":{str(p.relative_to(package)):digest(p) for p in sorted(package.rglob("*")) if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc"},
    "files":{n:digest(ROOT/n) for n in names}})
print("Fixed identical 143 development inputs and gold, rules and Janome dictionary")
