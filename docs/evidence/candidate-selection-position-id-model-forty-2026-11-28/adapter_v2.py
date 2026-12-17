"""Bind positional candidate selection to the exact frozen selection payload."""
import hashlib,json
import adapter as v1

PROTOCOL="position-id-v2"
def identity(payload):
    v1.validate(payload)
    raw=json.dumps({"protocol":PROTOCOL,"payload":payload},ensure_ascii=False,sort_keys=True,separators=(",",":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def bind(payload):
    # Round trip avoids aliasing caller-owned mutable dictionaries.
    cloned=json.loads(json.dumps(payload,ensure_ascii=False))
    return {**cloned,"requestId":identity(cloned)}

def validate(request):
    if not isinstance(request,dict) or set(request)!={"caseId","source","target","candidates","requestId"}:raise ValueError("Invalid bound request fields")
    payload={k:v for k,v in request.items() if k!="requestId"}
    expected=identity(payload)
    if not isinstance(request["requestId"],str) or request["requestId"]!=expected:raise ValueError("Request payload changed after binding")
    return payload

def response_schema(request):
    payload=validate(request)
    schema=v1.response_schema(payload)
    schema["properties"]["requestId"]={"type":"string","enum":[request["requestId"]]}
    schema["required"].append("requestId")
    return schema

def decode(request,content):
    payload=validate(request)
    value=json.loads(content,object_pairs_hook=v1._object)
    if not isinstance(value,dict) or set(value)!={"caseId","mentionId","candidateId","requestId"}:raise ValueError("Invalid bound response fields")
    if value["requestId"]!=request["requestId"]:raise ValueError("Stale/wrong request ID")
    mapped=v1.decode(payload,json.dumps({k:v for k,v in value.items() if k!="requestId"},ensure_ascii=False))
    return {**mapped,"requestId":request["requestId"]}
