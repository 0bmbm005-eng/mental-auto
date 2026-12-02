import pathlib,json,hashlib,subprocess
O=pathlib.Path(__file__).parent;S=pathlib.Path.cwd()/'docs/evidence/explicit-different-two-stage-design-2026-11-22'
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
save('preservation-before.json',{str(p):sha(p) for p in pathlib.Path.cwd().rglob('*') if p.is_file() and not any(x in p.parts for x in ['.git','node_modules'])})
(O/'status-before.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
for n in ['input.original.json','stage1.quotes.fixture.json','expected-before.proposed.json','next-minimal-validation.proposed.json']:(O/n).write_bytes((S/n).read_bytes())
(O/'request.json').write_bytes((S/'stage2.request.proposed.json').read_bytes())
r=json.loads((O/'request.json').read_text());expected=json.loads((O/'expected-before.proposed.json').read_text())
original=json.loads((O/'input.original.json').read_text());text=original['logs'][0]['content'];parts=text.split('。');assert parts[-1]==''
quotes=[{'sourceId':f's{i+1}','date':original['logs'][0]['date'],'quote':v+'。'} for i,v in enumerate(parts[:-1])]
save('stage1.quotes.actual.json',{'sources':quotes})
assert {'sources':quotes}==json.loads((O/'stage1.quotes.fixture.json').read_text())
assert json.loads(r['messages'][1]['content'])=={'sources':quotes}
assert ''.join(x['quote'] for x in quotes)==text
for c in expected['expectedCandidatesUnordered']:
 q=next(x['quote'] for x in quotes if x['sourceId']==c['sourceId']);assert c['targetQuote'] in q and c['actionQuote'] in q and c['actor']=='不明' and c['actorQuote']==''
save('preflight.json',{'contradictionsFound':False,'explanation':'候補抽出なので古い記述と訂正側の両候補を保持し、撤回判定禁止と矛盾しない。actionQuoteは原文、actionのみ辞書形。actorQuote空は未明記時の明示例外。sourceIdによる引用保持はモデル自身の抽出として採点しない。','requestByteIdenticalToProposal':True,'expectationsUnchanged':True,'stage1Selection':'今回原文の全ての句点区切り文を、句点を保持して元の順に切り出す。意味による選別なし、trim・正規化・省略なし。2文を両方渡す。','stage1UsedModel':False,'maxModelCalls':1,'timeoutSeconds':180})
save('stage1-evaluation.json',{'pass':True,'checks':{'fixtureExact':True,'reconstructionExact':True,'sourceOrder':True,'fullCorrectionQuotePreserved':True,'requestUsesExactQuotes':True},'credit':'非モデル処理による保存保証。モデルの引用抽出能力の成功ではない。'})
(O/'structural-validator.py').write_bytes((pathlib.Path.cwd()/'docs/evidence/explicit-different-candidates-only-2026-11-22/structural-validator.py').read_bytes())
save('frozen-manifest.json',{p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name not in ['preservation-before.json','status-before.txt','frozen-manifest.json']})
print('定義間の矛盾なし。引用保存・fixture・提案request一致を確認。送信前固定済み。')
