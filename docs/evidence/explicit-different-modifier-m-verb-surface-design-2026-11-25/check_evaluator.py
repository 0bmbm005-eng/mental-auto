from pathlib import Path
import json,copy
from evaluator import evaluate,G
O=Path(__file__).resolve().parent;tests=[]
def response(s):return {'relations':[{'mentionId':'c002','verbSurface':s}]}
def check(name,value,expected,gold=None):
 raw=value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,separators=(',',':'))
 result=evaluate(raw,gold);tests.append({'name':name,'raw':raw,'goldOverride':gold,'expected':expected,'actual':result,'pass':all(result.get(k)==v for k,v in expected.items())})
check('correct provisional surface',response('使った'),{'structurePass':True,'surfaceBoundaryPass':True,'provisionalSurfaceMatch':True,'conditionalSemanticMatch':True,'semanticMatch':None,'conditionalPass':True,'overall':None})
check('different complete verb',response('片付けた'),{'surfaceBoundaryPass':True,'conditionalSemanticMatch':False,'semanticMatch':None,'conditionalPass':False,'overall':None})
check('particle included',response('を片付けた'),{'surfaceInSource':True,'surfaceBoundaryPass':False,'conditionalSemanticMatch':None,'overall':False})
check('ending omitted',response('使っ'),{'surfaceInSource':True,'surfaceBoundaryPass':False,'conditionalSemanticMatch':None,'overall':False})
check('particle and ending omitted',response('を片付'),{'surfaceInSource':True,'surfaceBoundaryPass':False,'conditionalSemanticMatch':None,'overall':False})
check('extra explanation string',response('係り先は使ったです'),{'surfaceInSource':False,'surfaceBoundaryPass':False,'overall':False})
check('extra explanation key',dict(response('使った'),explanation='説明'),{'structurePass':False,'overall':False})
check('trailing explanation',json.dumps(response('使った'),ensure_ascii=False)+'説明',{'structurePass':False,'overall':False})
check('fenced', '```json\n'+json.dumps(response('使った'))+'\n```',{'structurePass':False,'overall':False})
for name,value in [('empty answers',{'relations':[]}),('missing verb',{'relations':[{'mentionId':'c002'}]}),('wrong type',response(123)),('unknown span',{'relations':[{'mentionId':'c002','verbSurface':'使った','verbSpan':{'start':4,'end':7}}]}),('duplicate answers',{'relations':response('使った')['relations']*2}),('root array',[])]:check(name,value,{'structurePass':False,'overall':False})
check('null',response(None),{'structurePass':True,'conditionalSemanticMatch':None,'conditionalPass':False,'overall':None})
check('unknown source-valid text',response('そのあと'),{'surfaceInSource':True,'surfaceBoundaryPass':False,'conditionalSemanticMatch':None,'overall':False})
check('dictionary form not in source',response('使う'),{'surfaceInSource':False,'surfaceBoundaryPass':False,'overall':False})
check('leading space no trim',response(' 使った'),{'surfaceInSource':False,'surfaceBoundaryPass':False,'overall':False})
v=response('使った');v['relations'][0]['mentionId']='unknown';check('wrong id no exemption',v,{'idPass':False,'conditionalSemanticMatch':True,'conditionalPass':False,'overall':False})
for name,s in [('same duplicate','"使った","verbSurface":"使った"'),('correct first','"使った","verbSurface":"片付けた"'),('correct last','"片付けた","verbSurface":"使った"')]:
 check(name,'{"relations":[{"mentionId":"c002","verbSurface":'+s+'}]}',{'structurePass':False,'overall':False})
# An artificial source is used solely to test ambiguity handling, not a new model case.
g=copy.deepcopy(G);g['quote']='使った皿と使った皿。';g['predicateInventory']=[{'surface':'使った','span':[i,i+3]} for i in range(len(g['quote'])) if g['quote'].startswith('使った',i)];g['provisionalExpectedSpan']=[0,3];g['readingResolved']=True;g['excludedSpans']=[]
check('same surface repeated no occurrence success',response('使った'),{'surfaceBoundaryPass':True,'provisionalSurfaceMatch':True,'occurrenceUnique':False,'specificOccurrenceMatch':None,'conditionalSemanticMatch':None,'conditionalPass':False,'overall':None},g)
result={'syntheticOnly':True,'modelCalls':0,'allPass':all(x['pass'] for x in tests),'tests':tests}
(O/'evaluator-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
assert result['allPass'],[x['name'] for x in tests if not x['pass']]
print('synthetic tests:',len(tests),'passed; interpretation remains unresolved')
