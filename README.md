# mental-auto

mental-auto is a CLI that helps you capture daily notes and reflect on them.
It saves daily logs locally as Markdown files using Japan Standard Time (JST) dates.
Weekly and monthly summaries, along with log statistics, are available.
Local AI advice through Ollama is optional.

mental-auto は、日々の短いメモを JST（日本標準時）基準の日付ごとの Markdown ファイルとしてローカルに蓄積する CLI ツールです。

将来的には、AI の知識・視点を活用しながら、記録を振り返り、感情と向き合い、その経験から学び、自分自身で受け止め方を選べるようになることを目指したプロジェクトです。

> **現在の開発状況**
>
> 現在は、日次ログを安全かつ継続的に蓄積する基盤の構築を中心に開発しています。`--advice --advice-provider ollama` で、OllamaによるローカルAIの振り返り生成を利用できます。`--sync-mirrors` で派生JSONを生成し、`--mirror-stats` / `--mirror-advice` で読み取れます。Markdownが正本です。

## 目次

- こんな人向け
- できること
- Quick Start
- 機能の境界
- 最短運用
- CLI コマンド一覧
- CLI オプション仕様
- ログ仕様
- same-day append 仕様
- `--stats` / `--advice` など
- 典型的なエラー
- リポジトリの見方

## こんな人向け

- 日々の出来事や感情を記録し、感情との向き合い方を身につけたい人
- 日々の短いメモを、サービスに依存せずローカルに残したい人
- メンタル、睡眠、行動、読書などの日々の記録を日付単位の Markdown に残したい人
- 外出先で書いた Markdown メモを、あとで日次ログに集約したい人

## できること

- 今日の出来事を1コマンドで記録できる
- 過去の日付の出来事も記録できる
- 外出先のメモをあとから取り込める
- 共有前に個人情報を簡単にマスクできる
- 指定した月の日次ログを1つの月次サマリーにまとめられる
- `--advice` で直近3件のログ内容を確認できる

## Quick Start

前提:

- 開発・テストには Node.js 22系の22.12.0以上を推奨（CIと同じ系列）
- Vitest 5.1.1の対応範囲は `^22.12.0 || ^24.0.0 || >=26.0.0`。Node.js 23系・25系は対応範囲外
- npm

```bash
git clone https://github.com/0bmbm005-eng/mental-auto.git
cd mental-auto
npm install
npm run build
node dist/index.js "今日は少し疲れた"
```

実行すると、その日の JST 日付に対応する `logs/YYYY-MM-DD.md` が作成され、渡したメモが保存されます。

初回確認:

```bash
cat logs/$(TZ=Asia/Tokyo date +%F).md
```

動作を詳しく確認する場合:

```bash
npm test
npm run doctor
```

ビルド済み CLI の保存・同日追記・`--output-dir` を一時ディレクトリで確認する場合:

```bash
npm run build
npm run test:smoke
```

CI でもビルド後に実行します。`--date` を指定せず JST 当日の日付・見出し・本文と同日追記を検証し、一時ディレクトリは成功・失敗時とも削除します。外部通信や Ollama は不要です。

## 機能の境界

mirrorは明示的な同期で更新する派生データです。外部サービスへの同期ではありません。
AIの意味分類・網羅性・未知入力全般の精度は保証しません。原文引用を検証する経路は `--grounded-advice` を使います。

## 最短運用

当日分を保存:

```bash
node dist/index.js "今日は少し疲れた"
```

日付を指定して保存:

```bash
node dist/index.js --date 2026-03-26 "今日は少し疲れた"
```

出力先を切り替えて保存:

```bash
node dist/index.js --date 2026-03-26 --output-dir ./tmp "今日は少し疲れた"
```

`--memo` を使って 1 引数で本文を渡す:

```bash
node dist/index.js --memo "今日は気分が重い"
```

共有前にテキストを安全化:

```bash
node dist/index.js --safe-share "contact me at foo@example.com path=/Users/example/projects/mental-auto/logs/2026-03-26.md"
```
直近3件のログを表示:

```bash
node dist/index.js --advice
```

既存ログを共有前に安全化:

```bash
node dist/index.js --safe-share logs/2026-03-26.md
```

ヘルプ表示:

```bash
node dist/index.js --help
```

月次サマリーを作成:

```bash
npm start -- --monthly-summary
npm start -- --monthly-summary 2026-07
```

`--monthly-summary` は、指定月の `logs/YYYY-MM-DD.md` を日付順に読み込み、
`monthly-summary/YYYY-MM.md` を生成します。月を省略した場合は JST 基準の現在月を使います。
既存のサマリーは上書きされ、`monthly-summary/` がない場合は自動作成されます。
対象月にログがない場合も、空月用のサマリーを生成します。元の日次ログは変更しません。

週次サマリーを作成:

```bash
npm start -- --weekly-summary
npm start -- --weekly-summary 2026-W13
```

`--weekly-summary` は、指定週（ISO 8601 の `YYYY-Www`、月曜始まり）の
`logs/YYYY-MM-DD.md` を日付順に読み込み、`weekly-summary/YYYY-Www.md` を生成します。
週を省略した場合は JST 基準の現在週を使います。既存のサマリーは上書きされ、
`weekly-summary/` がない場合は自動作成されます。対象週にログがない場合も、
空週用のサマリーを生成します。元の日次ログは変更しません。

## CLI コマンド一覧

### npm scripts

```bash
npm install
npm run build
npm run doctor
npm test
npm run dev -- "今日は少し疲れた"
npm start -- --date 2026-03-26 "今日は少し疲れた"
```

意味:

- `npm install`: 依存関係を入れる
- `npm run build`: `src/index.ts` を `dist/index.js` にビルドする
- `npm run doctor`: ローカル実行状態の基本点検を行う
- `npm test`: Vitest を実行する
- `npm run dev -- ...`: `tsx` で TypeScript を直接実行する
- `npm start -- ...`: ビルド済み CLI を起動する

### `npm run doctor`

ローカル運用前提の簡易診断コマンドです。最低限、次を確認します。

- Node.js version
- `package.json` の存在
- `dist/` の存在
- `logs/` の存在
- `tsconfig.json` の存在
- build 済みか
- `logs/` 配下に書き込めるか

表示例:

```text
mental-auto doctor

[OK] Node.js version: v24.1.0 (recommended: 20+)
[OK] package.json: /path/to/mental-auto/package.json
[OK] dist/: /path/to/mental-auto/dist
[OK] logs/: /path/to/mental-auto/logs
[OK] tsconfig.json: /path/to/mental-auto/tsconfig.json
[OK] Build status: /path/to/mental-auto/dist/index.js is present
[OK] Write permission: write probe succeeded in /path/to/mental-auto/logs
```

補足:

- `ERROR` が 1 件でもあると終了コードは `1` です
- `WARN` は注意喚起で、終了コードは `0` のままです
- write 権限確認では一時ファイルを作ってすぐ削除します

### 実行形式

```bash
node dist/index.js "今日は少し疲れた"
npx tsx src/index.ts "今日は少し疲れた"
```

`package.json` の `bin` には `mental-auto` が定義されていますが、このリポジトリは `private: true` です。現状は clone して使う前提です。

## CLI オプション仕様

### `--import-mobile FILE_OR_DIR`

- ファイルまたはディレクトリを指定して mobile-inbox の Markdown を取り込みます
- サブディレクトリも再帰的に読みます。`archive/`、隠しディレクトリ、シンボリックリンクは辿りません
- archive先は各元ファイルの親の `archive/` です
- 空白だけのMarkdownが一つでもあれば、取り込み開始前に全体をエラーにします
- メモ間は空行で区切ります。追加の見出しや区切り線は挿入しません
- `logs/YYYY-MM-DD.md` の `## Mobile notes` へ追記します
- `--dry-run` と組み合わせると予定のみ表示します

例:

```bash
node dist/index.js --import-mobile mobile-inbox
node dist/index.js --import-mobile mobile-inbox --dry-run
```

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
ログ・履歴の保存予定は `logs/.mobile-import-pending.json` に先に保存します。中断後は次の取り込みで保存予定を完了し、二重追記を防ぎます。中断後にログや履歴が手編集されていれば上書きせずエラーにします。プロセス中断からの回復であり、停電時の永続性は保証しません。

通常メモとモバイル取り込みは、同じ出力先の `logs/.log-write.lock` を共有します。他の書き手は最大5秒待ち、保持者が同じホストで停止したと確認できる場合は自動回復します。旧 `.mobile-import.lock` の停止済みPIDも移行時に回復します。所有者不明・他ホスト・回復処理自体の中断は、安全のため自動削除せずエラーにします。pendingファイルは削除しないでください。保存は既存権限を保つ原子的置換とファイル・親ディレクトリの同期を使いますが、ファイルシステムや機器の停電耐性全般を保証するものではありません。

