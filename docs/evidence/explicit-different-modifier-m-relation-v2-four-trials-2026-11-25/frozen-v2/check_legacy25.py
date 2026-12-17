import copy,json
from pathlib import Path
from evaluator import evaluate_relation as evaluate_raw_relation,evaluate_modifier,G
def evaluate_relation(value):
 return evaluate_raw_relation(json.dumps(value,ensure_ascii=False) if isinstance(value,dict) else value)
O=Path(__file__).resolve().parent
valid={'relations':[{k:G[k] for k in ['mentionId','nounSpan','temporalSpan','verbSpan']}]}
tests=[]
def check(name,got,expected):
 ok=all(got.get(k)==v for k,v in expected.items());tests.append({'name':name,'actual':got,'expected':expected,'pass':ok})
check('relation exact',evaluate_relation(valid),{'relationPass':True,'modifierPass':None})
for field,value in [('mentionId','wrong'),('nounSpan',{'start':6,'end':10}),('temporalSpan',{'start':0,'end':3}),('verbSpan',None),('verbSpan',{'start':11,'end':15}),('verbSpan',{'start':4,'end':6}),('verbSpan',{'start':True,'end':7}),('verbSpan',{'start':4,'end':99})]:
 v=copy.deepcopy(valid);v['relations'][0][field]=value;check('relation wrong '+field+str(value),evaluate_relation(v),{'relationPass':False})
for name,v in [('duplicate',{'relations':valid['relations']*2}),('empty',{'relations':[]}),('malformed','{'),('extra',dict(valid,answer='x'))]:check(name,evaluate_relation(v),{'structurePass':False,'relationPass':False})
for name,parts,expected in [('M exact',['そのあと使った'],{'prefixIntrusion':False,'necessaryModifierMissing':False,'modifierPass':True}),('M empty',[],{'prefixIntrusion':False,'necessaryModifierMissing':True,'modifierPass':False}),('M time omitted',['使った'],{'prefixIntrusion':False,'necessaryModifierMissing':True,'modifierPass':False}),('M split',['そのあと','使った'],{'modifierPass':True}),('M duplicate',['そのあと使った','そのあと使った'],{'modifierPass':False}),('M order',['使った','そのあと'],{'modifierPass':False})]:check(name,evaluate_modifier(G['quote'],[0,7],parts),expected)
i='今日洗っておいたコップを片付けた。そのあと、昨日台所にあったコップも片付けた。'
check('I broad',evaluate_modifier(i,[22,30],['そのあと、昨日台所にあった']),{'prefixIntrusion':True,'necessaryModifierMissing':False,'modifierPass':False})
check('I exact',evaluate_modifier(i,[22,30],['昨日台所にあった']),{'prefixIntrusion':False,'necessaryModifierMissing':False,'modifierPass':True})
check('I excess and missing',evaluate_modifier(i,[22,30],['そのあと、昨日']),{'prefixIntrusion':True,'necessaryModifierMissing':True,'modifierPass':False})
check('ambiguous',evaluate_modifier('箱と箱',[0,1],['箱']),{'stop':True})
check('not source',evaluate_modifier(G['quote'],[0,7],['架空']),{'stop':True})
check('ID cannot exempt missing',evaluate_modifier(G['quote'],[0,7],[],True,True),{'idPass':True,'nounPositionPass':True,'necessaryModifierMissing':True,'modifierPass':False})
(O/'evaluator-check.json').write_text(json.dumps({'syntheticOnly':True,'modelCalls':0,'tests':tests,'allPass':all(t['pass'] for t in tests)},ensure_ascii=False,indent=2)+'\n')
assert all(t['pass'] for t in tests)
print('synthetic checks:',len(tests),'passed')
