# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-candidate-id-eight-ab-2026-11-28';out.mkdir(exist_ok=False);src=base/'candidate-selection-nested-example-eight-ab-2026-11-28';qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text());requests={};gold={};maps={}
for key,q in qs.items():
 if not key.endswith('-nested'):continue
 case=key.split('-')[0];n=copy.deepcopy(q);d=json.loads(q['messages'][1]['content']);items=[{'candidateId':'candidate_'+str(i+1),'quote':quote} for i,quote in enumerate(d['candidateQuotes'])];maps[case]={x['candidateId']:x['quote'] for x in items};nd=copy.deepcopy(d);nd['candidates']=items;del nd['candidateQuotes'];n['messages'][1]['content']=json.dumps(nd,ensure_ascii=False)
 schema={'type':'object','properties':{'mentionId':{'type':'string','minLength':1},'selectedCandidateId':{'type':'string','enum':list(maps[case])}},'required':['mentionId','selectedCandidateId'],'additionalProperties':False};n['format']=schema;s=q['messages'][0]['content'];at=s.index('出力JSON Schema:');prefix=s[:at];old='対象のmentionIdと候補文字列をそのままselectedQuoteとしてSchemaに従うJSONで返してください。';new='対象のmentionIdと、選んだ候補のcandidateIdをselectedCandidateIdとしてSchemaに従うJSONで返してください。';assert prefix.count(old)==1;prefix=prefix.replace(old,new).replace('candidateQuotes','candidatesのquote');n['messages'][0]['content']=prefix+'出力JSON Schema:\n'+json.dumps(schema,ensure_ascii=False,indent=2)
 for tag,r in [('control',q),('id',n)]:requests[case+'-'+tag]=r;gold[case+'-'+tag]=gs[key]
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold),('candidate-maps.json',maps)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
(out/'run-temporary.py').write_bytes((src/'run-temporary.py').read_bytes());(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','candidate-maps.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('対照は7/8の時間場所例+入れ子例の版。比較は候補を{candidateId,quote}形式にしID出力へ変更。原文・対象ID・候補文言と順序・選択基準・モデル・生成設定は保持。入力フィールド名と対応する指示、出力SchemaはID形式に調整。IDは順番から機械的に付与し期待値は不使用。選択IDは固定対応表で引用に戻して範囲・完全一致を採点。未知ID・対象不一致・不完了は不合格、補正/再試行なし。8件各条件1回、16回直列。8/8かつ退行なしの場合のみ43件へ進む。本体採用なし。\n')
print('16 requests frozen')
