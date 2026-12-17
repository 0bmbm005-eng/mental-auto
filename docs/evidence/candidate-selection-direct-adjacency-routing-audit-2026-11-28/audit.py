import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent
local=b/'candidate-selection-fourteen-thinking-direct-six-ab-2026-11-28';full=b/'candidate-selection-fourteen-thinking-direct-full-regression-2026-11-28';role=b/'candidate-selection-fourteen-thinking-full-regression-2026-11-28'
def read(d,f):return json.loads((d/f).read_text())
def same(a,c):
 for q in [a,c]:q.pop('format');q['messages']=q['messages'][1:]
 return a==c
rows=[]
for case in ['T8','J1','T3','H1','I','M','RGT1']:
 d,k=(full,'F001-scope') if case=='T8' else (local,case+'-direct')
 req=read(d,'requests.json')[k];inp=json.loads(req['messages'][1]['content']);raw=read(d,k+'/primary.response.raw.json');actual=read(d,k+'/evaluation.json');g=read(d,'expected.PRIVATE.json')[k]
 assert actual['ok'] and raw['done'] and raw['done_reason']=='stop' and raw['eval_count']<4096
 selected=actual['selection'];target=next(m for m in inp['nounMentions'] if m['mentionId']==inp['selectionTargetId'])
 # Decision uses source locations only, without expected answer or pass flag.
 trigger=selected['end']!=target['start'];result=selected;fallback=None
 if trigger:
  assert case=='T8'
  rreq=read(role,'requests.json')['F001-scope'];assert same(json.loads(json.dumps(req)),json.loads(json.dumps(rreq)))
  rraw=read(role,'F001-scope/primary.response.raw.json');assert rraw['done_reason']=='stop' and rraw['eval_count']<4096
  result=read(role,'F001-scope/evaluation.json')['selection'];fallback=str(role/'F001-scope/primary.response.raw.json')
 assert result['end']==target['start']
 passed=result['selectedQuote']==g['expectedQuote'] and [result['start'],result['end']]==g['expectedSpan']
 rows.append({'caseId':case,'primaryResponse':str(d/k/'primary.response.raw.json'),'primarySha256':hashlib.sha256((d/k/'primary.response.raw.json').read_bytes()).hexdigest(),'primarySelection':selected,'primaryPass':actual['pass'],'targetStart':target['start'],'positionMismatch':trigger,'fallbackResponse':fallback,'routedSelection':result,'routedPass':passed})
s={'conditions':7,'primaryPass':sum(x['primaryPass'] for x in rows),'routedPass':sum(x['routedPass'] for x in rows),'improved':[x['caseId'] for x in rows if x['routedPass'] and not x['primaryPass']],'regressed':[x['caseId'] for x in rows if x['primaryPass'] and not x['routedPass']],'newHttpRequests':0,'offlineReplay':True,'adopted':False}
(p/'results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');(p/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n')
(p/'REPORT.txt').write_text('保存済み応答による対象名詞隣接の切替監査。新規HTTPなし。\n'+json.dumps(s,ensure_ascii=False)+'\nT8の直接選択が対象名詞直前にない場合のみ保存済み役割分類へ切り替え、ほか6件は直接応答を維持。切替条件は選択引用のendと対象名詞startのみ。期待値は切替後の採点にのみ使用。独立した再実行比較や全回帰合格を意味しない。次は固定66条件で前向き評価。\n')
print(json.dumps(s,ensure_ascii=False))
