# AGENTS.md

このファイルは、`mental-auto` を触る人間や AI 向けの作業ガイドです。README を読んだあと、実装変更や仕様整理に入る前提で使ってください。

## ユーザーの「保存」指示

2026-11-30の明示指示により、このプロジェクトでユーザーが「保存」「保存して」と依頼した場合は、次の4か所への保存を一連の作業として行う。

1. 開発ノート：`docs/development-notes/YYYY-MM-DD.md` にJST日付の成果・判断・検証・残課題を記録する。Git側の正本とする。
2. Obsidian：保管庫 `/Users/kei/projects/KG/mental-auto/memory/` の `YYYY年M月D日.md` に同じ日報を反映し、`mental-auto 開発の全体まとめ.md` の最新状況も更新する。既存の履歴は保持する。保存先が存在しない別端末では、勝手に別の保管庫を作らず未完了として報告する。
3. Git：関連するソース・テスト・文書・必要な生成物を確認し、適切な検査後に現在の作業ブランチへコミットする。ステージ済み生成物は `npm run check:generated` で確認する。
4. GitHub：そのブランチへ通常のpushを行い、リモートのコミットID一致を確認する。mainへの統合、force push、別の公開先への転送をこの指示から推測しない。

GitHubは公開リポジトリのため、個人ログ・本番回答の原票・認証情報・端末設定バックアップは含めず、開発要約と共有可能な実装・検証資料を保存する。別リポジトリへ適用する際は公開範囲を再確認する。

4か所は同時に確定する仕組みではない。保存前に既存内容・競合を確認し、外部ノートの変更前バックアップを確保する。4か所とも読み戻しまたはコミットIDで確認できた場合だけ「保存完了」と報告する。失敗時は完了した保存先と未完了の保存先を分け、既存内容や原本を失わせない。明示された「ローカルだけ」「push不要」等の個別指示を優先する。

## このリポジトリの現在地

- JST 日付の Markdown ログを書き出す CLI
- 実装の中心は [src/index.ts](src/index.ts) 1 ファイル
- テストは [test/index.test.ts](test/index.test.ts) が正
- `--stats` は実装済み
- `--advice` は直近3件の日次ログと振り返り質問の表示、Ollamaによる助言生成のCLI接続まで実装済み
- same-day append は実装済み
- `--sync-mirrors` / `--mirror-stats` / `--mirror-advice` は実装済み。Markdownを正本とする派生JSONを明示的に同期する
- `npm run doctor` は実装済みで、ローカル基本状態の確認に使える
- `--safe-share` は実装済みで、AI 共有前の最低限マスクに使える

## 最優先ルール

- 事実ベースで書く
- 未実装は未実装と明記する
- README は読み物ではなく運用手順として保つ
- 例は必ずコピペ実行可能にする
- 仕様を増やすときは、README と docs を同時に更新する
- 既存機能を変えたらテストを足す

## 変更前に見る場所

1. [README.md](README.md)
2. [src/index.ts](src/index.ts)
3. [test/index.test.ts](test/index.test.ts)
4. [docs/design.md](docs/design.md)
5. [docs/tasks.md](docs/tasks.md)

## セットアップ

```bash
cd mental-auto
npm install
npm run build
npm run doctor
npm test
```

動作確認:

```bash
node dist/index.js "確認メモ"
```

## 実装上の重要ポイント

### 日付

- JST 固定
- `getJstDateString()` が基準
- 日付関連の仕様変更はテスト追加必須

### 出力先

- デフォルトは `logs/YYYY-MM-DD.md`
- `--output-dir` 指定時も `PATH/YYYY-MM-DD.md` ではなく `PATH/logs/YYYY-MM-DD.md`

### 同日再実行

- same-day append は実装済み
- 同じ日付のログが存在する場合、既存内容を保持したまま新しいエントリを末尾に追記する
- 追記エントリには `## Entry YYYY-MM-DD HH:mm:ss JST` 形式のタイムスタンプ見出しが付く
- この仕様を変える場合は、README と docs とテストを同時に更新する

