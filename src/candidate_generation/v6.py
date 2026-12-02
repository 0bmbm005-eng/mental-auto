"""v5: additive nominal-topic mo, ato-de and copula de-naku hypotheses."""
import v4
VERSION="boundary-proposal-v6-subject-conditional-ato"
def generate(value):
    base=v4.generate(value)
    source,end=value["source"],value["target"]["start"]
    left=max([source.rfind(c,0,end) for c in "。！？\n"]+[-1])+1
    ts=base["tokens"]
    starts={c["start"]:list(c["boundaryReasons"]) for c in base["candidates"]}
    for i,t in enumerate(ts):
        if t["surface"]=="も" and t["pos"][:2]==["助詞","係助詞"] and v4.nominal_frame(ts[:i]):
            pos=left+t["end"]
            if not source[pos:end].strip(" 、,\t\r\n"):
                return {"caseId":value["caseId"],"version":VERSION,"status":"abstain","reasonCode":"nominal_topic_mo_only","budgetExceeded":False,"candidates":[],"tokens":ts}
            starts.setdefault(pos,[]).append("after_nominal_topic_mo")
        if t["surface"]=="後" and t["pos"][:2]==["名詞","非自立"] and i>0 and i+1<len(ts):
            particle=ts[i+1];previous=i-1
            while previous>=0 and ts[previous]["pos"][0]=="助動詞":previous-=1
            if (particle["surface"]=="で" and particle["pos"][:2]==["助詞","格助詞"] and
                previous>=0 and ts[previous]["pos"][0]=="動詞" and
                all(ts[j]["end"]==ts[j+1]["start"] for j in range(previous,i+1))):
                pos=left+particle["end"]
                if pos<end:starts.setdefault(pos,[]).append("after_predicate_ato_de")
        if i>0 and i+1<len(ts):
            following=ts[i+1]
            if (t["surface"]=="で" and t["pos"][0]=="助動詞" and
                following["surface"]=="なく" and following["pos"][0]=="助動詞" and
                ts[i-1]["pos"][0]=="名詞" and ts[i-1]["end"]==t["start"] and t["end"]==following["start"]):
                pos=left+following["end"]
                if pos<end:starts.setdefault(pos,[]).append("after_nominal_copula_de_naku")
    cs=[{"candidateId":f"c{i:02d}","quote":source[s:end],"start":s,"end":end,"boundaryReasons":starts[s]} for i,s in enumerate(sorted(starts),1)]
    return {"caseId":value["caseId"],"version":VERSION,"status":"candidates" if cs else "abstain",
        "reasonCode":"budget_exceeded" if len(cs)>8 else "boundary_proposals" if cs else base["reasonCode"],
        "budgetExceeded":len(cs)>8,"candidates":cs,"tokens":ts}

_v5_generate=generate
def generate(value):
    base=_v5_generate(value)
    source,end=value["source"],value["target"]["start"]
    left=max([source.rfind(c,0,end) for c in "。！？\n"]+[-1])+1
    ts=base["tokens"]
    starts={c["start"]:list(c["boundaryReasons"]) for c in base["candidates"]}
    for i,t in enumerate(ts):
        if t["surface"]=="が" and t["pos"][:2]==["助詞","格助詞"] and v4.nominal_frame(ts[:i]):
            pos=left+t["end"]
            if not source[pos:end].strip(" 、,\t\r\n"):
                return {"caseId":value["caseId"],"version":VERSION,"status":"abstain","reasonCode":"nominal_subject_ga_only","budgetExceeded":False,"candidates":[],"tokens":ts}
            starts.setdefault(pos,[]).append("after_nominal_subject_ga")
        if i>0 and t["surface"]=="と" and t["pos"][:2]==["助詞","接続助詞"]:
            previous=i-1
            while previous>=0 and ts[previous]["pos"][0]=="助動詞":previous-=1
            if previous>=0 and ts[previous]["pos"][0]=="動詞":
                pos=left+t["end"]
                if pos<end:starts.setdefault(pos,[]).append("after_predicate_conditional_to")
        if t["surface"]=="あと" and t["pos"][0]=="名詞" and i>0 and i+1<len(ts):
            particle=ts[i+1];previous=i-1
            while previous>=0 and ts[previous]["pos"][0]=="助動詞":previous-=1
            if (particle["surface"] in ["に","で"] and particle["pos"][:2]==["助詞","格助詞"] and
                previous>=0 and ts[previous]["pos"][0]=="動詞" and
                all(ts[j]["end"]==ts[j+1]["start"] for j in range(previous,i+1))):
                pos=left+particle["end"]
                if pos<end:starts.setdefault(pos,[]).append("after_predicate_hiragana_ato_particle")
    cs=[{"candidateId":f"c{i:02d}","quote":source[s:end],"start":s,"end":end,"boundaryReasons":starts[s]} for i,s in enumerate(sorted(starts),1)]
    return {"caseId":value["caseId"],"version":VERSION,"status":"candidates" if cs else "abstain",
        "reasonCode":"budget_exceeded" if len(cs)>8 else "boundary_proposals" if cs else base["reasonCode"],
        "budgetExceeded":len(cs)>8,"candidates":cs,"tokens":ts}
