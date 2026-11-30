from evaluator import strict_loads,evaluate_relation

def assess(raw):
 try:outer=strict_loads(raw)
 except (ValueError,TypeError,UnicodeError,RecursionError) as e:
  return {'transportEnvelopePass':False,'relationEvaluation':None,'reason':'invalid/duplicate outer JSON: '+str(e)}
 if type(outer) is not dict or outer.get('done') is not True or outer.get('done_reason')!='stop' or type(outer.get('message')) is not dict or outer['message'].get('role')!='assistant' or type(outer['message'].get('content')) is not str:
  return {'transportEnvelopePass':False,'relationEvaluation':None,'reason':'missing/invalid/incomplete envelope'}
 return {'transportEnvelopePass':True,'model':outer.get('model'),'contentRaw':outer['message']['content'],'relationEvaluation':evaluate_relation(outer['message']['content'])}
