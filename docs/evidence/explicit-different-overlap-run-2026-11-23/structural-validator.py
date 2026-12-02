import json,pathlib
O=pathlib.Path(__file__).parent
def read(n): return json.loads((O/n).read_text())
def save(n,x): (O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
errors=[]
def validate(v,s,p='$'):
    types={'object':dict,'array':list,'string':str}
    if not isinstance(v,types[s['type']]): errors.append(p+': wrong type'); return
    if 'enum' in s and v not in s['enum']: errors.append(p+': enum')
    if isinstance(v,dict):
        if set(v)!=set(s['required']): errors.append(p+': keys')
        for k,val in v.items():
            if k in s['properties']: validate(val,s['properties'][k],p+'.'+k)
    if isinstance(v,list):
        if len(v)<s.get('minItems',0) or len(v)>s.get('maxItems',float('inf')): errors.append(p+': length')
        for i,val in enumerate(v): validate(val,s['items'],p+'['+str(i)+']')
    if isinstance(v,str) and len(v)<s.get('minLength',0): errors.append(p+': empty')
