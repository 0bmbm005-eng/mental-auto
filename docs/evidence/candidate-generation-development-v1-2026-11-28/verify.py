"""Engineering checks, not heldout accuracy evaluation or model trials."""
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("generator",ROOT/"generate.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def value(source,noun):
    start=source.rindex(noun)
    return {"caseId":"engineering-probe","source":source,
        "target":{"mentionId":"t","coreQuote":noun,"start":start,"end":start+len(noun)}}

checks=[]
v=value("私は袋を運んだ。","袋")
try:
    module.generate({**v,"expectedQuote":"anything"})
except ValueError:
    checks.append({"check":"reject_gold_input_key","pass":True})
else:
    raise AssertionError("Gold key was accepted")

for source,noun,expected in [
    ("😀昨日洗った布をしまった。","布","昨日洗った"),
    ("か\u3099、昨日洗った布をしまった。","布","昨日洗った"),
]:
    r=module.generate(value(source,noun))
    assert any(c["quote"]==expected and source[c["start"]:c["end"]]==expected for c in r["candidates"])
    checks.append({"check":"codepoint_preservation","source":source,"output":r,"pass":True})

overflow=module.generate(value("昨日、"*10+"袋を運んだ。","袋"))
assert overflow["budgetExceeded"] and len(overflow["candidates"])>8 and overflow["reasonCode"]=="budget_exceeded"
checks.append({"check":"overflow_preserved_and_flagged","candidateCount":len(overflow["candidates"]),"pass":True})

limitations=[]
for source,noun,expected in [
    ("私は袋を運んだ。","袋",None),
    ("食事を終えてさっき洗った皿をしまった。","皿","さっき洗った"),
]:
    r=module.generate(value(source,noun))
    covered=(r["status"]=="abstain") if expected is None else any(c["quote"]==expected for c in r["candidates"])
    assert not covered,"Expected limitation did not reproduce; review assertion"
    limitations.append({"source":source,"expectedQuote":expected,"output":r,
        "semanticPass":covered,"purpose":"known limitation demonstration, not heldout"})

result={"engineeringChecks":checks,"knownLimitations":limitations,
    "heldoutEvaluation":False,"modelRequests":0}
(ROOT/"engineering-checks.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print("Engineering invariants: 4/4; semantic limitation demonstrations: 2/2 reproduced (both fail)")
