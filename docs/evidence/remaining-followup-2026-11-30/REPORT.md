# 残課題の点検と改善（2026-11-30 JST）

課題一覧は [tasks.md](../../tasks.md) 冒頭に整理。今回の改善対象は、人手比較の再実行手順、改行による候補漏れ、取得済み状態の文書整合である。既存作業を保持し、コミット・push・公開サイトの更新・Ollamaの再起動や設定変更は行っていない。

## 第1段階：比較経路と取得状態

追加16件の回答は取得済み。独立性はhuman/blind-review・independenceDeclared=trueという本人申告であり、independenceVerified=false。1名の回答を基準にできるが、唯一の正解や複数人の合意とはしない。取得前の引き継ぎ記録に現在地を追記し、現行ガイドの取得済み／未取得の食い違いを整理した。元回答・訂正履歴は変更していない。

`score:annotations` を追加。既定候補選択CLIの保存済み出力について、packetのSHA・原文・対象位置・requestIdを照合し、元応答の候補IDから位置を再復元する。一致／不一致／棄権／エラー／出力欠落、候補内包含を区別する。曖昧・未判断・説明部分なしは単一範囲の一致率から除外し、棄権を正しい否定に数えない。追点検では余分な入力項目を含むpayload改変も拒否するよう強化した。絵文字の位置、改変拒否、棄権を含む分母、曖昧さの分離を4テストで確認した。

## 実モデル評価の停止

既存CLI `node dist/index.js --select-modifiers INPUTS.json --run-selection` で16件を各3回評価する計画だった。既定設定はqwen3:14b-q4_K_M、think=true、stream=false、temperature=0、seed=42、num_predict=4096、直列。ローカルdigestは `bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8`。入力は元packetのcasesをそのまま渡し、人手回答・期待範囲は送信していない。

プロセス一覧ではOllamaサーバー以外の検証を確認できなかったが、実行後にサーバーログで別経路 `/api/codex/v1/responses` との重複を確認した。[該当時間帯のAPI記録](overlapping-api.log)に、今回の `/api/chat` と別経路の呼出しが混在する。事前のプロセス確認だけでは不足していた。今回起動したdriverとCLIだけを停止し、モデル評価を中断。1巡分の出力保存にも至っておらず、48試行完了・正答率・速度・改善効果を報告しない。今回の実モデル生成は採用判断に使わない。

再実行前には、プロセスだけでなくOllamaのAPIログも読み取り専用で確認する。同じインスタンスへの別通信が継続する場合は実行しない。APIが一時的に静かでも、その後の排他が保証されたとはしない。評価中に重複が判明した結果も採用しない。

## 第2段階：改行直前の候補漏れ

停止後はモデル通信なしで作業した。[改善前preview](before-preview.json)では `n1` の原文 `窓辺で育てていた\n苗を植え替えた。` の対象「苗」直前の改行が文境界扱いになり、候補が空だった。人手範囲 `窓辺で育てていた`（Unicode半開区間0–8）が候補にない。

v14は対象語直前の単一改行と周辺空白だけを解析用コピーで取り除き、v13の境界提案を利用する。モデルへ渡す原文と対象位置は変更せず、引用は改行前で終わる。空行・句点を越えない。それ以外の入力は既存v13の結果をそのまま返す。

[改善後preview](after-preview.json)で人手範囲の候補内包含は15/16→16/16。残り15件の送信予定データは完全一致した。引用と対象位置は元packetに照合。LF／CRLF／空白／絵文字／主題のみ／句点／空行を含む作者作成8件と、既存候補・位置・scope・review回帰で確認した。この16件は失敗を見て調整した開発集合になった。別の人手回答や未知入力のモデル精度を証明しない。

## 再生と残課題

```bash
npm run build
npm test
npm run test:candidates
npm run test:candidate-whitespace
npm run test:candidate-positions
npm run test:candidate-scope
npm run test:candidate-review
node docs/evidence/remaining-followup-2026-11-30/verify.mjs
```

PythonにJanome 0.5.0が必要。必要なら `MENTAL_AUTO_PYTHON` にそのPythonを指定する。保存previewの再生はモデル通信しない。実モデル比較、場所・頻度・長文の選択変動、意味分類の未知入力品質、実機操作、追加の独立人手回答、学習データの項目単位資料は未解決として残す。入力画面・通常助言v1の動作は今回変更していない。

検証結果：ビルド・全357テスト、上記5種類の候補チェック、保存previewの再生が通過。既存の文書・help・semantic-followup・review-completion・all-remaining・quality-evidenceの6チェックも通過した。既存の大量の変更は保持し、今回の変更は採点モジュール／script／テスト、候補生成bridge／v14／空白チェック、package／CI、現行文書と新規の本証跡に限定する。Gitへのステージ・コミット・pushは行っていない。

READMEのbash実行例は初回42/48。既定のPython 3.9にはJanomeがなかったため、用意済みのJanome 0.5.0環境を `MENTAL_AUTO_PYTHON` に指定して再実行し48/48を確認した。オンライン導入・モデル通信は既存fixtureによる隔離検証であり、実サービスの成功とはしない。採点CLIのpreview拒否は終了1、実出力空配列は未回答16件として終了2になることも確認した。今回停止した2プロセスは、停止後の一覧に存在しない。