`--dry-run` は本文と履歴を読み、追記または重複スキップとarchive先の予定を表示します。
ログ・履歴・archive・元ファイルは変更しません。

### `--date YYYY-MM-DD`

- JST 基準の日付文字列を指定します
- `YYYY-MM-DD` 形式かつ実在日付である必要があります
- 不正値は `mental-auto failed: Invalid value for --date: ...` で失敗します

例:

```bash
node dist/index.js --date 2026-03-26 "記録したいこと"
```

### `--memo TEXT`

- 本文を 1 引数で渡します
- `--memo` を使った場合、通常引数は本文に追加されません

例:

```bash
node dist/index.js --memo "専用メモ"
```

### `--output-dir PATH`

- 出力先ベースディレクトリを切り替えます
- 実際の出力先は `PATH/logs/YYYY-MM-DD.md` です

例:

```bash
node dist/index.js --output-dir ./tmp "退避メモ"
```

### `--help`, `-h`

- ヘルプを表示して終了します
- ファイルは書き込みません

### `--safe-share INPUT`

- 共有前の最低限マスクと整形を行い、stdout に出します
- `INPUT` が既存ファイルならその内容を読みます
- 既存ファイルでなければ、そのまま文字列として扱います
- 外部通信は行いません

最低限行うこと:

- メールアドレス mask
- API key らしき文字列 mask
- ローカルパス mask
- 長すぎる行の省略
- 不要空白整理

例:

```bash
node dist/index.js --safe-share "mail=user@example.com token=sk-1234567890abcdef1234567890 path=/Users/example/projects/mental-auto/logs/2026-03-26.md"
node dist/index.js --safe-share logs/2026-03-26.md
```

### `--monthly-summary [YYYY-MM]`

- 指定月の `logs/YYYY-MM-DD.md` を日付の昇順でまとめます
- 出力先は `monthly-summary/YYYY-MM.md` です
- 月を省略すると JST 基準の現在月を使います
- 既存の月次サマリーは上書きします
- 対象月にログがなくても正常終了し、空月用のファイルを生成します

例:

```bash
npm start -- --monthly-summary
npm start -- --monthly-summary 2026-07
```

### `--weekly-summary [YYYY-Www]`

- 指定週の `logs/YYYY-MM-DD.md` を日付の昇順でまとめます
- 出力先は `weekly-summary/YYYY-Www.md` です
- 週を省略すると JST 基準の現在週（ISO 8601、月曜始まり）を使います
- 既存の週次サマリーは上書きします
- 対象週にログがなくても正常終了し、空週用のファイルを生成します

例:

```bash
npm start -- --weekly-summary
npm start -- --weekly-summary 2026-W13
```

補足:

- 過剰な匿名化はしません
- 共有向け整形なので、元ファイルは変更しません
- 出力先は常に stdout です

## ログ仕様

### `logs/`

- 実装済み
- デフォルト出力先
- 1 日 1 ファイル
- パス形式: `logs/YYYY-MM-DD.md`

出力例:

```md
# 2026-03-26

今日は少し疲れた
```

空本文のとき:

```md
# 2026-03-26

_No memo provided_
```

### `mirror-logs/`

Markdownの派生JSONです。正本は `logs/` に置き、保存時の自動同期は行いません。
`--sync-mirrors` は `mirror-logs/YYYY-MM-DD.json` を更新します。各ファイルは `schemaVersion: 1`、`date`、Markdown全文の `content`、UTF-8本文のSHA-256である `sourceSha256` を持ちます。
同期時に正本から消えた日付の派生JSONも除きます。手編集したmirrorは正本へ逆反映しません。
読み取り時は正本との一致と日付集合を確認し、不正・古い・不足したmirrorはエラーにします。

```bash
node dist/index.js --sync-mirrors
node dist/index.js --mirror-stats
node dist/index.js --mirror-advice
node dist/index.js --mirror-advice --advice-provider ollama --grounded-advice
```

全コマンドで `--output-dir ./tmp` を使えます。同期は元Markdownを書き換えません。

## same-day append 仕様

同じ日付のログがすでに存在する場合、新しいメモは既存ファイルの末尾に追記されます。

- 同じ日付で再実行しても既存 `logs/YYYY-MM-DD.md` は上書きしません
- 既存内容を保持したまま、新しいエントリを末尾に追加します
- 追記エントリには `## Entry YYYY-MM-DD HH:mm:ss JST` 形式のタイムスタンプ見出しが付きます
- `--date YYYY-MM-DD` を指定した場合も、その日付のファイルに同じルールで追記します

例:

```bash
node dist/index.js "朝のメモ"
node dist/index.js "夜のメモ"
```

出力例:

```md
# 2026-03-26

朝のメモ

## Entry 2026-03-26 21:15:30 JST

夜のメモ
```
## `--advice`

`--advice` は既定で直近3件の日次ログを読み込み、古い日付から順に表示します。`--advice-days N`（1〜30の整数、`--advice` / `--mirror-advice` で利用可）を指定すると、直近N件へ件数を変えられます。`--advice-output FILE` を追加すると、表示内容を新規ファイル（権限0600、上書き不可・親ディレクトリ事前必須）へ保存できます（`--preview-advice` とは併用不可）。
ログの後には、変化、繰り返している感情やパターン、次の小さな行動を振り返るための質問を表示します。

```bash
node dist/index.js --advice
node dist/index.js --advice --advice-days 1
node dist/index.js --advice --advice-days 1 --advice-output advice.txt
```

### Ollamaで振り返りを生成する

`--advice-provider ollama` を追加すると、直近3件のログをローカルのOllamaに渡して、AIによる振り返りを生成します。

前提:

- Ollamaが起動していること
- モデル `qwen3.5:9b` が取得済みであること

```bash
node dist/index.js --advice --advice-provider ollama
```

接続先は `http://127.0.0.1:11434/api/chat`、通常の助言モデルは `qwen3.5:9b` です。
この設定では、ログを端末内のOllamaへ送信します。

`--grounded-advice` の日次抽出には、別途ローカルの `qwen3:14b-q4_K_M` が必要です。バッチサイズは512です。通常の助言と同時には実行しません。マスク済みの読書再確認は原文の匿名化を目的としません。

```bash
ollama list
node dist/index.js --advice --advice-provider ollama --grounded-advice
ollama ps
```

既定の出力は JSON v2（`--advice-format json`）です。引用と要確認事項（未引用箇所・位置不明引用の抜粋を日別最大10件まで含む）を端末で読むには次を実行します。どちらの形式でも終了コードは通常 0、要確認 2、処理エラー 1 です。

```bash
node dist/index.js --advice --advice-provider ollama --grounded-advice --advice-format text
```

実行後に `ollama ps` で対象モデルが100% GPUか確認してください。GPU配置は端末の空きメモリとOllamaの設定に依存します。

送信前に限定的なマスクを適用する場合:

```bash
node dist/index.js --advice --advice-provider ollama --sanitize-advice
node dist/index.js --advice --advice-provider ollama --sanitize-advice --output-dir ./tmp
```

`--sanitize-advice` は、送信するログ本文のコピーにだけ、既存のメールアドレス・APIキーらしき文字列・ローカルパスのマスクを適用します。長文の省略、空白整理、改行変換は行わず、日付・順序・元ログを保持します。未指定時は本文を加工しません。

AI入力の `sanitized: true` は、この限定的なマスク処理の適用済みを意味します。人名・会社名・住所・電話番号などを含む完全な匿名化ではなく、すべての秘密情報を検出するものでもありません。パスなどの一致範囲が周辺の記述を巻き込む場合もあります。

`--sanitize-advice` と後述の `--preview-advice` は、どちらも `--advice --advice-provider ollama` が必須です。`--output-dir` と併用できますが、`--safe-share`、`--stats`、`--monthly-summary`、`--weekly-summary`、`--import-mobile`、`--dry-run`、本文引数、`--memo`、`--date` との併用はエラーになります。`--help` / `-h` は表示できます。既存の `--safe-share` は別経路で、従来どおり整形と長文省略も行います。

