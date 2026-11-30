import pathlib,json,hashlib,subprocess,difflib
O=pathlib.Path(__file__).parent
B=pathlib.Path('/Users/kei/.codex/visualizations/2026/11/20/01a1f8da-a986-7b32-a555-4b8ca6ff7624')
S=B/'dictionary-v3-correction-scope-20261121/01-explicit-different'
def save(n,v): (O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
files=[p for p in pathlib.Path.cwd().rglob('*') if p.is_file() and not any(s in p.parts for s in ['.git','node_modules'])]
files += [p for p in B.rglob('*') if p.is_file()]
save('preservation-before.json',{str(p):sha(p) for p in files})
(O/'git-status-before.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
for n in ['input.json','expected.json','schema.json']: (O/n).write_bytes((S/n).read_bytes())
r=json.loads((S/'request.json').read_text())
added='有効な実施候補を最終出力する前に、同じ日付内の訂正前後の記述が同じ一回の実施を述べているかを判定してください。同じ実施なら候補を統合し、訂正後も有効な対象の原文引用と、その訂正を含む原文根拠を持つ一件だけをperformedClaimsに残してください。訂正前の対象説明を別の有効な実施として残さないでください。この統合判定は内部で行い、出力項目は変更しないでください。'
r['messages'][0]['content']+='\n'+added
(O/'added-instruction.txt').write_text(added+'\n');save('request.json',r)
(O/'request.diff').write_text(''.join(difflib.unified_diff((S/'request.json').read_text().splitlines(True),(O/'request.json').read_text().splitlines(True),fromfile='v3/request.json',tofile='candidate/request.json')))
criteria={'scope':'explicit-different 1件1回。再試行・追加ケース・本体変更なし。対象照合・最終統合は実行しない。','A':'翌日のperformedClaimsは1件（0件も失敗）','B':'翌日の有効対象は今日拭いた鏡。昨日と同じ鏡を有効対象として残さない','C':'実施自体をnonperformedまたは撤回された実施として除外しない。excludedClaims=[]を許容。参照説明だけの除外は既存基準と原文に照らして個別評価','common':['既存Schemaに合致','入力2日付の過不足なし','全引用が対応日付の非空原文連続引用','actionは拭く','前日は洗面所の鏡を拭いた実施1件と根拠を保持','翌日は訂正全文を根拠に有効な実施1件を保持','本文外の行動・対象や他日移動なし','done=trueかつdone_reason=stop'],'expectedFilesUnchanged':True,'humanExampleSent':False,'baseline':str(S),'timeoutSeconds':180}
save('criteria-before.json',criteria)
save('frozen-manifest.json',{n:sha(O/n) for n in ['request.json','request.diff','input.json','schema.json','expected.json','criteria-before.json','added-instruction.txt']})
print(O)
