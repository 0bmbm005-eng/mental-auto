# mental-auto Specification

## プロジェクト概要

`mental-auto` は、日次メモを Markdown のログファイルとして記録・振り返りするための TypeScript 製 CLI ツールです。日次ログの保存と同日追記を基本とし、mobile inbox の取り込み、月次・週次サマリー、ログ統計、直近3件のログの振り返りやOllamaによる助言生成などの機能を備えています。

この文書は、現行の実装・README・テストから確認できる仕様を整理したものです。不明な点や未実装の機能は、そのまま「不明」「未実装」と記載します。

## 目的

- 日々のメモを一定形式の Markdown ログとして残す
- JST 基準の日付でログファイルを生成する
- 蓄積したログを集計・振り返りに活用する
- 助言生成や自己振り返り機能を段階的に改善できる土台を保つ
- CLI として再利用できる最小構成を保つ

## 現在の機能一覧

- メモ文字列から日次ログ本文を生成する
- JST の当日日付を `YYYY-MM-DD` 形式で求める
- `--date` で対象日を明示指定する
- `--output-dir` で出力先のベースディレクトリを切り替える
- `--memo` でメモ本文を 1 引数として指定する
- `--import-mobile` で mobile inbox Markdown を対応日ログへ取り込む
- `--dry-run` で import 予定だけを表示する
- `--safe-share` で共有向けの最低限マスク済みテキストを stdout に出す
- `--help` / `-h` でヘルプを表示する
- `logs/` ディレクトリを自動作成してログを書き込む
- `npm run doctor` でローカル実行状態を点検する
- same-day append で同日の既存ログへ新しいエントリを追記する
- `--monthly-summary` で月次サマリーを生成する
- `--weekly-summary` で週次サマリーを生成する
- `--stats` でログの記録状況や月ごとの傾向を集計する
- `--advice` で直近3件の日次ログと振り返り質問を stdout に表示する
- `--advice --advice-provider ollama` で助言を生成し、JSONを stdout に表示する
- `--sanitize-advice` でOllama送信前に限定的なマスクを任意適用する

## CLIコマンド一覧

現行の `package.json` から確認できるコマンドは以下です。

- `npm run dev`
  - `tsx src/index.ts` を直接実行
- `npm run build`
  - `tsc -p tsconfig.json` で `src/index.ts` を `dist/index.js` にビルド
- `npm test`
  - `vitest run` を実行
- `npm run doctor`
  - `node dist/doctor.js` を実行
- `npm start`
  - `node dist/index.js` を実行
- `mental-auto`
  - `package.json` の `bin` で `./dist/index.js` に割り当て済み
  - ただし `private: true` のため、公開パッケージ前提の配布仕様は未整備

## 各オプション説明

### 通常実行

```bash
node dist/index.js 今日は少し疲れた
```

- 非オプション引数は空白区切りで連結され、メモ本文になります
- 出力先は実行ディレクトリ配下の `logs/YYYY-MM-DD.md` です

### `--date YYYY-MM-DD`

- ログの対象日を JST ベースの日付文字列で指定します
- 正規表現と `Date` による検証があり、不正値はエラーになります
- 例: `2026-13-01` は拒否されます

### `--output-dir PATH`

- 出力ベースディレクトリを切り替えます
- 実際の出力先は `PATH/logs/YYYY-MM-DD.md` です
- `PATH` は `resolve()` されるため絶対パス化されます

### `--memo TEXT`

- メモ本文を 1 引数で明示指定します
- `--memo` が指定されると、それ以降を含む通常引数は本文に追加されません
- 実装上は「通常引数より `--memo` を優先する」仕様です

### `--safe-share INPUT`

- 共有前の最低限マスク済みテキストを stdout に出します
- `INPUT` が既存ファイルならその内容を読みます
- 既存ファイルでなければ文字列として扱います
- 元ファイルは変更しません

### `--import-mobile FILE_OR_DIR`

