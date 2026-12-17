# coding: utf-8
import pathlib,json,copy,hashlib
base=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence');src=base/'candidate-selection-three-method-majority-common43-2026-11-28';out=base/'candidate-selection-majority-target-adjacency-t8-2026-11-28';out.mkdir(exist_ok=False);qs=json.loads((src/'requests.json').read_text());g=json.loads((src/'expected.PRIVATE.json').read_text())['C043'];requests={};pre=[]
for mode in ['word','short','id']:
 q=copy.deepcopy(qs['C043-'+mode]);d=json.loads(q['messages'][1]['content']);target=next(m for m in d['nounMentions'] if m['mentionId']==d['selectionTargetId']);before=d['candidates'] if mode=='id' else d['candidateQuotes'];kept=[c for c in before if d['quote'].index(c['quote'] if mode=='id' else c)+len(c['quote'] if mode=='id' else c)==target['start']]
 assert kept
 if mode=='id':
  # Stable IDs preserve the original candidate identity after deletion.
  d['candidates']=kept;q['format']['properties']['selectedCandidateId']['enum']=[c['candidateId'] for c in kept];s=q['messages'][0]['content'];at=s.index('出力JSON Schema:');q['messages'][0]['content']=s[:at]+'出力JSON Schema:\n'+json.dumps(q['format'],ensure_ascii=False,indent=2)
 else:d['candidateQuotes']=kept;q['format']['properties']['selectedQuote']['enum']=kept
 q['messages'][1]['content']=json.dumps(d,ensure_ascii=False);requests['T8-'+mode]=q;pre.append({'mode':mode,'before':before,'after':kept,'goldRetained':g['expectedQuote'] in [c['quote'] if mode=='id' else c for c in kept]})
assert all(x['goldRetained'] for x in pre)
for f,v in [('requests.json',requests),('expected.PRIVATE.json',{'T8':g}),('preflight.json',pre)]: (out/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for f in ['run-temporary.py','benchmark.mjs']:(out/f).write_bytes((src/f).read_bytes())
# This diagnostic has one planned case; the source benchmark's early-stop scoring remains valid.
(out/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','preflight.json']},indent=2)+'\n')
(out/'DESIGN.txt').write_text('直前のT8共通誤対応に対し、対象名詞startと候補endが一致するものだけを残す。同一原文・対象ID・候補文言と相対順・モデル・設定を維持。IDは削除後も元のIDを維持し、候補配列と対応API/埋込enumのみ調整。期待値は採点と候補保持検証のみ、フィルタ構築には不使用。3方式各1回、計3回。2票以上で同じ引用のみ多数決採用。不正/全不一致は不合格。対照は直前の保存済み3応答で再実行なし。T8は既知失敗への適応的修正であり未見精度とは扱わず、成功しても本体採用なし。追加試行なし。\n')
print('T8: 3 filtered requests frozen, stable candidate IDs preserved')
