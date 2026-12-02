import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');src=base/'candidate-selection-target-sentence-eight-ab-2026-11-28';out=base/'candidate-selection-api-enum-removal-eight-ab-2026-11-28';out.mkdir(exist_ok=False);qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text());requests={};gold={};diff=[]
for case in ['T8','T1','T2','B3','I','M','F4','H1']:
 q=copy.deepcopy(qs[case+'-control']);n=copy.deepcopy(q);enum=n['format']['properties']['selectedQuote'].pop('enum');d=json.loads(q['messages'][1]['content']);assert enum==d['candidateQuotes'];check=copy.deepcopy(n);check['format']['properties']['selectedQuote']['enum']=enum;assert check==q
 for label,obj in [('control',q),('plain',n)]:requests[case+'-'+label]=obj;gold[case+'-'+label]=copy.deepcopy(gs[case+'-control'])
 diff.append({'caseId':case,'onlyRemovedPath':'format.properties.selectedQuote.enum','removedValue':enum,'otherFieldsIdentical':True})
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('diff-check.json',diff)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['run-temporary.py','benchmark.mjs']:(out/f).write_bytes((src/f).read_bytes())
(out/'DESIGN.txt').write_text('現行の固定8件でAPI format.selectedQuoteのenumのみ削除。既存system内Schema、全指示、入力、候補文言/順、モデル、生成設定は固定。候補選択指示は維持し、候補外・位置不正・未完了を不合格として採点。過去11/27のenum追加試験とは指示と対象ケースが異なる探索的比較。各条件1回計16回直列、num_predict512 thinkfalse temperature0 seed42。送信前差分確認。期待値は採点のみ。8/8かつ退行なしのみ共通43件へ進む。再試行、応答補正、本体/通常設定変更、commit、pushなし。一時サーバー停止。\n')
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n');(out/'prepare.py').write_bytes(pathlib.Path(__file__).read_bytes());print(out)
