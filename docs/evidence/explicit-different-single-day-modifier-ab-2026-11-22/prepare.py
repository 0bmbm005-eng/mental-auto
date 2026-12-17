import pathlib,json,hashlib,subprocess,difflib
O=pathlib.Path(__file__).parent;S=pathlib.Path.cwd()/'docs/evidence/explicit-different-single-day-2026-11-22'
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
save('preservation-before.json',{str(p):sha(p) for p in pathlib.Path.cwd().rglob('*') if p.is_file() and not any(x in p.parts for x in ['.git','node_modules'])})
(O/'status-before.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
for n in ['expected-before.json','criteria-before.json','input.json','schema.json','structural-validator.py']:(O/n).write_bytes((S/n).read_bytes())
paragraph=(S/'MODIFIER-CLAUSE-INSTRUCTION-CANDIDATE.txt').read_text().rstrip('\n');assert '\n' not in paragraph
(O/'added-paragraph.txt').write_bytes((S/'MODIFIER-CLAUSE-INSTRUCTION-CANDIDATE.txt').read_bytes())
a=json.loads((S/'request.json').read_text());b=json.loads(json.dumps(a));b['messages'][0]['content']+='\n'+paragraph
(O/'A-request.json').write_bytes((S/'request.json').read_bytes());save('B-request.json',b)
back=json.loads(json.dumps(b));back['messages'][0]['content']=back['messages'][0]['content'][:-len('\n'+paragraph)];assert back==a
(O/'request.diff').write_text(''.join(difflib.unified_diff((O/'A-request.json').read_text().splitlines(True),(O/'B-request.json').read_text().splitlines(True),fromfile='A',tofile='B')))
save('plan-before.json',{'scope':'今回新規A1回・B1回。順序A→B。再試行なし。過去結果を集計しない。','differenceOnlySavedParagraph':True,'AByteIdenticalToSingleDayRequest':True,'inputSchemaModelSettingsCommon':True,'expectationsByteIdentical':True,'criteriaScopeNote':'criteria-before.jsonのscopeは前回原本。今回は本planの範囲を適用。期待値・採点条件は維持。','settings':{k:a[k] for k in ['model','options','think','stream']},'timeoutSeconds':180,'unverified':['2日条件','別の修飾節','再現性','一般性能']})
save('frozen-manifest.json',{p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name not in ['preservation-before.json','status-before.txt','frozen-manifest.json']})
print('A同一・候補段落だけの差分・期待値同一を確認')
