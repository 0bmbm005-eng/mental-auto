# coding: utf-8
import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;src=p.with_name('candidate-selection-frozen-common-suite-2026-11-27')
save=lambda f,v:(p/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
# Define transformations before loading the scoring file. Neither reads expected answers.
def spans(d):
 t=next(m for m in d['nounMentions'] if m['mentionId']==d['selectionTargetId']);out=[]
 for rank,q in enumerate(d['candidateQuotes'],1):
  starts=[i for i in range(len(d['quote'])) if d['quote'].startswith(q,i)];assert len(starts)==1
  start=starts[0];out.append({'quote':q,'start':start,'end':start+len(q),'rank':rank,'adjacent':start+len(q)==t['start'],'commaFree':'、' not in q})
 return out
methods={'adjacency':lambda s:s['adjacent'],'adjacency-and-no-comma':lambda s:s['adjacent'] and s['commaFree']}
(p/'DESIGN.txt').write_text('オフライン安全性監査。候補末尾=対象名詞開始の条件と、それに読点なしを追加した条件を比較。候補を勝手に補完せず、同点を選ばず、最長候補を自動正解としない。共通43件は既知の保存ケースであり新規一般化評価ではない。さらに読点で並列修飾をつなぐ新規反例4件を固定し正解候補の除外を調べる。推論実行ゼロ、本体・通常設定変更なし。採用しない。\n')
qs=json.loads((src/'requests.json').read_text());inputs={k:json.loads(q['messages'][1]['content']) for k,q in qs.items()}
# Simple coordinated modifiers: every adjective constrains the same noun.
new={};ng={}
for cid,text,noun,full,short in [
 ('J1','赤くて、軽い箱を運んだ。','箱','赤くて、軽い','軽い'),
 ('J2','広くて、静かな部屋を選んだ。','部屋','広くて、静かな','静かな'),
 ('J3','丸くて、丈夫な容器を使った。','容器','丸くて、丈夫な','丈夫な'),
 ('J4','冷たくて、甘い飲み物を飲んだ。','飲み物','冷たくて、甘い','甘い')]:
 start=text.index(noun);new[cid]={'sourceId':cid,'quote':text,'nounMentions':[{'mentionId':cid.lower(),'coreQuote':noun,'start':start,'end':start+len(noun)}],'selectionTargetId':cid.lower(),'candidateQuotes':[full,short]};ng[cid]={'expectedQuote':full,'expectedSpan':[0,len(full)],'rationale':'読点で接続された並列の性質はいずれも対象名詞を限定するため、全範囲を保持する。'};assert text[:len(full)]==full
save('new-inputs.json',new);save('new-expected.PRIVATE.json',ng)
save('frozen-hashes.json',{f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['DESIGN.txt','new-inputs.json','new-expected.PRIVATE.json']})
computed={group:{key:{method:[s for s in spans(d) if pred(s)] for method,pred in methods.items()} for key,d in data.items()} for group,data in [('common43',inputs),('commaCounterexamples',new)]}
# Gold is used only after candidate transformations have finished.
gold=json.loads((src/'expected.PRIVATE.json').read_text());allgold={'common43':gold,'commaCounterexamples':ng};summary={};details=[]
for group,cases in computed.items():
 summary[group]={}
 for method in methods:
  rows=[]
  for key,result in cases.items():
   kept=result[method];g=allgold[group][key];retained=any(x['quote']==g['expectedQuote'] and [x['start'],x['end']]==g['expectedSpan'] for x in kept);row={'group':group,'key':key,'caseId':g.get('caseId',key),'method':method,'goldRetained':retained,'remainingCount':len(kept),'kept':kept};rows.append(row);details.append(row)
  summary[group][method]={'total':len(rows),'goldRetained':sum(r['goldRetained'] for r in rows),'empty':sum(r['remainingCount']==0 for r in rows),'singleton':sum(r['remainingCount']==1 for r in rows),'correctSingleton':sum(r['remainingCount']==1 and r['goldRetained'] for r in rows),'excludedGoldCases':[r['caseId'] for r in rows if not r['goldRetained']]}
save('details.json',details);save('summary.json',summary);lines=['位置・読点フィルターのオフライン安全性監査（JST 2026-11-28）',json.dumps(summary,ensure_ascii=False,indent=2),'共通43件は既知保存入力。正解保持はモデルの選択精度ではなく、候補除外の必要条件だけを調べた結果。候補が複数なら未決定のまま。モデルへの送信は0回。']
for k,d in new.items():
 g=ng[k];lines.append(f"{k}: {d['quote']} / 期待 {g['expectedQuote']} {g['expectedSpan']} / 読点除外で前半の性質が欠落。")
lines+=['読点は主節と修飾節の境界とは限らず、並列修飾の内部にも現れる。正解候補を除外する反例があるため、読点なしという一律の条件は採用しない。既知ケースへの適合を精度改善とみなさない。','本体変更・通常設定変更・commit・pushなし。']
(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');save('artifact-hashes.json',{str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'});print('\n'.join(lines))
