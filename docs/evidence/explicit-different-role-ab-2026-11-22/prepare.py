import pathlib,json,hashlib,subprocess,difflib
O=pathlib.Path(__file__).parent;S=pathlib.Path.cwd()/'docs/evidence/explicit-different-integration-2026-11-22'
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
save('preservation-before.json',{str(p):sha(p) for p in pathlib.Path.cwd().rglob('*') if p.is_file() and not any(x in p.parts for x in ['.git','node_modules'])})
(O/'status-before.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
review=(S/'STATIC-REVIEW.txt').read_text();paragraph=review.split('現行systemへ追記する候補とする:\n「',1)[1].split('」\n狙いは',1)[0]
(O/'added-paragraph.txt').write_text(paragraph+'\n')
for n in ['expected.json','criteria-before.json','input.json','schema.json']:(O/n).write_bytes((S/n).read_bytes())
a=json.loads((S/'request.json').read_text());b=json.loads((S/'request.json').read_text());b['messages'][0]['content']+='\n'+paragraph
(O/'A-request.json').write_bytes((S/'request.json').read_bytes());save('B-request.json',b)
c=json.loads(json.dumps(b));c['messages'][0]['content']=c['messages'][0]['content'][:-len('\n'+paragraph)]
assert c==a and b['messages'][1:]==a['messages'][1:]
(O/'request.diff').write_text(''.join(difflib.unified_diff((O/'A-request.json').read_text().splitlines(True),(O/'B-request.json').read_text().splitlines(True),fromfile='A',tofile='B')))
validator=pathlib.Path('/Users/kei/.codex/visualizations/2026/11/20/01a1f8da-a986-7b32-a555-4b8ca6ff7624/dictionary-v3-correction-scope-20261121/structural-validator.py')
(O/'structural-validator.py').write_bytes(validator.read_bytes())
save('plan-before.json',{'trials':{'A':1,'B':1},'order':['A','B'],'noRetries':True,'onlyDifference':'system末尾に保存済み段落を改行1個で追記','differenceVerified':True,'AByteIdenticalToPreviousRequest':True,'priorExpectationsByteIdentical':True,'additionalObservation':'訂正文自体をretractedのclaimQuoteに置かないことも独立採点する。既存期待値は変更しない。','schemaSettingsInputIdentical':True,'model':a['model'],'options':a['options'],'think':a['think'],'stream':a['stream'],'timeoutSeconds':180,'historicalResultsExcluded':True,'limits':'既知入力の各1回。再現性や一般性能、指示だけの因果効果は確定しない。'})
save('frozen-manifest.json',{p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name not in ['preservation-before.json','status-before.txt','frozen-manifest.json']})
print(json.dumps({'paragraph':paragraph,'settings':a['options'],'think':a['think'],'stream':a['stream'],'onlyParagraphDiff':c==a},ensure_ascii=False,indent=2))
