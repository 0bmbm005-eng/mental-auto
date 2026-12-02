# coding: utf-8
import pathlib,hashlib,json
p=pathlib.Path(__file__).resolve().parent;target=pathlib.Path('/Users/kei/projects/KG/mental-auto/memory');evidence=pathlib.Path('/Users/kei/projects/mental-auto/docs/evidence')
def link(name,label):
 f=evidence/name/'REPORT.txt';assert f.exists();return f'[{label}]({f})'
n27='''# mental-auto 作業記録｜2026年11月27日

## 今日の作業

固定候補からの引用選択について、保存結果の監査、候補順・Schema・指示・出力形式の比較と、時間表現の欠落条件の診断を行った。

## 進んだこと

- 保存済み64観測を共通8ケースで再採点した。全件合格する追加指示はなかった。
- 保存済み70応答を参照し、重複を除く43リクエストの共通評価セットを固定。元の入力・期待値・コードポイント範囲・出典を保持した。この43件を一度に新規実行した成績ではない。
- 対象名詞の直前で終わる候補への限定は、T8で局所的改善。新規4ケースは対照2/4→比較3/4で退行なし。ただしA3は時間表現を欠落し、候補順を変えた比較でも順位依存が残った。
- 候補番号出力は固定8件で3/8→4/8。A3が改善した一方、候補限定と組み合わせると変更3件で1/3→0/3に退行したため不採用。
- T1・T2は主節の「今朝」を除いても不合格。T1では「箱に」ありで昨日を欠落、なしでは保持した。
- 別の3組では場所句あり2/3、なし3/3。「先週庭で使った」の先週が落ちたが、他の場所句を含む例は成功した。
- 時間語と場所語の4通りでは「先週＋庭で」だけが不合格だった。語句の組合せによる差を観測したが、各1回で原因は未確定。
- 時間と場所の両方を保持する1文の追加は、固定8件で6/8→6/8。T1・B3を改善できず採用しなかった。

## 分かったこと・残った問題

局所的に有利な変更も、未見例や候補順変更、方式の組合せで失敗・退行する。一般的な精度改善は未達。T1・T2・T8・B3などの失敗を評価から取り除かず、既存成功例の退行ゼロを採用条件として維持する。

## 保存先

'''
for folder,label in [('candidate-selection-common-evaluation-audit-2026-11-27','共通8ケースの保存結果監査'),('candidate-selection-frozen-common-suite-2026-11-27','共通43件の固定評価セット'),('candidate-selection-target-adjacency-heldout-four-2026-11-27','候補限定の新規4ケース'),('candidate-selection-adjacency-order-factorial-2026-11-27','候補除外と順位の比較'),('candidate-selection-index-adjacency-combined-2026-11-27','番号出力と候補限定の組合せ'),('candidate-selection-b3-time-place-cross-2026-11-27','B3の時間語と場所語'),('candidate-selection-time-place-retention-rule-eight-ab-2026-11-27','時間と場所の保持指示')]:n27+='- '+link(folder,label)+'\n'
n27+='''
## 現在地

本体・通常Ollama設定の変更、commit、pushなし。各一時サーバーは終了後に停止。成功数は比較条件ごとの成績で、異なる試験を合算して一般精度とは扱わない。

## 次に確認すること

指示を増やすだけでなく選択手順を変える案を、固定した失敗例と成功例で比較する。11月28日に実行した2段階方式は翌日のノートに記録する。
'''
n28='''# mental-auto 作業記録｜2026年11月28日

## 今日の作業

修飾動作とその時間表現を先に構造化し、その応答を参照して固定候補を選ぶ2段階方式を検証した。

## 進んだこと

- 固定8件で現方式各1回、2段階方式各1回、計24リクエストを直列実行した。
- 現方式5/8件、2段階方式3/8件。T1・T2・B3は改善せず、MとB1が退行した。
- Mは「そのあと使った」から「使った」へ、B1は「昨日棚に置いた」から「棚に置いた」へ短縮された。
- 処理時間合計は現方式37.530秒、2段階96.205秒。ケース中央値は4.545秒と11.973秒。各方式1回でウォームアップ分離なしの参考値。
- 第1段階には主節と修飾節の取り違えが残った。T1やB1では時間表現を拾っても最終選択に反映されなかった。意味誤りの補正や追加試行はしていない。

## 判断

精度維持の条件を満たさないため不採用。後続43件は実行していない。入力・生応答・段階別の構造化結果・採点・計測・ログを保存した。

## 保存先

- '''+link('candidate-selection-event-time-two-stage-eight-ab-2026-11-27','2段階方式の全記録')+'''

証拠フォルダ名の日付は準備日の11月27日。実行は11月28日JSTであり、生応答の送信・完了時刻に基づいて区別した。

## 現在地と次に確認すること

一時サーバー停止済み。本体・通常設定変更、commit、pushなし。次は評価対象とは別語彙の短い例を追加し、時間と場所を含む修飾全体の選択が改善するか、失敗例と成功例で比較する。
'''
for name,text in [('2026年11月27日.md',n27),('2026年11月28日.md',n28)]:
 assert not (target/name).exists(),name;(p/name).write_text(text)
name='mental-auto 開発の全体まとめ.md';old=(target/name).read_text();new=old.replace('更新日：2026年11月22日','更新日：2026年11月28日',1);point='## 1. 作っているもの';latest='''## 2026年11月28日の追記

固定候補から引用範囲を選ぶ開発用診断を継続している。保存結果の監査と重複を除いた43件の共通評価セットを整備した。通常CLIへの接続や本体の変更は行っていない。

候補限定・候補順・Schema・追加指示・番号出力で局所的な改善はあったが、未見例や方式の組合せでは欠落や退行が残り、一般的な精度改善は未達。11月28日の2段階方式は固定8件で5/8→3/8に退行し不採用とした。各比較の試行数・対象が異なるため成績を合算しない。

詳細は [[2026年11月27日]] と [[2026年11月28日]] を参照。以下の全体まとめは11月22日時点の整理として保持する。

''';assert point in new;new=new.replace(point,latest+point,1);(p/name).write_text(new)
(p/'guards.json').write_text(json.dumps({name:hashlib.sha256((target/name).read_bytes()).hexdigest()},ensure_ascii=False,indent=2)+'\n')
print('3 note updates prepared; target files unchanged')