- ファイル指定時はその 1 件を取り込みます
- ディレクトリ指定時は直下の `*.md` をファイル名順で処理します
- 採用するファイル名は `YYYY-MM-DD.md` のみです
- 本文から日付は読みません
- 対象ログは `logs/YYYY-MM-DD.md` です
- `## Mobile notes` セクションへ本文を追記します
- 取り込み後は同じディレクトリの `archive/` へ移動します

#### mobile import の重複検知

取り込み履歴は出力先の `logs/.mobile-import-history.json` に保存します。
`--output-dir PATH` 指定時は `PATH/logs/.mobile-import-history.json` です。
日付と、本文の CRLF→LF 変換・前後 trim のみを行った値の SHA-256 で比較します。
同じ日付・同じ正規化本文は追記をスキップし、`Skip duplicate:` を表示します。
同じ日付の異なる本文、異なる日付の同じ本文は取り込みます。日次ログの Markdown 形式は維持します。

履歴がなければ新規扱いです。導入前の取り込みは検知対象外です。
履歴を削除すると重複検知できなくなるため、ログと一緒に保管してください。
履歴の JSON・バージョン・エントリ形式が壊れている場合は、ログや元ファイルの変更前にエラーにします。

重複した元ファイルも入力元の `archive/` へ移動します。
同名が存在する場合は `YYYY-MM-DD.1.md`、`.2.md` のように連番を付け、既存ファイルを上書きしません。
archive 保存は上書き禁止のコピー後に元ファイルを削除します。
処理順は「ログ保存→履歴保存→archive移動」です（重複時はログ・履歴保存を省略）。
archive移動失敗後の再実行では履歴により追記をスキップします。
ただし、ログ保存後・履歴保存前の失敗では再実行時に重複が残り得ます。
ログと履歴の更新はトランザクションではなく、同じ出力先への並行取り込みは想定していません。

`--dry-run` は本文と履歴を読み、追記または重複スキップとarchive先の予定を表示します。
ログ・履歴・archive・元ファイルは変更しません。

### `--dry-run`

- `--import-mobile` と一緒に使います
- 読み取り予定、追記予定、archive 移動予定のみ表示します
- ファイルの書き換えや移動は行いません

### `--help`, `-h`

- ヘルプ文を表示して終了します
- ファイル出力は行いません

### `--stats`

- `logs/` 配下の日次ログを読み取り、記録状況を集計して stdout に表示します
- ログファイル数とエントリ数を集計します
- 最新ログと最古ログの日付を表示します
- 現在の連続記録日数と最長連続記録日数を集計します
- 最新ログからの経過日数を集計します
- 1ログ日あたりの平均エントリ数を集計します
- 1日の最大エントリ数と最も活動的な日を集計します
- 今月・先月のログ日数や記録率など、月ごとの記録状況と傾向を集計します
- ログファイルそのものは変更しません

実行例:

```bash
node dist/index.js --stats
```
### `--monthly-summary [YYYY-MM]`

- 指定した月の日次ログをまとめて月次サマリーを生成します
- 月を省略した場合は現在月を対象にします
- 対象月のログを日付順にまとめます
- 対象ログがない場合は空月用の定型内容を生成します

### `--weekly-summary [YYYY-Www]`

- 指定した ISO 週の日次ログをまとめて週次サマリーを生成します
- 週を省略した場合は現在週を対象にします
- 月曜から日曜までを 1 週間として扱います
- 月跨ぎ・年跨ぎの週にも対応します

### `--advice`

- 直近3件の日次ログ（3件未満なら存在する分）を古い日付から順に読み込みます
- 通常の `--advice` はAIを使わず、ログ内容と振り返り質問を stdout に表示します
- `--advice --advice-provider ollama` はローカルOllamaで助言を生成し、JSONを stdout に表示します
- 接続先は `http://127.0.0.1:11434/api/chat`、モデルは `qwen3.5:9b` です。Ollamaの起動とモデルの取得が必要です
- 元ログは変更せず、生成した助言のファイル保存は行いません
- ログが存在しない場合は `No logs found for advice` エラーになります

実行例:

```bash
node dist/index.js --advice
```

### `--advice-provider ollama` / `--sanitize-advice`

```bash
node dist/index.js --advice --advice-provider ollama
node dist/index.js --advice --advice-provider ollama --sanitize-advice --output-dir ./tmp
```

