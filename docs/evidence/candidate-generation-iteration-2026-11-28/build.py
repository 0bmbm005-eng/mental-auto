"""Prepare annotations and novelty audit, never invoke a generator."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
folder=ROOT/sys.argv[1]
assert (folder/"generator-lock.json").exists() and not (folder/"raw.json").exists()
specs=json.loads((folder/"specs.json").read_text());assert len(specs)==40
inputs=[];gold={}
for cid,group,source,noun,nth,quotes in specs:
    starts=[i for i in range(len(source)) if source.startswith(noun,i)]
    start=starts[nth]
    inputs.append({"caseId":cid,"source":source,"target":{"mentionId":cid+"-target","coreQuote":noun,"start":start,"end":start+len(noun)}})
    accepted=[]
    for q in quotes:
        a=start-len(q);assert a>=0 and source[a:start]==q
        accepted.append({"quote":q,"start":a,"end":start})
    gold[cid]={"group":group,"accepted":accepted,"annotation":"fixed author reading; synthetic, not independent blind annotation"}
    if group=="ambiguousReading":gold[cid]["readings"]=["先頭の時間が修飾節に係る読み（含む）","先頭の時間が主動作に係る読み（含まない）"]
assert len({x["caseId"] for x in inputs})==40
prior=[]
base=ROOT.parent/"candidate-generation-development-v4-2026-11-28"/"inputs.json"
prior+=json.loads(base.read_text())
for p in ROOT.glob("cycle*-heldout/inputs.json"):
    if p.parent!=folder:prior+=json.loads(p.read_text())
assert not ({x["source"] for x in inputs}&{x["source"] for x in prior})
similar=[]
for x in inputs:
    for y in prior:
        if x["source"].replace(x["target"]["coreQuote"],"<TARGET>")==y["source"].replace(y["target"]["coreQuote"],"<TARGET>"):
            similar.append({"caseId":x["caseId"],"priorId":y["caseId"]})
for n,v in [("inputs.json",inputs),("expected.PRIVATE.json",gold),("case-review.json",{
    "cases":40,"exactNovel":True,"targetNounOnlyTemplateMatches":similar,"priorReferences":len(prior),
    "codepointChecked":True,"annotationLimit":"Author annotation; construction similarities remain. Ambiguous readings separated.",
    "buildSha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"specsSha256":hashlib.sha256((folder/"specs.json").read_bytes()).hexdigest()})]:
    (folder/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
print("Prepared 40 cases with no exact prior source overlap")
