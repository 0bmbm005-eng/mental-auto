import pathlib,json,hashlib,subprocess,difflib
O=pathlib.Path(__file__).parent;S=pathlib.Path.cwd()/'docs/evidence/explicit-different-candidates-only-2026-11-22'
def save(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
save('preservation-before.json',{str(p):sha(p) for p in pathlib.Path.cwd().rglob('*') if p.is_file() and not any(x in p.parts for x in ['.git','node_modules'])})
(O/'status-before.txt').write_bytes(subprocess.check_output(['git','status','--porcelain=v1','-uall']))
for n in ['input.json','schema.json','expected-before.json','structural-validator.py']:(O/n).write_bytes((S/n).read_bytes())
p=(S/'TARGET-BOUNDARY-INSTRUCTION-CANDIDATE.txt').read_text().rstrip('\n');assert '\n' not in p
(O/'added-paragraph.txt').write_bytes((S/'TARGET-BOUNDARY-INSTRUCTION-CANDIDATE.txt').read_bytes())
a=json.loads((S/'request.json').read_text());b=json.loads(json.dumps(a));b['messages'][0]['content']+='\n'+p
(O/'A-request.json').write_bytes((S/'request.json').read_bytes());save('B-request.json',b)
back=json.loads(json.dumps(b));back['messages'][0]['content']=back['messages'][0]['content'][:-len('\n'+p)];assert back==a
(O/'request.diff').write_text(''.join(difflib.unified_diff((O/'A-request.json').read_text().splitlines(True),(O/'B-request.json').read_text().splitlines(True),fromfile='A',tofile='B')))
save('criteria-before.json',{'scope':'新規A/B各1回、順序A→B、再試行なし。過去結果を集計しない。','main':['候補targetQuoteが今日拭いた鏡と一致し修飾節を保持','同候補の対象欄に後続比較述語を含めない。候補欠落の場合は成功としない','同候補のevidenceQuoteが訂正全文と一致'],'separate':['動作検出: actionが拭いた/拭くで根拠に拭いたを含む候補を確認。対象の正確性と分ける','正規化: 全候補actionが拭く。空配列は対象なし','候補件数: 記述箇所2件を期待。実施回数とはしない','先頭対象は昨日と同じ鏡','全引用原文一致','実施者不明・actorQuote空は適合','構造・日付・正常終了stop'],'overall':'対象境界だけ改善しても全体合格としない。正規化・他候補の対象境界・引用・構造・候補保持を含めて評価。撤回判定との統合は常に未確認。','expectationsCopiedUnchanged':True,'onlySavedParagraphDiffVerified':True,'settings':{k:a[k] for k in ['model','options','think','stream']},'timeoutSeconds':180})
save('frozen-manifest.json',{p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name not in ['preservation-before.json','status-before.txt','frozen-manifest.json']})
print('Aのバイト一致・差分1段落・原文/Schema/設定共通・期待値固定を確認')
