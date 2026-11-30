# coding: utf-8
import pathlib,hashlib,json
p=pathlib.Path(__file__).resolve().parent;t=pathlib.Path('/Users/kei/projects/KG/mental-auto/memory/2026年11月28日.md');s=t.read_text();old='一時サーバー停止済み。本体・通常設定変更、commit、pushなし。次は評価対象とは別語彙の短い例を追加し、時間と場所を含む修飾全体の選択が改善するか、失敗例と成功例で比較する。';assert s.count(old)==1
new='一時サーバー停止済み。本体・通常設定変更、commit、pushなし。例示追加は局所改善に留まり本体採用は保留。T2・B3の欠落を固定評価に残し、既存成功例の退行ゼロと全件合格の条件を維持する。';s=s.replace(old,new)
heading='## 現在地と次に確認すること';assert s.count(heading)==1
extra='''## 短い選択例を追加した比較

2段階方式の後、評価対象とは異なる語彙の例「一昨日倉庫で見つけた工具」を選ぶ説明を1つ追加した。入力・候補順・モデル・生成設定・出力Schemaは固定し、対照との差がsystemの例示1つだけであることを送信前後に照合した。

- 固定8件を各版1回、計16リクエストで比較。対照5/8件、例示追加6/8件。
- T1は「箱に入れた」[2,7)から「昨日箱に入れた」[0,7)に改善した。
- T2・B3は欠落したまま。I・M・F4・H1・B1は両版合格し、今回の退行はなかった。
- 既知例各1回の局所改善であり、一般精度や再現性は未確認。8/8未達のため後続43件は実行せず、採用は保留した。

[例示追加のリクエスト・生応答・採点記録](/Users/kei/projects/mental-auto/docs/evidence/candidate-selection-time-place-example-eight-ab-2026-11-28/REPORT.txt)

'''
s=s.replace(heading,extra+heading);(p/'2026年11月28日-followup.md').write_text(s);(p/'followup-guard.json').write_text(json.dumps({'sha256':hashlib.sha256(t.read_bytes()).hexdigest()},indent=2)+'\n')
