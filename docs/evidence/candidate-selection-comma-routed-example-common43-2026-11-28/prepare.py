# coding: utf-8
import pathlib,json,copy,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;src=b/'candidate-selection-structural-fallback-common43-2026-11-28';examples=b/'candidate-selection-main-time-example-placement-ten-2026-11-28';qs=json.loads((src/'requests.json').read_text());fs=json.loads((src/'fallback-requests.json').read_text());example=json.loads((examples/'diff-check.json').read_text())[0]['addedExample'];manifest=[]
# Transform only public input and prompt text. Gold is loaded afterwards.
for key,q in qs.items():
 d=json.loads(q['messages'][1]['content']);add=any('、' in candidate for candidate in d['candidateQuotes'])
 for obj in [q,fs[key]]:
  if add:
   s=obj['messages'][0]['content'];marker='候補順に意味はありません。';assert s.count(marker)==1 and example not in s;obj['messages'][0]['content']=s.replace(marker,example+marker)
 manifest.append({'requestId':key,'caseId':d['sourceId'],'addExample':add,'rule':'any candidate quote contains Japanese comma','usesGold':False})
gold=json.loads((src/'expected.PRIVATE.json').read_text());assert len(qs)==43
for name,v in [('requests.json',qs),('fallback-requests.json',fs),('expected.PRIVATE.json',gold),('routing-manifest.json',manifest)]: (p/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for name in ['benchmark.mjs','selection-guard.mjs','report.py']:(p/name).write_bytes((src/name).read_bytes())
s=(b/'candidate-selection-structural-fallback-nine-2026-11-28'/'run-temporary.py').read_text();marker="assert not (O/'temporary-server.pid.json').exists(),'Do not rerun'";gate="\naudit=json.loads((O/'offline-design-audit.json').read_text());assert audit['pass']==10 and audit['total']==10,'Design audit gate failed'\nprior=O.with_name('candidate-selection-main-time-example-placement-ten-2026-11-28')\nassert json.loads((prior/'cleanup.json').read_text())['temporaryPortClosed'],'Previous server active'\n";assert s.count(marker)==1;(p/'run-temporary.py').write_text(s.replace(marker,marker+gate))
(p/'DESIGN.txt').write_text('新方式：候補文字列に日本語読点が1つでもあれば別語彙の主動作時間除外例を既存例文の後に追加し、それ以外は既存の2段処理の指示のまま使う。原文や候補を読点で分割/除外しない。条件は原文/候補のみを使い、ケースIDや期待値や応答内容を使わない。全43件の両段リクエスト/期待値/ルーティングを事前固定。設計時参照済み10応答を組み合わせたオフライン監査10/10のみを実行ゲートとするが、新規精度とは扱わない。新たに43件を各1処理、T8先頭の元順、最初の不合格で停止。未実行は合格に数えない。モデル/生成設定/Schema/2段処理固定。追加送信は構造不正時だけ最大1回、意味正誤は使わない。既知失敗に合わせた設計であり、全件合格でも難例と新規文の検証前に採用しない。本体/通常設定/commit/push変更なし。一時サーバー停止。\n');(p/'frozen-hashes.json').write_text(json.dumps({name:hashlib.sha256((p/name).read_bytes()).hexdigest() for name in ['requests.json','fallback-requests.json','expected.PRIVATE.json','selection-guard.mjs','DESIGN.txt','routing-manifest.json']},indent=2)+'\n');print('43 routed request pairs frozen')
