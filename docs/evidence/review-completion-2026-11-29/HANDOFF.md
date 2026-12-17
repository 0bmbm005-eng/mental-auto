# 外部回答が必要な項目

## 現在の取得状況（2026-11-30）

追加16件はユーザーのチャット回答を取得・位置検証済み。[原回答と申告経緯](../annotation-usability-2026-11-29/REPORT.md)を保持している。human/blind-review・independenceDeclared=trueという本人申告で、independenceVerified=false。1名の回答であり、複数名の合意や唯一の正解は未確認。既存公開15件と元の依頼3件は未回答。現在の収集・保存済みモデル出力の採点手順は[注釈手順](../../annotation-guide.md)を参照。以下は取得前の引き継ぎ記録で、「未取得」「未送信」を現在の状態として読まない。

## 独立した直接注釈

協力者の存在は確認済み。回答JSONは未取得。まず [既存15件の画面](../all-remaining-2026-11-29/annotation-review.html)、続いて [追加16件の画面](human-review.html) を、それぞれ未記入のまま協力者へ渡す。追加分は場所・頻度の付け替え、改行、対象名詞の反復、Unicode、長い前後文を含む。正解やモデル出力を見せず、わからない・複数解釈をそのまま残す。1人でも回答を取得できる。2人以上なら別々に回答してもらってから比較する。

画面は通信しない。「回答JSONを保存」で保存したファイルを受け取る。既存15件と追加16件の原文ハッシュは異なるので混ぜない。`/tmp/review-A.json` は実際に返された回答を配置したパスへ置き換える。

```bash
npm run validate:annotations -- docs/evidence/review-completion-2026-11-29/human-inputs.json /tmp/review-A.json
npm run compare:annotations -- docs/evidence/review-completion-2026-11-29/human-inputs.json /tmp/review-A.json /tmp/review-B.json
```

返却後に原回答・入力SHAを保存し、未回答と曖昧さを集計する。モデル評価前に採点対象と許容する範囲を固定する。曖昧例は一意な正解の完全一致率へ混ぜず、許容範囲との一致・棄権を別計数する。注釈確定後に初めて同じモデル設定で選択を実行する。失敗から規則を調整した入力は開発集合へ移し、別の新規入力で再評価する。回答者の独立性の申告は検証済みの事実とは扱わない。

元の依頼3件（包み・貝殻・額）は引き続きモデル未送信。追加16件も今回のモデル評価には使っていない。作者が新しく作った入力だけで第三者注釈や学習非重複を証明しない。

## 学習データとの重複

照会資料は以下で固定する。これは送信用の依頼内容であり、外部へ送信はしていない。

- ローカルモデル `qwen3.5:9b`、digest `c97eb11d70b1acdc88af01eef566c1fe4f7fbe93eb1afc06871132f293ff425a`。記録元は [環境原本](../all-remaining-2026-11-29/scope-coverage/environment.json)。タグ名だけで上流の学習対象と同一とは判定しない。
- 比較モデル `qwen3:14b-q4_K_M`、digest `bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8`。
- 公開注釈の出典・ライセンス・加工は [provenance](../remaining-quality-2026-11-29/public-provenance.json)。UD Japanese GSD commit `c662dc96ed5ee5ac0fc8b5e44261557e431f50e6`、CC BY-SA 4.0、UD Japanese GSD contributors。製品の修飾全範囲の直接注釈ではなく、構文注釈からの機械投影。

モデル提供元／量子化配布元に確認する内容：ローカルdigestから上流チェックポイントへの対応、事前学習・継続学習・微調整それぞれの使用コーパスの版と項目単位の照合資料、当該UD commitや派生・ミラー・再配布を含む使用有無。回答と根拠資料を保存し、確認できる範囲で各fixtureの包含・除外・不明を分ける。一般的なモデルカードや「公開データを使用」という説明だけなら不明のままにする。

現状、これらの項目単位資料は未取得。新規入力や文字列非一致も意味の近い学習例の不存在を証明しない。公開集合は構文投影への回帰一致、新規作者例は限定的な対照評価、人手例は返却後の独立評価として別々に報告する。