`--sanitize-advice` は `--advice --advice-provider ollama` と併用し、送信するログ本文のコピーだけにメールアドレス・APIキーらしき文字列・ローカルパスのマスクを適用します。長文省略・空白整理・改行変換は行わず、日付・順序・元ログを保持します。未指定時は本文を加工しません。`sanitized: true` は限定的なマスク適用済みを意味し、人名・会社名・住所・電話番号などを含む完全な匿名化や、すべての秘密情報の検出を保証しません。パスなどの一致範囲が周辺の記述を巻き込む場合もあります。

`--sanitize-advice` は `--output-dir` と併用できます。`--safe-share`、`--stats`、月次・週次サマリー、import、dry-run、本文引数、`--memo`、`--date` との併用は拒否します。`--help` / `-h` ではヘルプを表示できます。`--safe-share` は別経路で、整形・長文省略も行います。

### 2026-11-29の追加オプション

`--sync-mirrors` / `--mirror-stats` / `--mirror-advice` / `--grounded-advice` / `--mask-terms FILE` / `--select-modifiers FILE` / `--run-selection` を実装。[README](../README.md)の実行手順、[設計](design.md#cli接続運用整備2026-11-29)を正とする。従来助言JSON v1は維持する。

候補生成v12は場所・引用・副詞後、および連体化の「の」直後の形容詞から動詞を含む節の範囲を追加し、元候補も保持する。連用形直後の名詞を目的語とする後続動詞が同一文にある場合、接尾・非自立名詞を除いて判断保留とする。`abstain` / `reviewRequired: true` / 理由コードを返し、通信しない。errorがあれば終了1、errorなしで判断保留があれば終了2、他は0。previewにも適用する。保留は正解範囲の確定・コーパス注釈の訂正・抽出成功を意味しない。

## 出力例

### コマンド

```bash
node dist/index.js --date 2026-03-26 今日は 少し 疲れた
```

### 標準出力

```text
Saved log: /absolute/path/logs/2026-03-26.md (2026-03-26)
```

### 生成ファイル

```md
# 2026-03-26

今日は 少し 疲れた
```

### 空メモ時

```md
# 2026-03-26

_No memo provided_
```

## ディレクトリ構成

現行コードベースで確認できる主な構成です。

```text
mental-auto/

├─ README.md
├─ package.json
├─ package-lock.json
├─ tsconfig.json
├─ AGENTS.md
├─ src/
│  ├─ index.ts
│  ├─ doctor.ts
│  └─ safe-share.ts
├─ test/
│  ├─ index.test.ts
│  └─ doctor.test.ts
├─ dist/
│  ├─ index.js
│  └─ doctor.js
├─ logs/
│  └─ YYYY-MM-DD.md
├─ mobile-inbox/
│  ├─ YYYY-MM-DD.md
│  └─ archive/
└─ docs/
   ├─ design.md
   ├─ mental-auto-spec.md
   ├─ mental-auto-user-guide.md
   ├─ status.md
   └─ tasks.md
```

## ログ構造

ログは Markdown 1 ファイル 1 日構成です。

```md
# YYYY-MM-DD

<memo body or _No memo provided_>
```

仕様上のポイント:

- 先頭 1 行目は `# YYYY-MM-DD`
- 2 行目は空行
- 本文は `memo.trim()` 済み文字列
- 本文が空文字なら `_No memo provided_`
- 末尾に改行 1 つが入る

mobile import を行うと、同じログ内に次のセクションが追加または更新されます。

```md
## Mobile notes

<imported markdown body>
```

## ログ生成先

- デフォルト: `process.cwd()/logs/YYYY-MM-DD.md`
- `--output-dir PATH` 指定時: `resolve(PATH)/logs/YYYY-MM-DD.md`

## タイムゾーン処理

- タイムゾーン定数は `Asia/Tokyo`
- 日付自動決定は `Intl.DateTimeFormat(..., { timeZone: "Asia/Tokyo" })` を使用
- そのため、実行環境のローカルタイムゾーンに依存せず JST 日付でログ日付が決まります

## append仕様

same-day append は実装済みです。

- 同日のログファイルが存在しない場合は、新しい日次ログを作成します
- 同日の既存ログがある場合は、既存内容を保持したまま新しいメモを追記します
- 追記するメモには `## Entry YYYY-MM-DD HH:mm:ss JST` 形式の見出しを付けます
- 1 日 1 ファイルの構成を維持しながら、同日に複数回メモを残せます

## mirror JSON仕様

明示的な `--sync-mirrors` で `mirror-logs/YYYY-MM-DD.json` を生成する。schemaVersion=1、date、Markdown全文content、UTF-8本文のsourceSha256を持つ。正本はlogsのMarkdownで、mirrorの読取り時は日付集合と本文ハッシュを正本と照合する。古い・欠けた・不正なmirrorは拒否する。`--output-dir` の配下に生成し、元ログは変更しない。

## exercise analyzer仕様

現行コードベースでは未実装です。

確認結果:

- exercise 判定処理なし
- analyzer モジュールなし
- exercise に関する CLI オプションなし
- exercise に関するテストなし

そのため、以下はすべて不明です。

- exercise 判定条件
- negation 処理
- cancellation 処理
- mixed ケースの扱い

## sauna analyzer仕様

現行コードベースでは未実装です。

確認結果:

- sauna 判定処理なし
- analyzer モジュールなし
- sauna に関する CLI オプションなし
- sauna に関するテストなし

そのため、以下はすべて不明です。

- sauna 判定条件
- negation 処理
- cancellation 処理
- mixed ケースの扱い

## advice生成仕様

- 直近3件の日次ログ（3件未満なら存在する分）を古い日付から順に読み込みます
- 通常の `--advice` はAIを使わず、ログ内容と振り返り質問を stdout に表示します
- `--advice --advice-provider ollama` はローカルOllamaで助言を生成し、JSONを stdout に表示します
- 接続先は `http://127.0.0.1:11434/api/chat`、モデルは `qwen3.5:9b` です。Ollamaの起動とモデルの取得が必要です
- 元ログは変更せず、生成した助言のファイル保存は行いません
- ログが存在しない場合は `No logs found for advice` エラーになります

Ollama応答はJSONの構造・型と日付の整合性を検証します。`recordedStatements` / `selfEvaluations` の各 `date` は入力ログに存在する必要があり、同日付の複数記述と空配列を許可します。`repeatedPatterns` の各 `evidenceDates` は入力ログに存在する重複のない2日以上が必要で、パターンの空配列は許可します。記述内容そのものがログに裏付けられているかは自動検証しません。品質・再現性の検証は今後の課題です。

## mirror advice仕様

現行コードベースでは未実装です。

- `--mirror-advice` オプションなし
- mirror advice ロジックなし
- mirror advice 用テストなし

## CLIエントリ仕様

- メイン実装は `src/index.ts`
- ビルド成果物は `dist/index.js`
- `package.json` の `bin.mental-auto` は `./dist/index.js`
- 直接実行判定は `import.meta.url === pathToFileURL(process.argv[1]).href`

## build / test仕様

### `npm run build`

- TypeScript を `dist/` にコンパイルします
- `rootDir` は `src`
- `outDir` は `dist`
- 現行コードベースでビルド成功を確認

### `npm test`

- `vitest run` を使う最小構成です
- Vitest 設定ファイルはなく、デフォルト設定で実行されています
- 2026-10-18 の確認では 2 ファイル 121 テストが成功

## テスト構成

`test/index.test.ts` では、主に以下をテストしています。

- JST 基準の日付・週の計算
- 日次ログの Markdown 生成
- 空メモ時の `_No memo provided_`
- same-day append の追記処理
- `--date`、`--memo`、`--output-dir` の CLI 処理
- `--help` の表示内容
- mobile inbox の取り込み
- `--dry-run` の処理
- invalid mobile inbox filename の拒否
- 月次サマリーの生成
- 週次サマリーの生成
- `--stats` によるログ統計の集計
- 現在の連続記録日数と最長連続記録日数
- 最新ログ・最古ログと最新ログからの経過日数
- 平均エントリ数、1日の最大エントリ数、最も活動的な日
- 今月・先月のログ日数や月ごとの記録傾向
- `--advice` で直近3件を古い日付順に読み込み、振り返り質問を表示すること
- Ollamaへの入力・JSON応答の構造・型・日付検証と接続エラーの処理
- 任意マスクの適用・未適用、元ログと書式の保持、引数の依存・競合検証
- `--advice` でログが存在しない場合にエラーになること

`test/doctor.test.ts` では、`npm run doctor` に関するローカル実行状態の点検処理をテストしています。

## 回帰テスト対象

現行テストで回帰を検知できる主な範囲:

- JST 日付・週の計算
- ログ Markdown 形式
- 空メモ時の表示
- same-day append の追記処理
- ヘルプ出力の基本文言
- カスタム出力先への書き込み
- `--memo` 優先仕様
- 不正な `--date` の拒否
- mobile import の正常系
- mobile import の dry-run
- invalid mobile inbox filename の拒否
- 月次サマリーの生成
- 週次サマリーの生成
- `--stats` の各種集計
- `--advice` の直近3件の読み込みとOllama連携、任意マスク
- `--advice` でログが存在しない場合にエラーになること

現行テストで未カバー、または今後追加確認できる範囲:

- 直接実行時の標準出力文言
- `--output-dir` 不正値時の挙動
- `--date` / `--memo` / `--output-dir` の値欠落エラー
- 未知オプションエラー
- README 記載コマンドとの整合


## 今後拡張しやすいポイント

- `parseArgs` を独立モジュール化するとオプション追加に強くなる
- ログ生成、ファイル保存、CLI 表示を分離すると機能追加しやすい
- `mirror` 機能や、今後拡張する `stats` / `advice` の処理を別モジュールへ分離しやすい構成にすると保守しやすい
- 出力を Markdown 以外にも広げるならデータモデル層が必要
- analyzer 系を実装するなら専用ユニットテスト群を `test/analyzers/` などへ分離しやすい

## 現時点の制限事項

- 1 ファイル構成で責務が集中している
- 助言生成のJSONは stdout 出力のみで、ファイル保存は行わない
- mirror 機能なし
- AI助言の構造・型・日付は検証するが、内容の根拠は自動検証しない
- `--sanitize-advice` は任意の限定的マスクで、完全な匿名化ではない
- interactive モードなし
- exercise / sauna 判定なし
- README は現行 CLI オプションと未実装境界を説明している

## セキュリティ上の注意

- ログ本文はそのまま Markdown として保存されるため、個人情報や機微情報が平文で残る
- `logs/` 配下に実データがあり、現在の Git 管理状況では一部ログが追跡済み
- `dist/` も `.gitignore` 対象なのに追跡済みで、生成物差分が残りやすい
- 出力先に任意パスを指定できるため、誤って共有フォルダへ保存しない運用が必要

## 運用上の注意

- 同じ日付で再実行した場合は、既存ログを保持したまま新しいメモを追記する

## READMEと実装の整合

- README は現行の主要 CLI オプションと使用例を説明している
- same-day append の追記仕様を説明している
- `--stats` は実装済み機能として説明している
- `--advice` の直近3件と振り返り質問の表示、Ollamaによる助言生成を説明している
- `--sanitize-advice` の任意マスクとその限界を説明している
- `--sync-mirrors`、`--mirror-stats`、`--mirror-advice` は実装済み。Markdown正本と派生JSONの整合性を検証する

## 変更理由

- 実装と README のズレを減らし、現行コードで実際に使える機能だけを文書化するため
- 未実装機能を明示し、今後の改修時に「何がある前提か」を誤認しないようにするため

比較用の `--focus-selection` は `--select-modifiers` と併用し、全候補を保持した文の切り出し・固定ID・原文位置への復元を行う。既知ケースの意味退行があり既定には採用しない。注釈packetの位置・申告の検証は `npm run validate:annotations -- INPUTS.json REVIEW.json`、独立性と意味の境界は [注釈手順](annotation-guide.md) と [評価契約](semantic-evaluation.md) を参照。
