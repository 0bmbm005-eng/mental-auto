"""Evidence-only positional candidate adapter. No model, gold or source-module imports."""
import json

def _object(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError("Duplicate JSON key")
        out[key]=value
    return out

def _span(source,quote,start,end):
    return (type(start) is int and type(end) is int and 0<=start<end<=len(source)
        and isinstance(quote,str) and bool(quote) and source[start:end]==quote)

def validate(payload):
    if not isinstance(payload,dict) or set(payload)!={"caseId","source","target","candidates"}:raise ValueError("Invalid payload fields")
    if not isinstance(payload["caseId"],str) or not payload["caseId"] or not isinstance(payload["source"],str):raise ValueError("Invalid case/source")
    target=payload["target"]
    if not isinstance(target,dict) or set(target)!={"mentionId","coreQuote","start","end"}:raise ValueError("Invalid target fields")
    if not isinstance(target["mentionId"],str) or not target["mentionId"] or not _span(payload["source"],target["coreQuote"],target["start"],target["end"]):raise ValueError("Invalid target")
    cs=payload["candidates"]
    if not isinstance(cs,list) or len(cs)>8:raise ValueError("Invalid candidate budget")
    ids=set();spans=set();ordered=[]
    for c in cs:
        if not isinstance(c,dict) or set(c)!={"candidateId","quote","start","end"}:raise ValueError("Invalid candidate fields")
        if not isinstance(c["candidateId"],str) or not c["candidateId"] or c["candidateId"] in ids:raise ValueError("Invalid/duplicate candidate ID")
        if not _span(payload["source"],c["quote"],c["start"],c["end"]) or c["end"]>target["start"]:raise ValueError("Invalid candidate span")
        span=(c["start"],c["end"])
        if span in spans:raise ValueError("Duplicate candidate position")
        ids.add(c["candidateId"]);spans.add(span);ordered.append(span)
    if ordered!=sorted(ordered):raise ValueError("Candidate order changed")
    return payload

def response_schema(payload):
    validate(payload)
    if not payload["candidates"]:raise ValueError("Abstention has no selection request")
    return {"type":"object","properties":{
        "caseId":{"type":"string","enum":[payload["caseId"]]},
        "mentionId":{"type":"string","enum":[payload["target"]["mentionId"]]},
        "candidateId":{"type":"string","enum":[c["candidateId"] for c in payload["candidates"]]}},
        "required":["caseId","mentionId","candidateId"],"additionalProperties":False}

def decode(payload,content):
    validate(payload)
    if not payload["candidates"]:raise ValueError("Unexpected model response for abstention")
    value=json.loads(content,object_pairs_hook=_object)
    if not isinstance(value,dict) or set(value)!={"caseId","mentionId","candidateId"}:raise ValueError("Invalid response fields")
    if value["caseId"]!=payload["caseId"] or value["mentionId"]!=payload["target"]["mentionId"]:raise ValueError("Wrong case or target")
    if not isinstance(value["candidateId"],str):raise ValueError("Invalid candidate ID type")
    candidates=payload["candidates"]
    matches=[(i,c) for i,c in enumerate(candidates,1) if c["candidateId"]==value["candidateId"]]
    if len(matches)!=1:raise ValueError("Unknown/ambiguous candidate ID")
    rank,c=matches[0]
    return {"caseId":value["caseId"],"mentionId":value["mentionId"],"candidateId":c["candidateId"],
        "selectedQuote":c["quote"],"start":c["start"],"end":c["end"],"rank":rank}