日付別のOllama抽出リクエスト・応答処理と、根拠の引用・構造を検証する内部処理は実装済みで、`--grounded-advice` から利用できます。通常のJSON v1の応答には引用検証を適用しません。以下は導入時の評価経緯です。[日次抽出の実生成検証](docs/daily-extraction-results-2026-11-02.md)では36件が構造・引用検証に合格しましたが、分類混在・情報の脱落・希望の行動化が見つかりました。[修正後の再評価](docs/daily-extraction-recheck-2026-11-02.md)では固定入力のA・Bに改善が見られましたが、Dの希望の行動化が残り、新たな誤分割も発生しました。その後の[分類・引用単位整理後の63試行](docs/daily-extraction-scope-eval-2026-11-02.md)でもDの問題が残り、追加9入力にも範囲・分類の問題が見つかりました。追加入力は設計時に参照済みで、未知入力への有効性は未確認です。[14Bとの比較](docs/daily-extraction-qwen3-14b-comparison-2026-11-02.md)では引用範囲の改善と新たな誤分類があり、14Bは採用未確定の比較候補です。当時はCLI未接続でした。現在の接続と追加評価は [解決記録](docs/resolution-2026-11-29.md) を参照してください。詳細は [設計文書](docs/design.md#cli接続運用整備2026-11-29)を参照してください。

内部の日次抽出の判断順変更だけでは、[今回の14B評価](docs/daily-extraction-decision-order-14b-results-2026-11-03.md)で改善なしでした。[3例追加後の評価](docs/daily-extraction-few-shot-results-2026-11-03.md)では既存31入力が全件・全3回合格し、新12入力は9入力が全3回合格、3入力に問題が残りました。内容は暫定評価で、未知入力全般への有効性は未確認です。14B＋3例は日次抽出の開発用の暫定候補で、採用未確定です。当時のCLI未接続という記述は履歴です。現在は日次抽出をJSON v2へ接続済みで、既存助言モデル・既定モデル（qwen3.5:9b）は変更していません。

生成結果はJSON形式で標準出力（stdout）に表示します。主な出力項目は次のとおりです。

- `recordedStatements`: ログに明記された内容を、日付（`date`）と記述（`statement`）の組で示す配列です。
- `selfEvaluations`: 本人がログに明記した自己評価を、日付（`date`）と記述（`statement`）の組で示す配列です。
- `repeatedPatterns`: 複数の日付で確認できる繰り返しパターンを、要約（`summary`）と根拠のある日付（`evidenceDates`）で示す配列です。
- `ruminationNotice`: 反芻についての注意を示す文章です。モデルには、反芻を診断・断定せず、追加の反省・分析・作業継続を促さないよう指示しています。
- `nextAction`: 休息や注意の切り替えを含む小さな行動の中から、次の行動を1つ提案する文章です。

モデルには、ログに明記された内容と推測・解釈を区別し、推測を記録された事実として扱わないよう指示しています。`recordedStatements`、`selfEvaluations`、`repeatedPatterns` は、根拠がない場合は空配列にするよう指示しています。CLIはJSONの構造・型に加え、`recordedStatements` と `selfEvaluations` の各 `date` が入力ログに存在することを検証します。同じ日付の複数記述と空配列は許可します。`repeatedPatterns` の各 `evidenceDates` は、入力ログに存在する重複のない2日以上である必要があります（`repeatedPatterns` 自体は空配列を許可）。不整合は例外として処理し、入力・出力オブジェクトは変更しません。これは日付の整合性の検証であり、記述内容そのものがログに裏付けられているかは自動検証しません。

自己評価は、本人による自分の能力・性質・行動などへの評価と定義します。他者の気持ちの推測は `selfEvaluations` から除外し、推測表現を保って `recordedStatements` に残すよう指示しています。例えば「嫌われた気がする」は他者の気持ちの推測、「自分は会話が下手だと思った」は自己評価です。`recordedStatements` と `selfEvaluations` の両配列への同じ記述の重複自体は禁止しません。

`repeatedPatterns` では記載された行動・希望・目的を区別し、要約を列挙した各根拠日の本文で裏付けられる共通内容に限定するよう指示しています。単日の希望・目的を他日の実施済み行動や複数日の傾向へ広げません。根拠のある繰り返しは拾い、共通内容を確保できない場合は空配列にするよう指示しています。

要約候補を対象・行動・希望／目的・程度／頻度／継続に分け、各根拠日の本文と照合する手順を追加しています。裏付けのない要素を削るか根拠日を絞り、回数・時間から深さや目的を補わず、希望を実施済み行動に変えません。修正後の要約全体が残した全根拠日に成立し、重複のない2日以上の場合だけ出力し、成立しない候補を除外しても別の根拠ある繰り返しは保持するよう指示しています。

これらはモデルへの指示であり、分類・要約の意味をCLIが自動検証するものではありません。指示文の包含テストやモック応答は、生成品質の改善を実証しません。Aの分類定義とDの一般化制限を明文化した後の[2026-10-30再検証](docs/advice-quality-results-2026-10-30.md)では、固定条件でAは3/3期待どおり、Dは3/3未解決でした（Codexによる暫定評価）。要素別・根拠日別の照合手順を追加した後の[2026-10-31再検証](docs/advice-quality-results-2026-10-31.md)では、A・B・Cは各3/3維持、Dは3/3未解決、構造・日付検証はそれぞれ12/12合格でした。意味・品質判定はCodexによる暫定評価です。同一ケース内の3応答はバイト一致しており、多様な出力での再現性や一般的な品質改善を確認したものではありません。照合手順の追加は実装済みですが、Dの生成品質の改善は実証できていません。

接続に失敗した場合は、次のメッセージを標準エラーに表示し、終了コード `1` で終了します。

```text
mental-auto failed: Ollamaに接続できませんでした。Ollamaが起動しているか、接続先 http://127.0.0.1:11434/api/chat が正しいか確認してください。
```

`--advice-provider` を省略した場合は、AIを使わずログと振り返り質問を表示します。
`--advice-provider ollama` は `--advice` と一緒に指定する必要があります。

ログが存在しない場合は `No logs found for advice` で失敗します。

### `--preview-advice` で送信予定のJSONを確認する

`--advice --advice-provider ollama` に追加すると、通常実行と同じ直近3件のログを古い日付から読み込み、送信予定のリクエスト本文全体をJSONで表示して終了します。Ollamaへ通信せず、Ollamaの起動やモデルの取得も不要です。元ログやディレクトリは変更しません。

```bash
# マスクなしで確認
node dist/index.js --advice --advice-provider ollama --preview-advice

# 限定的なマスクを適用して確認
node dist/index.js --advice --advice-provider ollama --sanitize-advice --preview-advice

# ./tmp/logs を読み取って確認
node dist/index.js --advice --advice-provider ollama --sanitize-advice --preview-advice --output-dir ./tmp
```

正常時は説明文を混ぜず、2スペースで整形したJSONのみをstdoutへ出力します。JSONにはモデル名、`messages`、生成設定、出力JSON Schemaを含みます。`messages` 内の `role: "user"` の `content` は、ログや振り返り質問などを含むAI入力をJSON化した文字列です。外側のJSONを解析した後、この文字列もJSONとして解析できます。

`--sanitize-advice` は自動適用されません。指定時のマスク対象と限界は上記のとおりで、完全な匿名化ではありません。プレビュー出力には個人情報や秘密情報が含まれる可能性があるため、ターミナルの記録、コピーした内容、リダイレクト先ファイルの取り扱いに注意してください。

プレビュー後に `--preview-advice` を外して通常実行すると、ログを再読み込みします。その間にログが追加・編集・削除されると、選ばれるログや送信内容が変わる可能性があります。確認したJSONを保存してそのまま送信する機能ではありません。

## `--stats`

`--stats` と `--advice` は、`logs/` 直下の `YYYY-MM-DD.md` 形式かつ実在する日付の通常ファイルだけを対象にします。その他の Markdown、不正な日付、異なる拡張子、ディレクトリは無視します。

`--stats` は保存されているログを集計し、記録状況や月ごとの傾向を表示します。

例:

```bash
node dist/index.js --stats
```

## `--mirror-stats` / `--mirror-advice`

実装済みです。まずMarkdown正本から派生JSONを同期し、検証済みmirrorを読み取ります。正本を変更した後は再同期してください。古い・不足したmirrorはエラーになります。

```bash
node dist/index.js --sync-mirrors
node dist/index.js --mirror-stats
node dist/index.js --mirror-advice
```

以下は日次抽出の過去評価です。
提出済み行動の誤分類については、内部抽出指示を最小修正して[対象1入力と関連3入力に絞った比較](docs/daily-extraction-completed-action-results-2026-11-05.md)を行っています。これは現在のCLI助言の変更や、他の混在文の改善確認ではありません。

日別抽出の内部プロンプトには、観察と推測を分け、推測の時点を残す例も追加しています。[固定11入力・66試行の比較](docs/daily-extraction-greenhouse-results-2026-11-09.md)を参照してください。

温室の例に続けて、観察と実行済み行動を分け、行動の時点を残す作業台の例も追加しています。[固定3入力の候補評価と固定11入力の回帰確認](docs/daily-extraction-workbench-results-2026-11-11.md)を参照してください。

## 典型的なエラー
代表的なエラーの例です。

### 不正な日付

```bash
node dist/index.js --date 2026-13-01
```

### 未知オプション

```bash
node dist/index.js --mirror-stats
```

### 値不足

```bash
node dist/index.js --date
node dist/index.js --memo
node dist/index.js --output-dir
```


## リポジトリの見方

- [src/index.ts](src/index.ts): CLI 本体
- [test/index.test.ts](test/index.test.ts): 振る舞いの最小テスト
- [docs/mental-auto-spec.md](docs/mental-auto-spec.md): 実装準拠の仕様メモ
- [docs/mental-auto-user-guide.md](docs/mental-auto-user-guide.md): 利用者向け補足
- [docs/design.md](docs/design.md): 設計意図と未実装境界
- [docs/tasks.md](docs/tasks.md): 今後の TODO
- [今回の対応と残る品質課題](docs/resolution-2026-11-29.md): 11項目の実装・評価・未解決範囲
- [追加修正と実モデル再検証](docs/evidence/remaining-quality-2026-11-29/REPORT.md): 現在の候補生成・統合修正、採用しなかった分類指示、残る不一致
- [意味品質への追加対応](docs/evidence/semantic-boundaries-2026-11-29/REPORT.md): 採用した分類対照例、既定に採用しなかった切り出し方式、直接注釈の準備
- [AGENTS.md](AGENTS.md): 将来の作業者向けガイド

## 開発時の生成ファイル確認

開発用の clone ごとに、依存導入後、一度だけコミット前チェックを有効にします（Node.js 22、Git、npm が必要）。

```bash
npm ci
npm run hooks:install
```

既に独自の `core.hooksPath` を設定している場合は、この設定を上書きせず、既存の pre-commit から `node scripts/check-generated.mjs` を呼び出してください。

フックはステージ済みの空白エラーを検査し、ステージ済みソースを一時ディレクトリでコンパイルして、Git管理対象の `dist/` と照合します。作業ツリーの変更や自動ステージは行いません。未ステージの修正ではコミット内容の不一致を解消できません。

不一致の場合は次を実行し、対応するソースと生成ファイルを一緒にステージして再試行します。

```bash
npm run build
git diff -- dist/index.js
git add src/index.ts dist/index.js
npm run check:generated
```

他のソースを変更した場合は、そのファイルもステージしてください。手動確認の `npm run check:generated` もステージ済み内容を検査します。新規 clone やフックを無効化した環境では自動実行されないため、CI の生成差分検査も継続します。

### repeatedPatterns の試験モード

明示的に有効にする場合は、PATH 上の `python3` と、その Python に
インストールされた Janome 0.5.0 が必要です。仮想環境を使う例:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install 'Janome==0.5.0'
npm run build
node dist/index.js --advice --advice-provider ollama --experimental-repeated-patterns
```

直近最大3件の日次ログを日ごとにOllamaへ追加送信し、`repeatedPatterns` だけを
置き換えます。他の項目は通常の助言生成結果を使います。通常モードには
PythonもJanomeも不要です。`--sanitize-advice` は追加送信にも適用されます。
`--preview-advice` との併用はできません。

試験モードでは、同じ動作で別日に現れた異なる対象の組を、Ollamaへ追加送信します。
送信前に原文から対象の修飾語を補正し、「同じ対象」と判定された組を追加します。
対象の組ごとにリクエストが増えるため、所要時間も増えます。
追加照合の通信失敗・不正応答・判定保留の場合はその組を追加せず、他の結果を返します。

対象引用に動詞が混ざった場合、抽出された動作と一致する「を＋動詞＋て／で」の末尾も補正します。複数動詞や別の接続表現への一般的な対応ではありません。

日別抽出では対象の名詞句と動作の組を保持するよう指示します。生成された対象引用が空・原文に不一致、または動作が空の場合はエラーで停止し、不完全な抽出を空配列として返しません。これは対象範囲や意味の正しさを保証する検証ではありません。

「水をやる」のように格助詞を含む複合動作の要約は、助詞を推測して連結せず「鉢：水をやる」の形式で表示します。

日別抽出では本文全体の述語を順に確認し、一つの述語に複数対象が列挙されていれば対象ごとの組を返すよう指示します。同名の対象の場所・種類も保持し、題名や固有名の「と」は機械的に分割しません。これらは抽出指示であり、未知の文章の取りこぼしゼロを保証する検証ではありません。

試験モードでは、抽出された動詞の辞書形と単純な過去形をJanomeでそろえて照合します。
否定や複数動詞など、この補正で扱わない表現は抽出時の表記を保持します。

日別抽出のsystem指示では、否定・未実施の行動を除外し、実行済み行動だけを返すよう求めます。
モデルによる除外の正しさをコードで保証するものではありません。
連続した複数の行動に文末の希望・意図・予定がかかる場合は、文全体で未実施の範囲を確認するよう指示します。別文で完了が明記された行動は保持し、「予定表」のような対象名だけでは除外しません。限定評価と生の応答は[2026-11-30の追加検証](docs/evidence/repeated-scope-followup-2026-11-30/REPORT.md)を参照してください。
限定したP・N・Mの比較結果は[評価記録](docs/experimental-negation-results-2026-11-19.md)を参照してください。

対象の追加照合前に、既存の完全一致・登録済み同義表現・「の上」の照合を優先します。
その後、異なる引用のうち短い側が長い側の末尾と完全一致する組は、引用から限定情報を
確認できないものとして保守的に判定保留とし、Ollama追加照合と同一対象への統合を見送ります。
原文から対象を補正した後に判定するため、場所が復元されて完全一致した組は保留しません。
「物置の収納ケース／ケース」などを保留しますが、実際には同じ対象でも場所・種類を省略した
表現の繰り返しを見逃す可能性があります。保留にならない組も、同じ対象と確定するわけではありません。

対象の左側補完では、同じTokenizer（Janome 0.5.0）で直前の「の」と連続する名詞・接頭詞を調べます。
対象引用が1回だけ現れる場合に原文の連続範囲を使い、「お手洗いの床」などのひらがなを含む修飾語も保持します。
助詞・記号・空白・改行は越えず、対象引用が複数回現れる場合は補完しません。
[補完処理の限定確認](docs/experimental-modifier-results-2026-11-19.md)は形態素解析と文字列処理の評価で、AI生成品質の評価ではありません。

対象の追加照合は、正順が「同じ対象」の場合だけ逆順も送信し、両方が「同じ対象」の組だけを統合します。
いずれかが別対象・判定保留・通信失敗・不正応答なら統合を見送ります。
正順で一致した対象ペアごとに通信が1回増え、順序による判定の食い違いによって同じ対象の繰り返しを見逃す可能性があります。
食い違いによる見送りは、別の対象と正しく判定できたことを意味しません。

### 開発用の固定候補引用選択

保存済みの8ケース（L・M・花瓶V・I・P・Q・R・S）を個別リクエストとして送る開発用処理です。
通常CLIには未接続です。候補生成や自由抽出は行いません。

```bash
# 通信せず、期待値を含まない送信本文を表示
npx tsx scripts/candidate-selection.ts preview
# 起動済みのローカルOllamaへ直列送信
npx tsx scripts/candidate-selection.ts run 1 http://127.0.0.1:11435/api/chat
# 個別リクエストを2件ずつ送信（各組の完了を待つ）
npx tsx scripts/candidate-selection.ts run 2 http://127.0.0.1:11435/api/chat
```

実行には保存記録と同じ `qwen3.5:9b` が必要です。生成設定はtemperature 0・seed 42・num_predict 512です。
2件並行の内部並列にはサーバー側の並列数2も必要です。このスクリプトはサーバーを起動・設定変更しません。
結果の引用・コードポイント範囲・候補順位・採点と全8件の所要時間をstdoutへ出します。
不合格または通信・応答エラーがあれば終了コード1です。各通信のタイムアウトは120秒、再試行はありません。
このコマンドは1回の動作確認用で、ウォームアップ・3セット比較・内部並列のログ確認は行いません。

### 開発用の位置付き候補選択

位置付き候補IDの対応検証は `src/positional-selection.ts` に実装済みです。`--select-modifiers` のCLI経路で使用します。保存済み応答の再確認は次で実行できます。

```bash
python3 docs/evidence/candidate-pipeline-unseen-2026-11-29/score.py
npm test
```

[新規合成12件の評価と制限](docs/evidence/candidate-pipeline-unseen-2026-11-29/REPORT.md)を参照してください。

## 原文引用を検証する助言

```bash
node dist/index.js --advice --advice-provider ollama --grounded-advice
node dist/index.js --advice --advice-provider ollama --grounded-advice --sanitize-advice
```

直近3日の日次抽出を実行し、引用が送信本文に存在すること・日付・IDを検証してJSON v2を表示します。
`evidence` は `id/date/quote/kind`、記述と自己評価は `evidenceId`、繰り返しは `evidenceIds` で引用へ対応します。
希望・推測などは原文表現のまま残します。繰り返しは複数日に完全一致するaction引用に限定します。希望・予定の表現には後続語の条件を設け、「たい焼きを買った」「予定表を片付けた」「旅行の予定を立てた」を単語の部分一致で除外しません。否定・推測・参照・訂正の文字列による保守的な除外も行います。意味分類や言い換え・同義行動・時間表現の差への対応、網羅性は保証しません。
同じ文でactionとwishに分割された隣接引用は、文末の希望が前半にもかかるか追加確認します。改行や間の語句も原文のまま確認し、共有された希望なら範囲を復元、完了済みが独立して明示される場合は分割を保ちます。引用符を含む範囲・非隣接の曖昧な作用範囲・位置重複・不明判定は保留します。保留した提案は `reviewIssues` に分け、確定出力の `evidence` には含めません。他の日や影響のない引用は処理を続けます。追加確認は同じモデル・接続先で `think: false`、最大512トークン。生成1回の間だけ、同一リクエストの成功判定を最大64件再利用します。`--sanitize-advice` 時は追加送信にも同じマスク済み本文を使います。

`sourceCoverage` は、引用に含まれない原文をコードポイント位置付きで示します。重複して位置を決められない引用も確認対象です。正規の日付・Entry見出し、空メモ時のプレースホルダー行（`_No memo provided_` 単独行）、行頭の箇条書き記号のみの残余（`・`/`•`/`-`/`*`/`+`）、句読点等を除外し、見出しと空メモプレースホルダーだけの日にはモデル送信を行いませんが、文字の包含は意味的な網羅性の証明ではありません。端末（`stderr` が TTY）で実行した場合は、日付・件数・状態のみの進捗を `stderr` へ表示します（非TTYやパイプ実行時は出力しません）。`status: "review-required"` / `reviewRequired: true` は未解決部分がある状態です。終了コードは、要確認が2、通信・応答不正等の `processingErrors` があれば1、要確認なしが0。エラー時も部分結果のJSONを返すため、利用側で終了コードとこれらの欄を確認してください。`reviewed` でも分類の意味的正しさを保証しません。詳細は [追加対応記録](docs/evidence/review-completion-2026-11-29/REPORT.md) を参照してください。
追加の要約生成は行わず、休憩を提案します。`--preview-advice`・`--experimental-repeated-patterns` との併用はエラーです。通常の助言JSON v1は従来どおりです。

## 追加で隠す名前・会社名

```bash
printf '%s\n' '["山田太郎","株式会社例"]' > mask-terms.json
node dist/index.js --safe-share "山田太郎が株式会社例へ連絡した" --mask-terms mask-terms.json
node dist/index.js --advice --advice-provider ollama --sanitize-advice --mask-terms mask-terms.json
```

`--mask-terms FILE` はJSON文字列配列の完全一致を `[masked-term]` に置換します。各語は改行なし1〜500文字、最大1000語。人名・住所・電話番号など必要な表記を指定してください。類似名・異表記は自動検出しません。長い語から同時に照合し、正規表現としては解釈しません。
標準マスクは `電話:` / `携帯:` / `TEL:` / `phone:` に続くハイフン・空白区切り電話番号も扱います。パスは日本語の読点・句点や閉じ括弧で止め、後続文を残します。完全匿名化ではありません。辞書ファイル自体も秘密情報として管理してください。

## 候補生成から選択までの実行

入力は `caseId/source/target` の配列です。`target` は `mentionId/coreQuote/start/end` を持ち、位置はUnicodeコードポイントの半開区間です。期待値・正解候補は入力に含めません。
PythonとJanome 0.5.0が必要です。専用環境を指定できます。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install Janome==0.5.0
export MENTAL_AUTO_PYTHON="$PWD/.venv/bin/python"
node dist/index.js --select-modifiers docs/evidence/candidate-pipeline-unseen-2026-11-29/inputs.json
node dist/index.js --select-modifiers docs/evidence/candidate-pipeline-unseen-2026-11-29/inputs.json --run-selection
```

既定は生成と送信予定の表示だけです。`--run-selection` はローカルOllamaの `qwen3:14b-q4_K_M` に直列送信します。最大100入力・各8候補。送信後は `selected/error/abstain` とリクエスト・応答・復元位置をJSONで返し、失敗時の再送信や補完は行いません。1件でもerrorがあればCLI終了コードは1です。品質・速度の一般保証はありません。通常助言の対象照合への自動適用は行いません。

比較用の `--focus-selection` を指定すると、全候補と対象を含む文の範囲を切り出し、位置をその範囲内の値、IDを固定の名前に変えた `request` を送ります。既定では従来どおり原文全体と元のIDを送ります。切り出し方式は既知ケースで意味範囲の退行があり、既定への採用条件を満たしていません。

切り出し方式では、同じ文・候補なら前後の無関係な文や元のIDが送信内容へ入りません。`bound` は原文全体と元のID・位置、`contextOffset` は切り出し開始位置です。`selection` は元のID・原文位置へ復元した結果です。生応答は切り出し側のIDなので、原文への対応には `selection` を使ってください。全候補は保持しますが、切り出し外の談話を使う意味判定や、同一送信へのモデル出力の完全再現は保証しません。送信なしで比較できます。

```bash
node dist/index.js --select-modifiers docs/evidence/candidate-pipeline-unseen-2026-11-29/inputs.json --focus-selection
```

候補生成はv13です。場所表現・閉じた引用・副詞の後、および「の＋形容詞」から始まり動詞を含む節の境界に加え、「としては」と修飾節を伴う名詞の「も」の後を追加候補にし、元の長い候補も残します。候補が増えることは、意味範囲が確定したことを意味しません。

「調査し原因を調べる」のように、名詞直前の連用形と、その名詞を目的語とする後続動詞がある場合は、別の動作の並びである可能性があるため選択を保留します。JSONは `status: "abstain"`、`reviewRequired: true`、`reasonCode: "continuative_before_object_requires_review"` になり、その件はモデルへ送信しません。原文と対象位置は `bound` に保持します。previewでも適用し、errorがなく判断保留があれば終了コード2、通常の候補なしだけなら0です。バッチでは他の件の処理を続けます。保留を抽出成功として扱わず、原文・対象位置と、名詞修飾を選ぶ入力かを確認してください。コーパス注釈の誤りと断定するものではありません。

候補生成・位置・判断保留を、モデル送信なしで確認できます（上記Python環境を設定後）:

```bash
npm run build
npm run test:candidates
npm run test:candidate-positions
npm run test:candidate-scope
npm run test:candidate-review
```

## ローカルコマンドとして使う

```bash
npm run build
npm link
mental-auto --help
mental-auto "夕方に散歩し、帰宅後は休んだ"
```

`npm link` は現在のcloneをローカルコマンドへ接続します。権限エラー時は `node dist/index.js` で起動できます。
空メモは従来どおり `_No memo provided_` を保存します。意図しない空記録を避けるには本文を指定してください。
コマンド一覧の全文は [生成済みhelp](docs/help.txt) を参照してください。`npm run check:help` で実装との一致を検査します。

保存済みの既定CLI出力を人手の範囲回答と比較するには `npm run score:annotations -- INPUTS.json REVIEW.json PIPELINE_OUTPUT.json` を使います。原文・対象位置・保存応答を照合し、一致／不一致／棄権／エラーを分けます。曖昧な回答と説明部分なしは単一範囲の一致率に含めず、棄権を正解に数えません。具体例と終了コードは[注釈手順](docs/annotation-guide.md)を参照してください。1名の回答との一致であり、意味の正しさや独立性の証明ではありません。

複数回答者を比較する際は、[回答完了後の評価手順](docs/annotation-guide.md)に従い、各ペア・全員の原回答の一致と、許容解釈への適合を分けて報告します。モデル3試行との比較も各回答者と裁定基準で分けます。`compare:annotations`、`score:annotations`、`score:evaluation` は末尾に `--decorations POLICY.json` を指定すると、原文位置と理由を明示した絵文字だけを比較から除き、元の採点に `decorationComparison` を追加します。無指定の採点と原回答は変えません。意味を持つ絵文字を自動で装飾とは判断しません。

収集サイトから取得した全件JSONは `compare:collection` で集計します。`evaluation.excluded` と「テスト」（または「テスト」に空白が続く名前）を除外し、r1新版の完全なフォーム記録がある回答と表示版不明を分けます。版不明のr1は比較せず、日付や選択範囲から旧版と推定しません。元のreviewファイルだけを渡す従来CLIは条件を自動分離しないため、収集データにはこの入口を使います。

公開用の作者作成デモで実行できます（本番回答ではありません）：

```bash
npm run build
npm run compare:collection -- docs/evidence/review-completion-2026-11-29/human-inputs.json test/fixtures/collection-evaluation.json
```

本番では2番目のファイルを管理画面から取得した全件JSONに置き換えます。末尾の `--model-output PIPELINE.json` は保存済みの既定候補選択出力との比較を追加します。旧課題のモデルとr1の新版／版不明は同条件でないため、r1をモデル一致率へ含めません。終了0は処理成功であり、意味品質の合格ではありません。不正JSON・入力SHA・重複ID・回答済みIDの不整合は終了1です。原票と過去の採点は変更しません。

`npm run test:annotation-policy` で、[明示した装飾と許容解釈の記録](docs/evidence/annotation-policy-2026-12-01/provenance.json)を保存済みの実モデル応答に対して再検証できます。元回答との一致13/16件を保持し、今回のユーザー方針では単一範囲14/14件・複数解釈2/2件が各3試行で一致します。基準変更による再採点であり、独立注釈の追加やモデルの意味品質改善ではありません。

意味選択の改善比較では、[固定ケースに合わせすぎない検証手順](docs/semantic-evaluation.md)に従い、開発用と未使用の最終確認用を分けます。協力者への追加確認は必要な少数に絞り、新規注釈を得られない場合は未知入力の品質を未確認として残します。新規比較を実施する際は、入力・注釈・比較版・採用条件を先に固定します。

mainへの統合前には、[統合前の確認範囲](docs/tasks.md)に従ってビルド・全テスト・生成物・保存済み評価・公開資料を確認し、最終コミットに対するPRのCI結果を確かめます。作業ブランチへのpushだけでは、現在のCI workflowは実行されません。

3回分の新しい評価は `evaluate:annotations` で準備できます。既定は送信なしのpreviewです。`--run` 時はJSTのローカルOllamaログで直近5分・各要求前後のAPI通信を点検します。CodexのChatGPT中継は、別の中継ログで経路・時刻・状態・応答時間を一意に照合できた場合だけ、ローカル推論の競合から除外して記録します。ローカル推論・照合できない通信・ログ不明は停止対象です。既存のモデル・生成設定を保ち、応答を1件ずつ新しい出力ディレクトリへ保存します。完了したrunの採点は `score:evaluation` を使い、中断・無効・テスト用runを拒否します。ログだけで排他利用を証明する機能ではありません。干渉を避けられると確認できない場合は見送り、[手順と制約](docs/annotation-guide.md)に従ってください。解析に失敗した候補選択の元応答もerror行に残します。

2026-11-30の固定16件×3回は、3回一致13/16件・引用位置の一致48/48回でした。[実出力と不一致の分析](docs/evidence/human-selection-live-2026-11-30/REPORT.md)を保存しています。`npm run test:human-selection-live` は保存応答と通信照合をモデル呼び出しなしで再検証します。1名との一致であり、一般的な意味正解率ではありません。

`test:scope-grounding-evidence` は当時のv13の入口を保存済みSHAで照合し、元の検証器を隔離再生します。現在のv14の候補生成は `test:candidates` 等で別に確認します。過去の期待値を現在の実装へ合わせて書き換えません。

対象語の直前に単一の改行がある場合も、改行前の説明部分を候補にできます。原文と対象位置は保持し、引用末尾の改行は含めません。空行や句点を越える接続は行いません。候補の位置は `npm run test:candidate-whitespace` でモデル通信なしに確認できます。候補に含まれることとモデルが正しく選ぶことは別です。

開発時に実Python/JanomeによるCLI接続と、長文・反復引用の位置をモデル送信なしで確認する場合:

```bash
npm run build
npm run test:candidates
npm run test:candidate-positions
npm run check:help
npm run check:docs
npm run test:quality-evidence
```

Python環境は上記の `MENTAL_AUTO_PYTHON` を利用します。`check:docs` は現行文書のローカルファイル参照を検査し、リモートURLや見出しアンカーは検査しません。`test:quality-evidence` は保存済み評価の原本・採点の整合性を確認し、記録された品質不一致を成功へ変更しません。人名等を自動検出する完全匿名化、任意の日本語の意味解釈、モデルの一般精度を保証するものではありません。

練習・本番とも「選んだ部分」のすぐ下、左側に「選び直す」を表示します。未選択時は無効です。本番では選択中の範囲・複数の読み方をまとめて取り消せます。複数の読み方の一つだけを外す場合は、その行の「この読み方を外す」を使います。「ほかの読み方も答えたいとき」は複数解釈を追加する別の操作として残します。完了画面の「回答を見直す」は、現在の回答者の記録済み回答を全問一覧で表示します。原文・選択範囲・複数の読み方・「説明する部分はない」「わからない」を確認でき、各問の修正ボタンから直して確定すると一覧に戻ります。完了画面には「ご協力ありがとうございました。」を表示します。

現在選択中の範囲をもう一度タップしても、現在問の選択全体を取り消せます。「別の読み方を追加」で残した範囲は、この取消判定の対象にしません。範囲が重なる長短の読み方も両方登録できます。始点を1回タップした段階では「次へ」「別の読み方を追加」（練習では「答えを確認」）は無効です。終点をタップするか、1箇所だけなら「この箇所だけ選ぶ」で選択を確定してから進みます。この操作は生成元へ反映済みで、再生成したローカル版・収集版にも適用されます。過去の配布済みHTMLは更新しません。

モード選択カードの直下に、青い枠と再生アイコン付きの「動画で操作方法を見る」を表示します。約25秒の操作動画は折りたたみで開き、自分で再生します。自動再生はせず、閉じると停止します。動画を見ずに例題へ進むこともできます。

公開の回答画面は、上段の「全文」で文脈を読み、下段の「回答欄」で従来どおり始点・終点をタップして回答します。対象語は全文でも黄色で表示します。
練習と本番の両方に「黄色い言葉を説明している部分を、文の中から選んでください」と明記し、選ぶ箇所の例と「全文を読む→説明の最初・最後をタップ→選択を確認して回答する」の手順を常時表示します。各問題も対象語を示して選択を依頼します。説明がない場合と判断できない場合のボタンを案内します。
初回は、正しい選び方を示す例題画面を表示します。「練習に進む」で、本番とは別に作った練習1問へ移ります。範囲選択を試し、答え合わせと解説を見てから本番へ進めます。1問の答え合わせをした後に「本番へ進む」で切り替えます。例題画面の「練習をスキップして第1問へ」、または練習中のスキップボタンで、本番の第1問へ直接進むこともできます。本番画面の「練習する」からやり直せます。保存済みの本番回答・途中選択がある場合はその続きから再開します。練習の回答は送信・集計されず、本番の回答や途中選択を変更しません。
画面確認で毎回最初から開く場合は、公開URLに `?start=1` を付けます。この確認用リンクは毎回例題から始まり、本番も空の第1問から試せます。確認中の回答は保存・送信・集計せず、通常リンクの途中回答や未送信データを保持します。

初めて回答する方は、画面上部の「初めて回答する方はこちら」を押します。回答途中なら「回答の続きを開く」、全問回答済みなら「自分の回答を見直す」を優先して表示します。同じ端末を別の協力者に渡す場合は、「この端末で別の人が回答するとき」を開き「別の人の回答を始める」を押します。管理画面の「新規回答者モードを始める」からも開始できます。ChatGPTへのログインなしで、前の回答を残して例題から別の回答を開始します。途中で閉じた場合は、その回答のURLを同じブラウザで開いて再開してください。初回開始・別の人の開始ボタンを押すと別の回答になるので、続きには押しません。画面の操作だけ試す入口は折りたたみに置き、回答が保存されないことを明記します。「動作確認モード」は保存・送信・集計しません（`?mode=check`、旧 `?start=1` も利用可能）。

公開URLで協力者に回答してもらう場合は [自動収集版](https://mental-auto-tap-review-20261129.resilientcurry2.chatgpt.site) を使います。「次へ」で確定した回答をサーバーに保存し、ファイルの返送は不要です。「サーバーに保存済み」を確認してください。所有者は [管理画面](https://mental-auto-tap-review-20261129.resilientcurry2.chatgpt.site/admin) にログインし、件数確認と全件JSON取得ができます。回答は原文の引用・コードポイント位置・入力ハッシュを含む同じ形式に統一します。回答者のログインは不要で、回答ID数は実人数を保証しません。通信失敗・再送・公開範囲の詳細は [注釈手順](docs/annotation-guide.md) を参照してください。 セキュリティの検査範囲・結果・匿名の偽回答への限界は [検査記録](docs/evidence/security-review-2026-11-29/REPORT.md) を参照してください。 匿名を維持した投稿制限・同一ブラウザの複数登録防止・再送の詳細は [不正投稿対策](docs/evidence/annotation-abuse-2026-11-29/REPORT.md) を参照してください。

製品の修飾範囲の直接注釈は [注釈手順](docs/annotation-guide.md) に従って保存・検証できます。ローカルで使う [タップ式の回答画面](docs/evidence/annotation-tap-2026-11-29/human-review.html) は1問ずつ表示し、最初と最後の言葉をタップして「次へ」で記録します。「わからない」も1回で次へ進め、戻って修正できます。同じブラウザでは選択途中も自動保存します。複数解釈や1文字ずつの選択は任意。回答は自動送信せず、最後か途中にファイル共有・保存またはコピーで渡します。端末間の自動同期はありません。iPhoneに渡すときはHTML添付ではなく、ブラウザで開くHTTPSのURLを使います。`npm run prepare:annotation-ui -- INPUTS.json OUTPUT.html` で任意の未注釈packetから同じ画面を生成できます。既存ファイルは上書きしません。`npm run validate:annotations -- INPUTS.json REVIEW.json` は引用位置・入力ハッシュ・申告の整合を検査し、未注釈や曖昧さが残る場合は終了2です。意味の正しさや注釈者の独立性は証明しません。開発集合・新規入力・学習非重複の区別とJSON v1の検証条件は [意味品質の評価契約](docs/semantic-evaluation.md) を参照してください。

日次抽出には、否定された推測・自己評価・不実施・知覚を区別する5つの対照例を追加しました。既存42試行の完全一致は32→37、追加8入力は7→8、従来合格からの退行0を確認した限定結果です。引用単位や未知入力の網羅性は保証しません。`npm run test:semantic-evidence` で、採用案・不採用案・中断結果を含む保存済み評価をモデル通信なしに検証できます。

### 場所・頻度の確認とJSON v1の意味監査

候補を別のローカル9Bモデルでも確認する実験用オプションは `--review-selection` です。最初の選択を見せず、原文全体と全候補を送ります。元選択と一致した場合は、全候補を保持して周辺文を除きIDを固定した入力でも確認します。複数解釈・不一致・文脈変更による変動は `status: "abstain"` と代案を出力し終了2、通信・応答不正は終了1です。全段階で一致しても意味の正しさを保証しません。既定では適用しません。

```bash
npm run build
export MENTAL_AUTO_PYTHON=.venv/bin/python
node dist/index.js --select-modifiers test/fixtures/candidate-selection/sources.json --review-selection
# Ollamaへ実送信する場合
node dist/index.js --select-modifiers test/fixtures/candidate-selection/sources.json --review-selection --run-selection
```

通常のJSON v1の出力は変更していません。保存した送信本文の `AdviceInput` と生成結果を別途監査できます。次の例は、希望・不実施を実行済みに変えた合成サンプルです。最初のコマンドは通信しません。

```bash
npm run audit:advice -- test/fixtures/advice-audit/input.json test/fixtures/advice-audit/output.json
# Ollamaの qwen3.5:9b で実際に監査する場合
npm run audit:advice -- test/fixtures/advice-audit/input.json test/fixtures/advice-audit/output.json --run
# 情報の取りこぼしも点検する場合（送信前確認は --run を外す）
npm run audit:advice -- test/fixtures/advice-audit/input.json test/fixtures/advice-audit/output.json --run --coverage
```

実データでは、サンプルの2ファイルを、生成時と同一の送信本文（`schemaVersion/logCount/logs/questions/sanitized`）とJSON v1応答のファイルに置き換えます。元ログを再読込みして生成時の本文と同一だと仮定しないでください。入力・出力のハッシュ、日付ごとの主張、引用文全体とUnicode位置、送信要求・応答を監査結果に保持します。マスクする場合は入力ファイルを事前に用意し、このコマンド自体は自動マスクしません。

`recordedStatements`、`selfEvaluations`、`repeatedPatterns` を監査し、繰り返しは全根拠日を別々に確認します。支持・不支持の両方を別指示でも確認し、不一致と参照補完の可能性は保留します。`ruminationNotice` と `nextAction` は全根拠日を使い、提案が前提とする事実を点検します。提案した行動の実行済み記録は要求しません。助言の効果や医学的妥当性を判定するものではありません。`supported / unsupported / uncertain` はモデルの判断で、`humanReviewRequired` は常にtrueです。

未引用文の表示は引用のカバー率です。`--coverage` を加えると、記述・自己評価・繰り返しに保持された情報を文ごとに点検し、`semanticCoverage` に保持・欠落・不明・見出し等を表示します。一文の一部だけが要約された場合も欠落候補になります。この判定器にも誤りがあり、未知入力の抜けを網羅検出したという意味ではありません。

初回に保持済みとした文と、「情報なし」とした正規生成見出し以外の文は、一文全体が要約から言えるかを別要求でも確認します。追加の欠落判定は原文の該当部分とともに保存し、不明は保留、通信・応答不正は当該単位のエラーにします。他の確認済み単位は残します。初回の欠落等を保持済みへ昇格させず、「情報なし」からの保持判定も保留します。追加通信は対象文ごとに1回です。previewには実行し得る追加要求も表示します。[前段の追加評価](docs/evidence/semantic-followup-2026-11-29/REPORT.md)は作者期待値19文単位と保存応答による統合再生12件であり、未知入力の意味的な保証ではありません。

`npm run test:semantic-followup` は欠落確認・希望の作用範囲の採用結果と、不採用案の失敗を保存応答で再検証します。Ollamaへの送信は行いません。

監査は不支持・保留があれば終了2、通信失敗等は終了1です。終了0も意味的な保証ではありません。追加評価の失敗を含む原本は [範囲・根拠の対応記録](docs/evidence/scope-grounding-2026-11-29/REPORT.md) を参照。`npm run test:scope-grounding-evidence` は保存済み評価を通信なしで検証します。

最新の追加対応は [部分結果・速度・確認漏れへの対応記録](docs/evidence/review-completion-2026-11-29/REPORT.md) を参照してください。`npm run test:review-completion` は今回の保存応答と採用処理を通信なしで再検証します。`npm run test:readme` はREADMEの全bashブロックを一時作業領域で実行します。CLI・ファイル操作は実処理、モデル通信とネットワーク依存のインストール・グローバル登録は固定fixtureを使います。実モデルの精度やオンライン導入手順の検証とは区別します。元の作業ツリーや実インデックスはステージしません。


### 苗の場所を尋ねる試用2問（2026-12-10）

公開サイトの `/trial/seedlings` は、同じ文の前・後ろの「苗」を別々に示し、「どこで育てた苗ですか」と尋ねる操作確認用の2問。回答は保存・送信せず、既存16問・原回答・採点には混ぜない。ユーザー本人は旧文言より趣旨を理解しやすいと確認したが、第三者の試用は未実施。「直接かかる説明の全範囲」とは問いが異なるため、従来評価の改善とは扱わない。


### 苗の場所2問の回答収集（2026-12-10）

明日の回答もデータへ反映するというユーザー指示により、`/trial/seedlings` を保存なしの試用から、別の問題セットとして自動収集するページへ変更した。専用の問題ID・入力ハッシュ・ブラウザ保存キー・API経路を使い、同じDB内でも既存16問と分けて保存・再開・集計する。専用管理画面は `/trial/seedlings/admin`。管理画面の認証、同一ブラウザの追加登録防止、新規回答者への切替、再送、更新履歴を維持する。既存IDを別の問題セットから更新する操作は拒否する。旧16問の意味品質や一致率へそのまま加算せず、場所の手がかりを尋ねた別課題として評価する。保存なしという前節は変更前の状態。


### 16問版r1の質問文差し替え（2026-12-10）

ユーザー指示により、既存16問の第12問r1も「後ろの『苗』（黄色）は、どこで育てた苗ですか？」へ変更する。本番と動作確認は同じ表示を使う。対象位置は後ろの苗 [16,17) のまま、問題順・入力ハッシュ・過去の回答は変更しない。新版でr1を確定した回答にはnoteへ `[フォーム自動記録: r1-question-v2／後ろの苗・育てた場所の手がかり]` を付け、質問表示版を識別する。これは回答者自身の理由ではない。既存回答の表示・再送だけでは印を追加しない。場所の手がかりを聞く新版と旧版の全修飾範囲の回答は、r1の採点で混同せず、noteを確認して分ける。既存の採点CLIは質問表示版の自動分離を行わないため、同一条件の一致率として混合集計しない。別ページの場所2問も引き続き利用できる。


### 問題文を全文カード内へ移動（2026-12-10）

ユーザーが画像案を承認したため、回答ページの同じ白いカード内を「全文」見出し→原文→「問題」見出し→問題文の順に統一する。問題文には赤い下線を付け、外側の重複表示は作らない。本番・動作確認・別枠の場所2問に同じ配置を使う。設問・対象位置・問題順・保存内容は配置変更で変えない。下線は文字装飾で実装し、狭い画面で問題文が折り返されても表示を保つ。

## ratio偽陽性の修正（案A）

未抽出0件ではratio単独のHIGH_RATIO_PER_SPAN判定を抑止する。eval_tokens > 1024およびlength停止のGEN_OVERFLOW判定は維持し、trial_diag_v3とratio算式は変更しない。既存診断判定への意図した変更であり、旧分割のNo-Goとv2既定オフ・context=1は維持する。100/101 tokens（未抽出1件）、355/1024/1025 tokens（未抽出0件）を検証。実ログ再計測で初回1150 tokensの両警告を維持し、未抽出0件・355 tokensの分割結果は警告なしと確認。

## 診断の追加オプション `--split-v2-only-on-overflow` と `--diag-v4`

Ollama に日次ログを送信し、匿名の診断 JSONL を標準出力に表示する。

```bash
node dist/index.js --diag-stdout --grounded-advice --advice --advice-provider ollama --diag-split-v2 --split-v2-only-on-overflow --diag-v4
```

`--split-v2-only-on-overflow` は `--diag-split-v2` が必須。通常の分割条件を満たし、初回診断で GEN_OVERFLOW が付いた場合だけ再実行する。`--diag-v4` を省くと既定の v3 を出力する。

診断 v4 のみ、未抽出区間数を元の単位の末尾（末尾空白を除く）に「。！？!?」のいずれかがある場合の `punctuated_unextracted_span_count` と、それ以外の `unpunctuated_unextracted_span_count` に分ける。合計は `unextracted_span_count` と一致する。行動の手がかりがある単位のうち、引用が対応しない件数を `action_signal_omitted_count`、対応する引用がすべて action 以外の件数を `action_signal_non_action_count` として集計する。いずれも診断用で判定には使わない。

診断 v4 の高密度ログ12件の実測では、11件は再実行なし。1件を3分割して再実行し、再度の生成超過0件、重複除外0件、隔離2件を確認した。

## 日次抽出の先行分割と再試行 `--split-v2-on-overflow`

既定はオフ。`--advice --advice-provider ollama --grounded-advice` と併用する。見出しを除き、末尾が「。」「！」「？」「!」「?」の単位が21件以上で複数区間に分けられる日は、最初から区間ごとに抽出する。それ以外は日単位で抽出し、原文単位が計21件以上で複数区間に分けられ、初回応答が `done_reason: "length"` または `eval_count > 1024` の場合に分割して再試行する。前区間から文脈用に加えた1単位だけに対応する引用を除き、同じ引用と分類の組は初出を残して日単位で再検証する。要確認の判定は保持する。追加の通信時間がかかり、抽出の網羅性は保証しない。

```bash
node dist/index.js --advice --advice-provider ollama --grounded-advice --split-v2-on-overflow
```

## 引用の括弧確認（任意指定）

`--review-quote-selection` は `--select-modifiers` の選択結果で括弧の対応を確認します。

```bash
node dist/index.js --select-modifiers docs/evidence/candidate-pipeline-unseen-2026-11-29/inputs.json --review-quote-selection
```

この例はpreviewで送信しません。実送信には `--run-selection` を追加します。不整合は `status: abstain`、`reviewRequired: true`、終了コード2で返し、`proposedSelection` に元引用、`issues` に理由、`confirmationCandidates` に既存の確認候補を表示します。候補がなくても保留し、自動補正はしません。`--review-selection` 併用時は括弧確認を先に行い、保留時は意味レビューへ追加送信しません。

正当な部分引用にも反応し得るため既定では無効です。ASCII対称引用符・エスケープ・コード文脈は未対応。候補順やモデル設定は変更しません。iPhoneでの試用確認は利用者確認済みで、残課題は実使用での過剰保留の確認と、保存JSONの実使用での内容照合です。

確認候補は、元引用をそのまま含み、拡張部分が括弧・引用符・空白だけの既存候補に限定します。前後の説明語を追加する候補は除外します。開き側・閉じ側の欠落に対応しますが、候補の正しさを保証せず、自動補正は行いません。試用画面は原文中の選択範囲と候補で追加される文字を表示します。部分引用の意図は自動推測しないため、正当な部分引用も任意指定時には保留され得ます。

### 部分引用の意図と確認ファイル

`--partial-quote-intended` はバッチ全体について部分引用の意図を明示します。宣言を記録するだけで、括弧不整合の保留や意味レビューを解除しません。指定には `--review-quote-selection` が必要です。

`--quote-review-output FILE` は原文・元引用・保留理由・確認候補を含むJSONを新規ファイルに出力します。preview時はpreviewと明記され、検査済みとは扱いません。既存ファイルを上書きせず、権限0600で作成します。親ディレクトリは事前に用意してください。stdoutにも従来どおり結果を返します。原文が含まれるため共有前に確認してください。

```bash
node dist/index.js --help
```

実送信は従来どおり `--run-selection` の追加が必要です。これらの指定で候補順・モデル・生成設定は変えません。

候補生成用のPython環境を設定した後、送信なしで確認ファイルを作る例（保存先が既存の場合はエラー）:

```bash
node dist/index.js --select-modifiers docs/evidence/candidate-pipeline-unseen-2026-11-29/inputs.json --review-quote-selection --partial-quote-intended --quote-review-output quote-review.json
```

### 設問ごとの部分引用意図

`--partial-quote-case ID` は対象のcaseIdごとに意図を記録します。複数回指定できます。`--partial-quote-intended` の全件指定とは併用できません。未知ID・重複IDを候補生成や送信の前に拒否します。いずれも `--review-quote-selection` が必要で、保留を解除しません。指定した問だけ結果に `partialQuoteIntended: true`、その他はfalseを記録します。

試用画面も各例に意図のチェック欄を持ち、判断・意図・原文・引用・確認候補を「確認用JSONを保存」でダウンロードできます。保存物は `kind: quote-review-preview`、`simulated: true` の試用記録で、CLIへの承認・補正入力ではありません。ボタンを押すまでファイル作成や送信はなく、再読込みすると未保存の判断は消えます。一般のCLI出力には原文が含まれるため、保存先と共有範囲を確認してください。


## 確認JSONの読込・再開

CLI確認レポート（`--quote-review-output FILE`、schemaVersion 1）を読み取り専用で再表示できます。直前の例などで保存したレポートを指定して実行します。

```bash
node dist/index.js --resume-quote-review quote-review.json
```

`--resume-quote-review` は単独で使用します。他モード・メモ・選択用オプションとの併用、重複指定、値不足はエラーです。stdoutへ2スペース整形JSONを出力し、件数と保留／previewケースを元の順序で表示します。ファイルパスなどの管理情報は出力へ追加しません。原文・引用は含むため共有前に内容を確認してください。元ファイルの書換え、モデル送信、自動補正、承認、部分引用意図による保留解除は行いません。

終了コードはerrorが1件以上なら1、その他でpreviewモードまたは保留ありなら2、executedかつエラー・保留なしなら0です。不正JSON・schemaVersion・型・caseId不整合も拒否します。

ローカル試用画面の「保存済みJSONを読み込む」から、保存した `kind: quote-review-preview` / `simulated: true` のJSONで判断と部分引用意図を復元できます。形式・ケース・判断を全件確認してから復元し、不正JSONでは現在の状態を保持します。サーバー送信はなく、再読込で未保存状態は消えます。この試用JSONはCLI再開入力には使えません。実使用での過剰保留の確認は継続課題です。
