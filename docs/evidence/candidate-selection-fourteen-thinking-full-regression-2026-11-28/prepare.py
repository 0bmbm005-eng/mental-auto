# coding: utf-8
import pathlib,json,hashlib
p=pathlib.Path(__file__).resolve().parent;b=p.parent;frozen=b/'candidate-selection-prefix-role-balanced-full-regression-2026-11-28';comparison=b/'candidate-selection-fourteen-thinking-five-ab-2026-11-28';qs=json.loads((frozen/'requests.json').read_text())
for q in qs.values():q['model']='qwen3:14b-q4_K_M';q['think']=True;q['options']['num_predict']=4096
(p/'requests.json').write_text(json.dumps(qs,ensure_ascii=False,indent=2)+'\n')
for f in ['expected.PRIVATE.json','chains.json','fallback-requests.json','provenance.json','prefix-role.mjs','selection-guard.mjs']:(p/f).write_bytes((frozen/f).read_bytes())
(p/'expected-models.json').write_bytes((comparison/'expected-models.json').read_bytes())
s=(frozen/'benchmark.mjs').read_text().replace('AbortSignal.timeout(120000)','AbortSignal.timeout(240000)').replace('raw.eval_count<512','raw.eval_count<4096');(p/'benchmark.mjs').write_text(s)
s=(comparison/'run-temporary.py').read_text().replace("version=get(11434,'/api/version');", "gate=json.loads((O.with_name('candidate-selection-fourteen-thinking-five-ab-2026-11-28')/'summary.json').read_text());assert gate['onPass']==5 and not gate['regressed'],'Five-case gate not met'\nversion=get(11434,'/api/version');");(p/'run-temporary.py').write_text(s)
s=(frozen/'report.py').read_text().replace("raw['eval_count']<512","raw['eval_count']<4096").replace('役割分類＋対になる例文の全回帰','14b思考ON＋役割分類と対になる例文の全回帰');(p/'report.py').write_text(s)
(p/'DESIGN.txt').write_text('前回固定済み66回帰条件を入力/候補/役割比較/Schema/controller/期待値/順序とも維持。qwen3:14b-q4_K_M、thinktrue、num_predict4096、temperature0、seed42、streamfalseを5件比較と同じに固定。5件ON全件合格かつ退行なしの場合だけ起動。各1回66HTTP上限、240秒応答タイムアウト、最初の不合格で停止し未実行を合格に数えない。完了と出力上限を検証。期待値は採点のみ、再送なし。全回帰66/66のみ未見20件へ。通常設定/本体/commit/push変更なし。一時11435停止。\n')
(p/'frozen-hashes.json').write_text(json.dumps({f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['requests.json','expected.PRIVATE.json','chains.json','fallback-requests.json','provenance.json','prefix-role.mjs','selection-guard.mjs','expected-models.json','benchmark.mjs','DESIGN.txt']},indent=2)+'\n');print('66 requests fixed; execution gated on five-case result')
