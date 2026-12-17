"""Janome boundary hypotheses; takes source and target only."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from importlib.metadata import version
from janome.tokenizer import Tokenizer
import control
import baseline

TOKENIZER=Tokenizer()
VERSION="boundary-proposal-v3-janome"

def analyze(prefix):
    cursor=0
    rows=[]
    for token in TOKENIZER.tokenize(prefix):
        start=prefix.find(token.surface,cursor)
        if start<0 or prefix[cursor:start].strip():
            raise ValueError("Tokenizer cannot align to unchanged source")
        end=start+len(token.surface)
        rows.append({"surface":token.surface,"pos":token.part_of_speech.split(","),
            "base":token.base_form,"start":start,"end":end})
        cursor=end
    if prefix[cursor:].strip():raise ValueError("Unaligned tokenization suffix")
    return rows

def generate(value):
    base=control.generate(value)
    source,end=value["source"],value["target"]["start"]
    left=max([source.rfind(c,0,end) for c in "。！？\n"]+[-1])+1
    tokens=analyze(source[left:end])
    significant=[t for t in tokens if t["pos"][0]!="記号"]
    # Exact two-token shape, not a general deletion of pronouns inside modifiers.
    pronoun_topic=(len(significant)==2 and significant[0]["pos"][:2]==["名詞","代名詞"]
        and significant[1]["surface"]=="は" and significant[1]["pos"][:2]==["助詞","係助詞"])
    if pronoun_topic:
        return {"caseId":value["caseId"],"version":VERSION,"status":"abstain",
            "reasonCode":"pronoun_topic_only","budgetExceeded":False,"candidates":[],"tokens":tokens}
    proposed={c["start"]:list(c["boundaryReasons"]) for c in base["candidates"]}
    for i,t in enumerate(tokens):
        if t["surface"]!="後" or t["pos"][:2]!=["名詞","非自立"] or i==0 or i+1>=len(tokens):continue
        particle=tokens[i+1]
        if particle["surface"]!="に" or particle["pos"][:2]!=["助詞","格助詞"]:continue
        previous=i-1
        while previous>=0 and tokens[previous]["pos"][0]=="助動詞":previous-=1
        if previous<0 or tokens[previous]["pos"][0]!="動詞":continue
        if any(tokens[j]["end"]!=tokens[j+1]["start"] for j in range(previous,i+1)):continue
        start=left+particle["end"]
        if start<end:proposed.setdefault(start,[]).append("after_verb_aux_attributive_ato_ni")
    candidates=[{"candidateId":f"c{i:02d}","quote":source[s:end],"start":s,"end":end,
        "boundaryReasons":proposed[s]} for i,s in enumerate(sorted(proposed),1)]
    return {"caseId":value["caseId"],"version":VERSION,"status":"candidates" if candidates else "abstain",
        "reasonCode":"budget_exceeded" if len(candidates)>8 else "boundary_proposals" if candidates else base["reasonCode"],
        "budgetExceeded":len(candidates)>8,"candidates":candidates,"tokens":tokens}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("inputs")
    parser.add_argument("outputs")
    args=parser.parse_args()
    raw=Path(args.inputs).read_bytes()
    rows=[]
    for value in json.loads(raw):
        started=time.perf_counter()
        row=generate(value)
        row["elapsedSeconds"]=time.perf_counter()-started
        rows.append(row)
    output={"inputSha256":hashlib.sha256(raw).hexdigest(),"janomeVersion":version("Janome"),
        "generatorSha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "controlSha256":hashlib.sha256(Path(control.__file__).read_bytes()).hexdigest(),
        "baselineSha256":hashlib.sha256(Path(baseline.__file__).read_bytes()).hexdigest(),"results":rows}
    Path(args.outputs).write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n")
