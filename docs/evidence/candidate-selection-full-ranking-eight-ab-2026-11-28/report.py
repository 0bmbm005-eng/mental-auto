# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');gold=load('expected.PRIVATE.json');c=load('cleanup.json');assert len(r)==16 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
for diff in load('diff-check.json'):
 k=diff['caseId'];a=qs[k+'-control'];b=qs[k+'-ranking'];assert a['messages'][1:]==b['messages'][1:] and {k:v for k,v in a.items() if k not in ['messages','format']}=={k:v for k,v in b.items() if k not in ['messages','format']};marker='出力JSON Schema:';pa=a['messages'][0]['content'].split(marker)[0];pb=b['messages'][0]['content'].split(marker)[0];assert pb.replace(diff['newTask'],diff['oldTask']).replace(diff['newOutput'],diff['oldOutput'])==pa
by={arm:{x['caseId']:x for x in r if x['variant'].endswith('-'+arm)} for arm in ['control','ranking']};a=by['control'];b=by['ranking'];s={'requests':16,'perCondition':8,'controlPass':sum(x['pass'] for x in a.values()),'rankingPass':sum(x['pass'] for x in b.values()),'improved':[k for k in a if not a[k]['pass'] and b[k]['pass']],'regressed':[k for k in a if a[k]['pass'] and not b[k]['pass']],'adopted':False};s['eligibleForCommon43']=s['rankingPass']==8 and not s['regressed'];s['validCompleteRankings']=0
lines=['単一選択と全候補の順位付け比較：固定8件、各条件1回、16回。JST 2026-11-28。','順位付けでは全候補を重複/欠落なく含む配列を要求し、検証済み配列の先頭だけを選択結果として採点。後から別順位を選ばず、正解をモデルへ送らない。指示のタスク/出力文とSchemaを順位付け用に変更する方式比較で、1文のみの効果比較ではない。原文/候補文言/順/選択基準/例文/モデル/生成設定は固定。']
for x in r:
 key=x['variant'];d=json.loads(qs[key]['messages'][1]['content']);raw=load(key+'/response.raw.json');complete=load(key+'/completion.json')['complete'];valid=True;ranking=None
 if key.endswith('-ranking'):
  try:
   v=json.loads(raw['message']['content']);ranking=v.get('rankedQuotes');valid=bool(isinstance(v,dict) and set(v)=={'mentionId','rankedQuotes'} and v['mentionId']==d['selectionTargetId'] and isinstance(ranking,list) and len(ranking)==len(d['candidateQuotes']) and len(set(ranking))==len(ranking) and set(ranking)==set(d['candidateQuotes']))
  except Exception:valid=False
  s['validCompleteRankings']+=int(complete and valid)
 z=x.get('selection');e=gold[key];score=bool(complete and valid and x['ok'] and z and z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);assert x['pass']==score
 if ranking is not None and z:assert z['selectedQuote']==ranking[0]
 selection=f"{z['selectedQuote']} [{z['start']},{z['end']}) 元候補{z['rank']}位" if z else '選択未成立: '+x.get('error','unknown');lines.append(f"{key}: {selection} / {'合格' if score else '不合格'} / complete={complete}"+(f" / rankingValid={valid} / rankedQuotes={json.dumps(ranking,ensure_ascii=False)}" if key.endswith('-ranking') else ''))
lines.insert(1,json.dumps(s,ensure_ascii=False));lines+=['既知8件・各1回。一般精度の証明ではない。8/8かつ退行なしの場合のみ共通43件へ進む。候補順位は入力中の元順位と出力順位を区別。再試行/補正なし。','一時サーバー停止済み。通常設定・本体変更、commit、pushなし。'];(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
