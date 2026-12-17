import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');src=base/'candidate-selection-explicit-target-context-eight-ab-2026-11-28';out=base/'candidate-selection-target-sentence-eight-ab-2026-11-28';out.mkdir(exist_ok=False)
qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text());requests={};gold={};audit=[]
for case in ['T8','T1','T2','B3','I','M','F4','H1']:
 q=copy.deepcopy(qs[case+'-control']);d=json.loads(q['messages'][1]['content']);t=next(m for m in d['nounMentions'] if m['mentionId']==d['selectionTargetId']);assert d['quote'][t['start']:t['end']]==t['coreQuote']
 sentence=f"今回の選択対象は、原文のUnicodeコードポイント範囲[{t['start']},{t['end']})にある名詞「{t['coreQuote']}」（ID {t['mentionId']}）です。"
 n=copy.deepcopy(q);n['messages'][0]['content']=sentence+n['messages'][0]['content'];check=copy.deepcopy(n);check['messages'][0]['content']=check['messages'][0]['content'][len(sentence):];assert check==q
 for label,obj in [('control',q),('target',n)]:requests[case+'-'+label]=obj;gold[case+'-'+label]=copy.deepcopy(gs[case+'-control'])
 audit.append({'caseId':case,'addedSentence':sentence,'onlyDifference':'prepend target sentence to system message','codepointsVerified':True})
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('diff-check.json',audit)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'DESIGN.txt').write_text('既存の対象ID/名詞/位置をシステム指示の冒頭1文でも明示する比較。正解引用は使用しない。T8/T1/T2/B3/I/M/F4/H1、各条件1回計16回直列。対照は前回control単件をそのまま再利用。入力、候補順、既存指示、Schema、モデル、temperature0 seed42 num_predict512 thinkfalse固定。差分は対象を明示する1文のみ。送信前にコードポイントと差分を確認。期待値は採点のみ。未完了/不正は不合格。再試行/補正なし。8/8かつ退行なしのみ共通43件へ進む。一時サーバーを停止。本体/通常設定/commit/push変更なし。\n')
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n');(out/'prepare.py').write_bytes(pathlib.Path(__file__).read_bytes());print(out)
