"""v4: additive topic/contrast boundaries and nominal-topic abstention."""
import argparse,hashlib,json,time
from pathlib import Path
from importlib.metadata import version
import previous

VERSION="boundary-proposal-v4-topic-contrast"

def nominal_frame(tokens):
    # Narrow phrase shape only. A verb/adjective before は makes this ineligible.
    significant=[t for t in tokens if t["pos"][0]!="記号"]
    if not significant:return False
    return any(t["pos"][0]=="名詞" for t in significant) and all(
        t["pos"][0] in ["名詞","接頭詞","連体詞"] or
        (t["pos"][0]=="助詞" and t["surface"] in ["の","に"])
        for t in significant)

def generate(value):
    base=previous.generate(value)
    source,end=value["source"],value["target"]["start"]
    left=max([source.rfind(c,0,end) for c in "。！？\n"]+[-1])+1
    tokens=base["tokens"]
    proposed={c["start"]:list(c["boundaryReasons"]) for c in base["candidates"]}
    topic_positions=[]
    for i,t in enumerate(tokens):
        if t["surface"]=="は" and t["pos"][:2]==["助詞","係助詞"] and nominal_frame(tokens[:i]):
            topic_positions.append(left+t["end"])
    # Abstain only if the entire pre-target context is a nominal topic phrase.
    for pos in topic_positions:
        if not source[pos:end].strip(" 、,\t\r\n"):
            return {"caseId":value["caseId"],"version":VERSION,"status":"abstain",
                "reasonCode":"nominal_topic_only","budgetExceeded":False,"candidates":[],"tokens":tokens}
        proposed.setdefault(pos,[]).append("after_nominal_topic_ha")
    for i in range(len(tokens)-2):
        a,b,c=tokens[i:i+3]
        if (a["surface"]=="で" and a["pos"][:2]==["助詞","格助詞"] and
            b["surface"]=="は" and b["pos"][:2]==["助詞","係助詞"] and
            c["surface"]=="なく" and c["pos"][0]=="助動詞" and
            a["end"]==b["start"] and b["end"]==c["start"]):
            pos=left+c["end"]
            if pos<end:proposed.setdefault(pos,[]).append("after_contrast_deha_naku")
    cs=[{"candidateId":f"c{i:02d}","quote":source[s:end],"start":s,"end":end,
         "boundaryReasons":proposed[s]} for i,s in enumerate(sorted(proposed),1)]
    return {"caseId":value["caseId"],"version":VERSION,"status":"candidates" if cs else "abstain",
        "reasonCode":"budget_exceeded" if len(cs)>8 else "boundary_proposals" if cs else base["reasonCode"],
        "budgetExceeded":len(cs)>8,"candidates":cs,"tokens":tokens}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("inputs");parser.add_argument("outputs")
    args=parser.parse_args(); raw=Path(args.inputs).read_bytes(); rows=[]
    for value in json.loads(raw):
        started=time.perf_counter(); row=generate(value)
        row["elapsedSeconds"]=time.perf_counter()-started; rows.append(row)
    output={"inputSha256":hashlib.sha256(raw).hexdigest(),"janomeVersion":version("Janome"),
        "generatorSha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "previousSha256":hashlib.sha256(Path(previous.__file__).read_bytes()).hexdigest(),"results":rows}
    Path(args.outputs).write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n")
