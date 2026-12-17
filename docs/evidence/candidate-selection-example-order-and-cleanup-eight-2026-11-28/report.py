# coding: utf-8
import pathlib,json,hashlib,copy
p=pathlib.Path(__file__).resolve().parent;load=lambda f:json.loads((p/f).read_text());rows=load('results.json');gold=load('expected.PRIVATE.json');qs=load('requests.json');c=load('cleanup.json');assert len(rows)==24 and c['temporaryPortClosed'] and c['usualVersionUnchanged']
by={mode:{r['caseId']:r for r in rows if r['variant'].endswith('-'+mode)} for mode in ['control','swap','clean']};summary={}
for mode,rs in by.items():
 summary[mode]={'pass':sum(r['pass'] for r in rs.values()),'total':len(rs),'improved':[k for k in rs if mode!='control' and not by['control'][k]['pass'] and rs[k]['pass']],'regressed':[k for k in rs if mode!='control' and by['control'][k]['pass'] and not rs[k]['pass']]}
lines=['追加例の順序交換と例内主節時間削除（既知8件、3条件各1回）',json.dumps(summary,ensure_ascii=False),'controlは保存済みの時間場所例+入れ子例の版。swapは追加2例の順序だけ交換。cleanは入れ子例の写真を今朝整理した。から今朝だけ削除。評価入力・候補・候補順・対象ID・モデル・生成設定・Schemaは同一。期待値は採点のみ。']
for r in rows:
 q=qs[r['variant']];base=qs[r['caseId']+'-control'];norm=copy.deepcopy(q);norm['messages'][0]=base['messages'][0];assert norm==base
 raw=load(r['variant']+'/response.raw.json');assert raw['done'] and raw['done_reason']=='stop' and 0<raw['prompt_eval_count']<32768 and raw['eval_count']<512
 s=r['selection'];g=gold[r['variant']];assert r['pass']==(s['selectedQuote']==g['expectedQuote'] and [s['start'],s['end']]==g['expectedSpan']);lines.append(f"{r['variant']}: {s['selectedQuote']} [{s['start']},{s['end']}) / {s['rank']}位 / {'合格' if r['pass'] else '不合格'}")
winners=[k for k in ['swap','clean'] if summary[k]['pass']==8 and not summary[k]['regressed']];summary['eligibleForFullSuite']=winners;summary['adopted']=False
lines+=['後続43件へ進む条件を満たす案: '+str(winners),'8/8未達の案は後続43件を実行しない。8/8でも既知例の各1回であり、一般精度や再現性の証明ではない。','一時サーバー停止済み。通常設定・本体変更、追加試行、commit、pushなし。開発ノートへの追記は再試行していない。']
(p/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(p/'REPORT.txt').write_text('\n'.join(lines)+'\n');(p/'artifact-hashes.json').write_text(json.dumps({str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.name!='artifact-hashes.json'},indent=2)+'\n');print('\n'.join(lines))