### CLI オプションの実装状況

以下は2026-11-29に実装済み。

- `--mirror-stats`
- `--mirror-advice`

生成は `--sync-mirrors`。古い・不足したmirrorはエラーにする。`--grounded-advice` は引用一致を検証するJSON v2の別経路で、意味分類や網羅性は保証しない。`--select-modifiers FILE` は候補生成・位置付き選択のCLI入口（既定preview、`--run-selection`で送信）。Pythonは `MENTAL_AUTO_PYTHON` で指定可能。

`--stats` は実装済み。

`--advice` は直近3件の日次ログを古い日付から順に読み込み、AI なしでログ内容と振り返り質問を表示する。AI なしでも既存機能は利用可能。

AI入力形式の設計と、`--advice --advice-provider ollama` による助言生成のCLI接続は実装済み。生成結果は JSON として stdout に出力し、元ログには書き込まない。Issue #8は First step 完了としてクローズ済み。

`--sanitize-advice` は `--advice --advice-provider ollama` と併用し、送信するログ本文のコピーだけにメールアドレス・APIキーらしき文字列・ローカルパスのマスクを適用します。長文省略・空白整理・改行変換は行わず、日付・順序・元ログを保持します。未指定時は本文を加工しません。`sanitized: true` は限定的なマスク適用済みを意味し、人名・会社名・住所・電話番号などを含む完全な匿名化や、すべての秘密情報の検出を保証しません。パスなどの一致範囲が周辺の記述を巻き込む場合もあります。

Ollama応答はJSONの構造・型と日付の整合性を検証します。`recordedStatements` / `selfEvaluations` の各 `date` は入力ログに存在する必要があり、同日付の複数記述と空配列を許可します。`repeatedPatterns` の各 `evidenceDates` は入力ログに存在する重複のない2日以上が必要で、パターンの空配列は許可します。記述内容そのものがログに裏付けられているかは自動検証しません。品質・再現性の検証は今後の課題です。

`--safe-share` は別経路で、Ollama送信時には自動適用されません。

将来、新しいオプションや機能を実装する場合は、少なくとも次を一緒に更新すること。

- CLI パース
- 単体テスト
- README の実行例
- `docs/design.md` の設計更新
- `docs/tasks.md` の TODO 整理

## ドキュメント更新ルール

- 利用者向けの入口は `README.md`
- 設計意図や未実装境界は `docs/design.md`
- 今後の作業候補は `docs/tasks.md`
- 実装準拠の詳細メモは既存 docs に追記してよい

README に向いている内容:

- セットアップ
- 実行コマンド
- 実際の挙動
- 運用上の注意

README に向いていない内容:

- 未確定の将来仕様
- 長い議論
- ふわっとした構想メモ

## 生成ファイルのコミット前確認

開発用 clone では `npm run hooks:install` で pre-commit を有効化する。既存フックがある場合は README の手順に従う。ソースと生成物をステージ後、`npm run check:generated` でコミット予定内容の一致を確認する。自動ステージは行わない。

## 変更時チェックリスト

```bash
npm run build
npm test
```

仕様変更を含む場合の追加確認:

- README のコマンド例がまだ正しいか
- エラーメッセージ例が実装と一致しているか
- 未実装一覧が古くなっていないか

## よくある誤解

- `mental-auto` は現時点では高度な分析 CLI ではない
- 通常の `--advice` は AI なしで動作し、`--advice-provider ollama` を追加すると AI による助言を生成する
- `mirror-logs` はMarkdownから明示同期する派生JSONで、正本ではない
- same-day append は実装済み
- 同日再実行では既存ログを上書きせず、新しいエントリを末尾に追記する

## 次に広げるなら

優先度の高い候補は [docs/tasks.md](docs/tasks.md) を参照してください。
