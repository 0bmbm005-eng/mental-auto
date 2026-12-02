# coding: utf-8
import pathlib,json,collections,hashlib
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());r=load('results.json');gold=load('expected.PRIVATE.json');schedule=load('schedule.json');c=load('cleanup.json');assert c['temporaryPortClosed'] and c['usualVersionUnchanged'] and len(r)%3==0;ensemble=[]
for i in range(0,len(r),3):
 group=r[i:i+3];sid=group[0]['variant'].split('-')[0];assert all(x['variant'].split('-')[0]==sid for x in group);votes=collections.Counter(x['selection']['selectedQuote'] for x in group if not x.get('error') and x.get('selection'));winning=votes.most_common(1)[0][0] if votes and votes.most_common(1)[0][1]>=2 else None;selected=next((x['selection'] for x in group if x.get('selection',{}).get('selectedQuote')==winning),None);g=gold[sid];passed=selected is not None and selected['selectedQuote']==g['expectedQuote'] and [selected['start'],selected['end']]==g['expectedSpan'];ensemble.append({'suiteId':sid,'caseId':g['caseId'],'selection':selected,'pass':passed,'individualVotes':group,'wallSeconds':sum(x['wallSeconds'] for x in group)})
 for x in group:
  raw=load(x['variant']+'/response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
 if not passed:assert i==len(r)-3,'Did not stop at first failure'
summary={'plannedCases':43,'completedCases':len(ensemble),'passedCompletedCases':sum(x['pass'] for x in ensemble),'unrunCases':43-len(ensemble),'requestsSent':len(r),'stoppedAtFirstFailure':bool(ensemble and not ensemble[-1]['pass']),'adopted':False}
lines=['3方式多数決の共通43件診断（T8を先に確認、最初の不合格で打切り）',json.dumps(summary,ensure_ascii=False),'原文・候補文言・順序・期待値は共通固定セットを維持。3方式の2票以上で同じ候補だけを採用。補正・追加投票・再試行なし。']
for x in ensemble:
 lines.append(f"{x['suiteId']} / {x['caseId']}: 多数決 {x['selection']} / {'合格' if x['pass'] else '不合格'}")
 for v in x['individualVotes']:lines.append(v['variant']+': '+str(v['selection']))
lines+=['未実行を合格と数えない。43件全体の精度や全件合格とは報告しない。','保存応答の既知8件8/8と新規4件4/4でも、別の既知難例へは通用しなかった。全方式が共通して誤る場合、多数決では修正できない。本体採用は保留。','各方式の実応答・選択ID/引用の対応・採点・時刻・サーバーログを保存。全応答完了・非打切り。一時サーバー停止済み。通常設定・本体変更、commit、pushなし。']
(p/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(p/'ensemble-results.json').write_text(json.dumps(ensemble,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
