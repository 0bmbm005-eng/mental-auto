# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');out=base/'candidate-selection-quote-first-schema-eight-ab-2026-11-28';out.mkdir(exist_ok=False);src=base/'candidate-selection-nested-example-eight-ab-2026-11-28';qs=json.loads((src/'requests.json').read_text());gs=json.loads((src/'expected.PRIVATE.json').read_text());requests={};gold={}
for key,q in qs.items():
 if not key.endswith('-nested'):continue
 case=key.split('-')[0];n=copy.deepcopy(q);fmt=n['format'];fmt['properties']={k:fmt['properties'][k] for k in ['selectedQuote','mentionId']}
 s=q['messages'][0]['content'];marker='出力JSON Schema:';at=s.index(marker)+len(marker);tail=s[at:];offset=tail.index('{');schema=json.loads(tail[offset:]);schema['properties']={k:schema['properties'][k] for k in ['selectedQuote','mentionId']};n['messages'][0]['content']=s[:at]+tail[:offset]+json.dumps(schema,ensure_ascii=False,indent=2)
 # JSON key order only. The structured schema is semantically unchanged.
 assert n['format']==q['format'];assert n['messages'][1]==q['messages'][1];assert n['messages'][0]['content'][:at]==s[:at]
 for tag,v in [('control',q),('quote-first',n)]:requests[case+'-'+tag]=v;gold[case+'-'+tag]=gs[key]
for f,v in [('requests.json',requests),('expected.PRIVATE.json',gold)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['benchmark.mjs','run-temporary.py']:(out/f).write_bytes((src/f).read_bytes())
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('対照は7/8の時間場所例+入れ子例の版。比較はAPI formatとsystem埋込Schemaのpropertiesの順番をmentionId,selectedQuoteからselectedQuote,mentionIdへ変更するだけ。型・requiredの順・enum・その他条件は不変。指示本文・入力・候補順・モデル・設定は固定。JSON辞書としてのSchema同値と、埋込Schema前の本文一致を事前検査。期待値は採点のみ。8件各条件1回・16回直列。説明短縮試験が全件合格未達の場合だけ実行。8/8かつ退行なしで43件に進む。本体変更・追加試行なし。\n')
print('16 requests prepared; not sent')
