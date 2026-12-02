# -*- coding: utf-8 -*-
import pathlib,json,hashlib
O=pathlib.Path(__file__).resolve().parent;read=lambda p:json.loads(p.read_text());notes={}
for t in ['I','J1','J2','K1','K2']:
 g=read(O/t/'expected.PRIVATE.json');r=read(O/t/'evaluation.json');rows=(r['actualClassification'] or {}).get('classifications',[]);diffs=[{'id':x['id'],'expectedCategory':g['classification'].get(x['id']),'actualCategory':x['category']} for x in rows if g['classification'].get(x['id'])!=x['category']];spans=[]
 for x in r['occurrences']:
  for q in x['actualModifierQuotes'] or []:
   positions=[[i,i+len(q)] for i in range(len(g['quote'])) if g['quote'].startswith(q,i)];spans.append({'id':x['id'],'quote':q,'actualQuoteOccurrences':positions,'expected':x['expected']})
 notes[t]={'classificationMismatches':diffs,'quoteOccurrences':spans}
notes['classificationCaveat']='J/Kの「の」は、送信前には行動内容の名詞化として「抽象・判断表現」を期待した。実際の「片付けたの」は物を受ける代名詞的用法とも読め、「その他」は既存規則と両立し得る。正式採点は固定期待値との不一致として保持するが、分類器の誤りと断定せず、期待値解釈の曖昧さを記録する。期待値の事後変更・モデル再実行は行わない。'
(O/'mismatch-details-and-caveat.json').write_text(json.dumps(notes,ensure_ascii=False,indent=2)+'\n')
with (O/'REPORT.txt').open('a') as f:f.write('\n固定期待値との不一致・実引用位置・採点上の留意点\n'+json.dumps(notes,ensure_ascii=False,indent=2)+'\n')
(O/'manifest-sha256.json').write_text(json.dumps({str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)},indent=2)+'\n')
print(json.dumps(notes,ensure_ascii=False))
