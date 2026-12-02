from pathlib import Path
import json,copy
from evaluator import evaluate_relation,G
O=Path(__file__).resolve().parent;T=[]
valid={'relations':[{k:G[k] for k in ['mentionId','nounSpan','temporalSpan','verbSpan']}]}
raw=json.dumps(valid,ensure_ascii=False,separators=(',',':'));needle='"verbSpan":{"start":4,"end":7}'
def check(name,v,expected):
 text=v if isinstance(v,(str,bytes)) else json.dumps(v,ensure_ascii=False,separators=(',',':'))
 actual=evaluate_relation(text);T.append({'name':name,'raw':text.decode('utf-8','replace') if isinstance(text,bytes) else text,'expected':expected,'actual':actual,'pass':all(actual.get(k)==value for k,value in expected.items())})
check('correct',raw,{'relationPass':True,'verbPositionPass':True})
check('identical duplicate verbSpan',raw.replace(needle,needle+','+needle),{'structurePass':False,'relationPass':False})
wrong='"verbSpan":{"start":11,"end":15}'
check('conflict correct first',raw.replace(needle,needle+','+wrong),{'structurePass':False,'relationPass':False})
check('conflict correct last',raw.replace(needle,wrong+','+needle),{'structurePass':False,'relationPass':False})
check('escaped duplicate key',raw.replace(needle,needle+',"verb\\u0053pan":{"start":4,"end":7}'),{'structurePass':False,'relationPass':False})
check('nested identical start',raw.replace('"start":4','"start":4,"start":4'),{'structurePass':False,'relationPass':False})
check('duplicate root key','{"relations":[],"relations":'+json.dumps(valid['relations'])+'}',{'structurePass':False,'relationPass':False})
check('identical answer array',{'relations':valid['relations']*2},{'structurePass':False,'relationPass':False})
v=copy.deepcopy(valid);v['relations'].append(copy.deepcopy(v['relations'][0]));v['relations'][1]['verbSpan']={'start':11,'end':15};check('conflict array correct first',v,{'structurePass':False,'relationPass':False});v['relations'].reverse();check('conflict array correct last',v,{'structurePass':False,'relationPass':False})
for key in ['mentionId','nounSpan','temporalSpan','verbSpan']:
 v=copy.deepcopy(valid);del v['relations'][0][key];check('missing '+key,v,{'structurePass':False,'relationPass':False})
for field,val in [('verbSpan',None),('verbSpan',{'start':11,'end':15}),('nounSpan',{'start':6,'end':10}),('temporalSpan',{'start':0,'end':3}),('mentionId','unknown')]:
 v=copy.deepcopy(valid);v['relations'][0][field]=val;check('semantic '+field+str(val),v,{'structurePass':True,'relationPass':False})
for val in [{'start':-1,'end':7},{'start':4,'end':99},{'start':7,'end':4},{'start':4,'end':4},{'start':True,'end':7},{'start':4.0,'end':7},{'start':'4','end':7},[4,7],{},'unknown',{'start':4,'end':7,'quote':'使った'},{'start':4}]:
 v=copy.deepcopy(valid);v['relations'][0]['verbSpan']=val;check('invalid span '+str(val),v,{'structurePass':False,'relationPass':False})
v=copy.deepcopy(valid);v['relations'][0]['unknownSpan']={'start':4,'end':7};check('unknown span field',v,{'structurePass':False,'relationPass':False})
for name,v in [('missing answers',{}),('empty answers',{'relations':[]}),('wrong array type',{'relations':{}}),('wrong item type',{'relations':[None]}),('trailing content',raw+'{}'),('fenced','```json\n'+raw+'\n```'),('NaN',raw.replace('"start":4','"start":NaN')),('Infinity',raw.replace('"start":4','"start":Infinity')),('root null','null')]:check(name,v,{'structurePass':False,'relationPass':False})
check('utf8 bytes',raw.encode('utf-8'),{'relationPass':True})
# Dict input must not bypass raw parsing. Persist a separate boundary assertion.
boundary=evaluate_relation(valid);assert boundary['relationPass'] is False
(O/'v2-test-results.json').write_text(json.dumps({'syntheticOnly':True,'modelCalls':0,'tests':T,'rawBoundaryDictRejected':boundary,'allPass':all(x['pass'] for x in T)},ensure_ascii=False,indent=2)+'\n')
assert all(x['pass'] for x in T)
print('additional raw tests:',len(T),'passed; predecoded dict rejected')
