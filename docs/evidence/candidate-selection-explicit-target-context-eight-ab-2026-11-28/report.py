# coding: utf-8
import pathlib,json,hashlib,copy
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');qs=load('requests.json');g=load('expected.PRIVATE.json');cleanup=load('cleanup.json');assert len(r)==16 and cleanup['temporaryPortClosed'] and cleanup['usualVersionUnchanged']
for f,h in load('frozen-hashes.json').items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
for key,q in qs.items():
 if not key.endswith('-context'):continue
 base=qs[key.replace('-context','-control')];a=copy.deepcopy(q);d=json.loads(a['messages'][1]['content']);context=d.pop('selectionTargetContext');original=json.loads(base['messages'][1]['content']);assert d==original
 t=next(m for m in d['nounMentions'] if m['mentionId']==d['selectionTargetId']);assert context=={'beforeTarget':d['quote'][:t['start']],'target':t['coreQuote'],'afterTarget':d['quote'][t['end']:]};a['messages'][1]=base['messages'][1];assert a==base
by={arm:{x['caseId']:x for x in r if x['variant'].endswith('-'+arm)} for arm in ['control','context']}
s={'casesPerCondition':8,'controlPass':sum(x['pass'] for x in by['control'].values()),'contextPass':sum(x['pass'] for x in by['context'].values()),'improved':[k for k,x in by['control'].items() if not x['pass'] and by['context'][k]['pass']],'regressed':[k for k,x in by['control'].items() if x['pass'] and not by['context'][k]['pass']],'adopted':False}
lines=['対象名詞の前後を明示する比較：固定8件・各条件1回・16回。JST 2026-11-28。',json.dumps(s,ensure_ascii=False),'入力へのselectionTargetContext追加のみ。既存nounMentionsとselectionTargetIdから機械的にbeforeTarget/target/afterTargetを作成。原文・候補文言・順序・指示・Schema・モデル・設定を固定。think=false、num_predict512。前の推論モード比較とは別実験。期待値は採点のみ。']
for x in r:
 raw=load(x['variant']+'/response.raw.json');complete=load(x['variant']+'/completion.json')['complete'];z=x.get('selection');e=g[x['variant']];score=bool(complete and x['ok'] and z and z['selectedQuote']==e['expectedQuote'] and [z['start'],z['end']]==e['expectedSpan']);assert x['pass']==score
 selection=f"{z['selectedQuote']} [{z['start']},{z['end']}) 候補{z['rank']}位" if z else '選択未成立: '+x.get('error','unknown');lines.append(f"{x['variant']}: {selection} / {'合格' if score else '不合格'} / {x['wallSeconds']:.3f}秒 / complete={complete}")
lines+=['8/8かつ退行なしの場合のみ共通43件へ進む。既知例・各1回で一般精度の証明ではない。','一時サーバー停止済み。通常設定・本体変更、再試行、commit、pushなし。']
(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
