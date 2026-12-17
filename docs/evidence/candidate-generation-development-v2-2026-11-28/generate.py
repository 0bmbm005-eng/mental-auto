"""Conservative discourse-only abstention and conjunctive boundary proposals."""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path
import baseline

VERSION = "boundary-proposal-v2"
# Whole-prefix recognition only. No partial stripping of a modifier.
FRAME = re.compile(r"(?:(?:私は|僕は|自分は|彼は|彼女は|昨日は|今日は|今朝は|昨夜は|昨日|今日|今朝|昨夜|そのあと|その後|それから)|[、,\s])*")
# Surface hypotheses, not assertions that these are independent clauses.
# Keeping original candidates protects nested/serial modifiers from pruning.
CONJUNCTIVE_END = re.compile(r"って|いて|いで|んで|して|せて|えて|めて|きて|けて|りて")

def generate(value):
    base = baseline.generate(value)  # validates input; receives no gold
    source, target = value["source"], value["target"]
    end = target["start"]
    left = max([source.rfind(c, 0, end) for c in "。！？\n"]+[-1])+1
    prefix = source[left:end]
    if FRAME.fullmatch(prefix):
        return {"caseId":value["caseId"],"version":VERSION,"status":"abstain",
            "reasonCode":"discourse_frame_only","budgetExceeded":False,"candidates":[]}
    proposed = {c["start"]:list(c["boundaryReasons"]) for c in base["candidates"]}
    for match in CONJUNCTIVE_END.finditer(prefix):
        start = left+match.end()
        if start < end:
            proposed.setdefault(start,[]).append("after_conjunctive_ending_hypothesis")
    candidates = [{"candidateId":f"c{i:02d}","quote":source[start:end],
        "start":start,"end":end,"boundaryReasons":proposed[start]}
        for i,start in enumerate(sorted(proposed),1)]
    return {"caseId":value["caseId"],"version":VERSION,"status":"candidates" if candidates else "abstain",
        "reasonCode":"budget_exceeded" if len(candidates)>8 else "boundary_proposals",
        "budgetExceeded":len(candidates)>8,"candidates":candidates}

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("inputs")
    parser.add_argument("outputs")
    args=parser.parse_args()
    raw=Path(args.inputs).read_bytes()
    output=[]
    for value in json.loads(raw):
        started=time.perf_counter()
        result=generate(value)
        result["elapsedSeconds"]=time.perf_counter()-started
        output.append(result)
    Path(args.outputs).write_text(json.dumps({"inputSha256":hashlib.sha256(raw).hexdigest(),
        "generatorSha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "baselineSha256":hashlib.sha256(Path(baseline.__file__).read_bytes()).hexdigest(),
        "results":output},ensure_ascii=False,indent=2)+"\n")
