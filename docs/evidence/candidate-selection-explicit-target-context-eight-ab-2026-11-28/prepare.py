# coding:utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');src=base/'candidate-selection-thinking-mode-eight-ab-2026-11-28';out=base/'candidate-selection-explicit-target-context-eight-ab-2026-11-28';out.mkdir(exist_ok=False)
qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text());requests={};gold={};audit=[]
for case in ['T8','T1','T2','B3','I','M','F4','H1']:
 q=copy.deepcopy(qs[case+'-control']);q['options']['num_predict']=512
 d=json.loads(q['messages'][1]['content']);target=next(m for m in d['nounMentions'] if m['mentionId']==d['selectionTargetId']);chars=list(d['quote']);assert ''.join(chars[target['start']:target['end']])==target['coreQuote']
 n=copy.deepcopy(q);nd=copy.deepcopy(d);nd['selectionTargetContext']={'beforeTarget':''.join(chars[:target['start']]),'target':target['coreQuote'],'afterTarget':''.join(chars[target['end']:])};n['messages'][1]['content']=json.dumps(nd,ensure_ascii=False)
 t=copy.deepcopy(nd);t.pop('selectionTargetContext');assert t==d
 for label,obj in [('control',q),('context',n)]:requests[case+'-'+label]=obj;gold[case+'-'+label]=copy.deepcopy(gs[case+'-control'])
 audit.append({'caseId':case,'targetStart':target['start'],'targetEnd':target['end'],'targetQuote':target['coreQuote'],'onlyAddedInputField':'selectionTargetContext','codepointsVerified':True})
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('diff-check.json',audit)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'run-temporary.py').write_bytes((src/'run-temporary.py').read_bytes());(out/'benchmark.mjs').write_text((src/'benchmark.mjs').read_text().replace('raw.eval_count<2048','raw.eval_count<512').replace('AbortSignal.timeout(300000)','AbortSignal.timeout(120000)'))
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('対象名詞の直前・名詞本体・直後を原文と対象位置から機械的に複製したselectionTargetContextのみを比較入力に追加。原文自体・候補文言/順・指示・Schema・モデル・temperature0 seed42 num_predict512 thinkfalseを固定。正解を使わず変換。T8/T1/T2/B3/I/M/F4/H1各条件1回計16回直列。引用/コードポイント範囲完全一致。不完了不正は不合格。補正/再試行なし。推論モード比較の一時サーバー停止確認後に開始。8/8かつ退行なしのみ43件へ進む。\n')
(out/'prepare.py').write_bytes(pathlib.Path(__file__).read_bytes());print(out)
