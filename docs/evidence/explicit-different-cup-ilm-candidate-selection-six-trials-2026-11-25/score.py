# -*- coding: utf-8 -*-
import pathlib,json,hashlib,subprocess,importlib.util
O=pathlib.Path(__file__).resolve().parent;P=O.with_name('explicit-different-cup-ilm-contrast-examples-2026-11-25');runtime=O.with_name('explicit-different-cup-ilm-one-sentence-diagnostic-2026-11-25')/'M/frozen-design/stage1/runtime.py'
s=importlib.util.spec_from_file_location('runtime',runtime);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
trials=['I1','I2','L1','L2','M1','M2'];hashes=read(O/'frozen-expectation-hashes.json');results={};lines=['2026-11-25 JST I/L/M 人が用意した引用候補の選択診断','保存済み後段inputの原文・nounMentions・位置を保持。前段実行0。I/Lは2つ目、Mは唯一のコップを対象。','各入力2回、2回目は候補順だけ反転。生成設定・モデルは前回と同じ。','候補選択専用の指示とSchemaは全6試行共通。正解ラベル/期待範囲はモデルに不送信。','自由抽出とは異なる診断であり、自由抽出の改善・候補生成能力を検証するものではない。期待値送信前固定。再試行0。']
for t in trials:
 d=O/t;assert hashlib.sha256((d/'expected.PRIVATE.json').read_bytes()).hexdigest()==hashes[t];gold=read(d/'expected.PRIVATE.json');req=read(d/'selection.sent.request.json');inp=json.loads(req['messages'][1]['content']);obj=None;normal=False;errors=[];passed=False;stop=None;positions=[];index=None;schema_pass=False;identity=False;candidate=False
 try:
  raw=m.strict((d/'selection.response.raw.json').read_text());content=raw['message']['content'];(d/'selection.message.content.raw.txt').write_text(content);obj=m.strict(content);errors=m.schema_errors(obj,req['format']);schema_pass=not errors;normal=read(d/'selection.transport.json')=={'curlExitCode':0,'httpStatus':'200'} and raw.get('done') is True and raw.get('done_reason')=='stop'
  if schema_pass:
   q=obj['selectedQuote'];identity=obj['mentionId']==gold['mentionId']==inp['selectionTargetId'];candidate=q in inp['candidateQuotes'];index=inp['candidateQuotes'].index(q)+1 if candidate else None;positions=[[i,i+len(q)] for i in range(len(inp['quote'])) if inp['quote'].startswith(q,i)];passed=normal and identity and candidate and q==gold['selectedQuote'] and positions==[gold['modifierSpan']]
  if not normal:stop={'stage':'selection','reason':'abnormal transport/completion'}
 except Exception as e:errors.append(str(e));stop={'stage':'selection','reason':str(e)}
 target=next(x for x in inp['nounMentions'] if x['mentionId']==inp['selectionTargetId']);identity=identity and [target['start'],target['end']]==gold['nounSpan']
 r={'pass':passed and identity,'humanPreparedCandidates':True,'candidateOrder':inp['candidateQuotes'],'selectedIndexOneBased':index,'actualResponse':obj,'actualQuoteOccurrences':positions,'expected':gold,'schemaPass':schema_pass,'normalCompletion':normal,'idAndPositionPass':identity,'selectedFromCandidates':candidate,'errors':errors,'stop':stop};results[t]=r;save(d/'evaluation.json',r);lines+=['\n【'+t+'】',json.dumps(r,ensure_ascii=False,indent=2)]
comparisons={}
for c in ['I','L','M']:
 a,b=results[c+'1'],results[c+'2'];qa=(a['actualResponse'] or {}).get('selectedQuote');qb=(b['actualResponse'] or {}).get('selectedQuote');comparisons[c]={'firstSelectedQuote':qa,'secondSelectedQuote':qb,'sameQuoteDespiteOrderReversal':qa is not None and qa==qb,'bothPass':a['pass'] and b['pass'],'firstSelectedIndex':a['selectedIndexOneBased'],'secondSelectedIndex':b['selectedIndexOneBased']}
save(O/'summary.json',results);save(O/'comparison.json',comparisons)
previous=read(O/'previous-evidence-hashes.json');unchanged=all(pathlib.Path(f).exists() and hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==h for f,h in previous.items());after={'status':subprocess.check_output(['git','status','--short']).decode(),'diffHash':hashlib.sha256(subprocess.check_output(['git','diff','HEAD'])).hexdigest(),'head':subprocess.check_output(['git','rev-parse','HEAD']).decode()};save(O/'preservation-after.json',after);before=read(O/'preservation-before.json');preserved=all(before[k]==after[k] for k in ['head','diffHash']);save(O/'preservation-result.json',{'previousEvidenceUnchanged':unchanged,'trackedChangesAndHeadUnchanged':preserved,'frozenExpectationsUnchanged':True})
table=['試行 | 提示候補順 | 選択引用 | 範囲 | 合否','--- | --- | --- | --- | ---']
for t,r in results.items():table.append(t+' | '+' / '.join(r['candidateOrder'])+' | '+str((r['actualResponse'] or {}).get('selectedQuote'))+' | '+str(r['actualQuoteOccurrences'])+' | '+('合格' if r['pass'] else '不合格'))
lines+=['\n6試行結果','\n'.join(table),'\n候補順反転比較',json.dumps(comparisons,ensure_ascii=False,indent=2),'既存追跡変更/HEAD保持: '+str(preserved),'基準証拠保持: '+str(unchanged),'本体変更・commit・pushなし。固定した人手候補による限定診断。汎化・順序効果一般・自由抽出改善は断定しない。'];(O/'REPORT.txt').write_text('\n'.join(lines)+'\n');save(O/'manifest-sha256.json',{str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in O.rglob('*') if p.is_file() and p.name!='manifest-sha256.json' and '__pycache__' not in str(p)});print('\n'.join(table));print(json.dumps(comparisons,ensure_ascii=False));print('preserved',preserved,unchanged)
