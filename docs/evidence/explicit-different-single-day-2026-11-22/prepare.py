import pathlib,json,hashlib,subprocess,difflib
O=pathlib.Path(__file__).parent;S=pathlib.Path.cwd()/'docs/evidence/explicit-different-role-ab-2026-11-22'
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
save('preservation-before.json',{str(p):sha(p) for p in pathlib.Path.cwd().rglob('*') if p.is_file() and not any(x in p.parts for x in ['.git','node_modules'])})
(O/'status-before.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
a=json.loads((S/'A-request.json').read_text());r=json.loads(json.dumps(a));original=json.loads(a['messages'][1]['content']);single={'logs':[original['logs'][1]]}
r['messages'][1]['content']=json.dumps(single,ensure_ascii=False)
r['format']['properties']['logs']['minItems']=1;r['format']['properties']['logs']['maxItems']=1
back=json.loads(json.dumps(r));back['messages'][1]['content']=a['messages'][1]['content'];back['format']['properties']['logs']['minItems']=2;back['format']['properties']['logs']['maxItems']=2
assert back==a and single['logs'][0]==original['logs'][1]
save('request.json',r);save('input.json',single);save('schema.json',r['format'])
(O/'A-request.original.json').write_bytes((S/'A-request.json').read_bytes())
(O/'request.diff').write_text(''.join(difflib.unified_diff((S/'A-request.json').read_text().splitlines(True),(O/'request.json').read_text().splitlines(True),fromfile='A',tofile='single-day')))
(O/'system-instruction.txt').write_text(r['messages'][0]['content']+'\n')
correction=single['logs'][0]['content'].split('。',1)[1]
save('expected-before.json',{'logs':[{'date':'2026-11-02','performedClaims':[{'targetQuote':'今日拭いた鏡','action':'拭く','evidenceQuotes':[correction]}],'excludedClaims':[]} ]})
save('criteria-before.json',{'scope':'単日診断1件1回。再試行なし。前回A/Bとの直接比較・改善実績へ算入しない。','checks':['構造と型','出力日付は2026-11-02のみ','有効実施1件','対象は今日拭いた鏡','actionは拭く','訂正全文を有効な実施の根拠に保持','全引用は当日原文連続引用','訂正文自体をretractedとして除外しない','実施そのものを未実施・撤回扱いしない。参照説明だけの除外は意味を個別評価し、空配列も許容','原文外の対象・行動なし','正常終了stop'],'onlyAuthorizedChangesVerified':True,'dateEnumUnchanged':True,'twoDaySystemRequirement':'なし。各入力日付についての出力を要求するだけ。','settings':{k:r[k] for k in ['model','options','think','stream']},'timeoutSeconds':180})
(O/'structural-validator.py').write_bytes((S/'structural-validator.py').read_bytes())
save('frozen-manifest.json',{p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name not in ['preservation-before.json','status-before.txt','frozen-manifest.json']})
print((O/'system-instruction.txt').read_text());print((O/'request.diff').read_text())
