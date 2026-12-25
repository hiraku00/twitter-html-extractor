# Twitter HTML Extractor

## 概要

Twitter/X の検索結果 HTML からツイート情報を自動抽出・整理・保存するツールです。検索条件の自動入力・HTML 保存・抽出・整形・CSV 化まで一気通貫で自動化できます。

## 主な特徴

- 「さらに表示」ボタンがあるツイートの全文を自動取得・保存可能
- 検索条件や保存先、キーワードは設定ファイルで柔軟に管理可能
- 「次回検索用 until 日時」を自動でクリップボードにコピー
- 検索条件の違いをコマンドオプションで柔軟に指定可能
- テストも充実、安心してカスタマイズ可能
- シンプルなコマンドラインインターフェース
- 連続実行モードでマウスポジションを保存・再利用可能
- 複数キーワードの一括指定（カンマ区切り）により、複数の検索条件を連続して自動処理
- 詳細なログ出力でデバッグをサポート
- マルチディスプレイ環境等の負のマウス座標にも完全対応
- ブラウザ操作時の待機秒数を `config.py` の `WAIT_SECONDS` で一元管理

## 詳細ページ処理機能

タイムラインで「さらに表示」ボタンがあるツイートに対して、詳細ページから完全なテキストを自動取得する機能です。

### 変更前と変更後の違い

**変更前**（タイムラインからの抽出）:
```
さらに表示ボタン: あり
今日は良い天気ですね。朝から散歩に出かけました。公園でたくさんの花が咲いていて...

さらに表示
```

**変更後**（詳細ページからの抽出後）:
```
さらに表示ボタン: あり
完全なテキスト: あり
今日は良い天気ですね。朝から散歩に出かけました。公園でたくさんの花が咲いていて、とても綺麗でした。春の訪れを感じます。散歩の後はカフェでコーヒーを飲んでゆっくり過ごしました。午後は読書をする予定です。本当に良い休日になりました。
・天気が良いと心も晴れやかになりますね
・散歩は健康にも良いです
・花を見ているだけで癒されます
・カフェでのんびりする時間も大切です
```

### 処理の流れ
1. **タイムライン抽出**: HTMLからツイート要素を抽出し、「さらに表示」ボタンがあるかをチェックし、URLを記録
2. **詳細ページ処理**: 「さらに表示」ボタンがあるツイートに対して、毎回新しいタブを開き、URL欄を明示的に選択して詳細ページへ移動した後、ブラウザ拡張機能でHTMLをコピー
3. **テキスト統合**: コピーしたHTMLから完全なテキストを抽出し、省略されたテキストを完全なテキストで置き換え

詳細ページのHTMLは、対象ツイートの `status` ID と canonical URL が一致することを検証してから保存します。検索一覧ページがコピーされた場合やHTML取得に失敗した場合は、最大3回再試行し、対象外のHTMLを詳細ページとして保存しません。ブラウザ拡張機能のポップアップは操作の前後に閉じます。

この機能により、タイムラインで省略表示されていたツイートの全文を自動的に取得・保存できるようになりました。

補足: マウスポジションは `data/config/positions.json` に保存されます。マルチディスプレイ環境などの負の座標系にも対応しています。TTY環境では実行時に「保存された位置を使用しますか？ [Y/n]」が表示されます。Enter または y で保存位置を使用、n で再取得します（非TTYと連続実行モードでは確認せず保存位置を使用）。

補足: 検索欄クリック後、HTMLコピー完了待ち、詳細ページ読み込み待ちなどの UI 操作待機時間は `config.py` の `WAIT_SECONDS` で調整できます。Copy HTML 拡張ボタン押下後の待機時間は `extension_copy_complete` で、標準値は 2.0 秒です。

## インストール

```bash
git clone <repository-url>
cd twitter-html-extractor
pip install -r requirements.txt
```

## テストの実行

```bash
python -m pytest tests/
```

pyautogui・クリップボードなどのブラウザ操作はテスト内でモックされます。

## セットアップ・事前準備

- Python 3.7 以上
- [Copy HTML](https://chromewebstore.google.com/detail/copy-html/indfogjkdbmkihaohndcnkoaheopbhjf)（Chrome 拡張）をインストール
- スクリプト実行前に **Twitter の検索画面**（ https://twitter.com/search ）を開いておく
- キーワードや日付条件（since/until 句）はスクリプトが自動で入力
- スクリプトはこの検索画面上で自動的に検索クエリを入力し、Copy HTML 拡張ボタンを押下して HTML を取得
 - マウスポジションはリポジトリ内 `data/config/positions.json` に保存・再利用されます（TTYでは実行時に使用可否を確認）
- Copy HTML 拡張ボタン押下後の待機時間などは `config.py` の `WAIT_SECONDS` で調整できます

## 基本的な使い方

| サブコマンド | 内容 |
| --- | --- |
| `all` | 検索してHTMLを保存し、そのまま抽出する（推奨） |
| `html` | 検索してHTMLを保存するだけ |
| `extract` | 保存済みのHTMLからツイートを抽出する |
| `merge` | 抽出結果を1つのCSVに結合する |

```bash
python main.py all -k manekineko            # 日付省略（前日JST）
python main.py all 250831 -k chikirin       # 日付指定（YYMMDD）
python main.py all --no-date -k manekineko  # クリップボードのuntil（無ければ現在時刻）より前
python main.py all 250831 -k intmax,thai    # 複数キーワードを順に処理
python main.py all 250831 -c 10             # 連続実行モード
python main.py html 250706 -k chikirin      # HTMLの保存のみ
python main.py extract 250706 -k chikirin   # 既存HTMLから抽出
python main.py extract --no-date -k chikirin        # 最新のHTMLから抽出
python main.py extract 250706 -k chikirin --detail  # 「さらに表示」の全文も取得
python main.py merge -k chikirin            # CSVに結合
```

### オプション

| オプション | 対象 | 内容 |
| --- | --- | --- |
| `-k`, `--keyword-type` | すべて | `dtv`（省略時。旧名 `default` も可）, `thai`, `en`, `chikirin`, `manekineko`, `intmax`, `custom`（カンマ区切りで複数指定可） |
| `--search-keyword` | `all` / `html` / `extract` | 検索語を直接指定。HTMLは `data/input/searchkeyword/` を使う |
| `--no-date` | `all` / `html` / `extract` | 日付を使わない（日付引数より優先） |
| `-c`, `--continuous 回数` | `all` | 連続実行モード |
| `--detail` | `extract` | 詳細ページから全文を取得（ブラウザ操作あり） |
| `-v`, `--verbose` | すべて | エラー時に詳細を表示 |

- 指定日の 0:00:00〜23:59:59（JST）で検索します
- `--no-date` はクリップボードの `until:YYYY-MM-DD_HH:MM:SS_JST` を使います。形式が違う場合は現在時刻になります
- `extract` は指定したキーワードタイプのフォルダだけを参照します
- 抽出すると、取得した最古のツイート日時が `until:...` 形式でクリップボードにコピーされます

### 連続実行モード

1回目は指定した日付（または `--no-date` の条件）で取得し、2回目以降は**前回取得した最古のツイートより前**へ遡ります。それ以上遡れなくなると、指定回数の前でも終了します。

2回目以降の結果は、上書きを避けるため `YYMMDD_HHMMSS` の名前で保存されます。

### テキストファイルのマージ

`merge` は抽出結果のJSONとtxtを全ての年月フォルダから読み、`{keyword_type}_tweets.csv` を作成します。本文はJSONを優先し、JSONが無いツイートはtxtから補います。

## dashboardへの登録（chikirin）

`chikirin` の抽出に成功すると、抽出結果は自動的にdashboardのwatch-list APIへ登録されます。

- 登録先は環境変数 `WATCH_LIST_API_URL`（`.env`、`.env.example` 参照）
- 既存のX投稿URL（`sourceSystem: chikirin` の `externalId`）は重複登録しません
- `contentType` は `movie`、`sourceSystem` は `chikirin` として登録します
- 投稿本文をタイトル、X投稿リンクを参照リンクとして登録します
- dashboard APIへの登録に失敗しても、抽出済みデータの保存処理は継続します

### キーワードタイプ別フォルダ機能

データはキーワードタイプごとのフォルダに分け、その中を年月（`YYMM`）フォルダに分けて保存します。

```
data/input/{keyword_type}/YYMM/YYMMDD.html
data/output/{keyword_type}/txt/YYMM/YYMMDD.txt
data/output/{keyword_type}/json/YYMM/YYMMDD.json
data/output/{keyword_type}/csv/{keyword_type}_tweets.csv
```

- キーワードタイプ省略時は `dtv` です
- 「さらに表示」の詳細ページHTMLは、元のHTMLと同じ年月フォルダの `detail/` に保存します
- `--search-keyword` 指定時のHTMLは `data/input/searchkeyword/YYMM/` に保存します

## クリップボード until の使い方・具体的なユースケース

### 1. 初回（例：2025 年 7 月 6 日分）を取得

```bash
python main.py all 250706
```

- 検索クエリ：
  `since:2025-07-06_00:00:00_JST until:2025-07-06_23:59:59_JST dtv ビザ`
- 取得したツイートのうち、最も古いツイートの日時（例：`2025-07-06 12:34:56`）が
  `until:2025-07-06_12:34:56_JST` という形式でクリップボードに自動コピーされる

### 2. さらに前日以前のツイートを取得したい場合（繰り返し取得）

```bash
python main.py all --no-date
```

- クリップボードの内容（例：`until:2025-07-06_12:34:56_JST`）が検索クエリの until に使われる
- 検索クエリ：
  `until:2025-07-06_12:34:56_JST dtv ビザ`
- これにより「前回取得した最古ツイートよりさらに前のツイート」を取得できる

### 3. 以降、繰り返し

- 2 回目の取得でもっと古いツイートが見つかれば、その最古ツイートの日時がまたクリップボードにコピーされる
- そのまま `python main.py all --no-date` を繰り返すことで、どんどん過去に遡ってツイートを取得できる

**ポイント**

- 初回は日付指定で「その日全体」を取得
- 2 回目以降は「前回の最古ツイートより前（until）」で繰り返し取得
- クリップボードの内容はツールが自動で更新するので、ユーザーはコマンドを繰り返すだけで OK

---

## FAQ・トラブルシューティング

1. **ファイルが見つからないエラー**
   - `python main.py html <日付>` で HTML ファイルを作成したか確認
   - クリップボードに HTML 要素が正しくコピーされているか確認
2. **抽出件数が少ない**
   - HTML ファイルの構造を確認
   - セレクタが適切に動作しているか確認
3. **日時が正しく表示されない**
   - HTML ファイルの`datetime`属性を確認
   - タイムゾーン変換が正しく動作しているか確認
4. **日付引数エラー**
   - 日付は YYMMDD 形式（例：250706）で指定できます
   - 日付を省略すると、前日（JST）が自動的に設定されます（`html`/`all`。`extract` は日付か `--no-date` が必須）
5. **--no-date で意図しない期間になる**
   - クリップボードが `until:YYYY-MM-DD_HH:MM:SS_JST` 形式でない場合は現在時刻が使われます

---

## ファイル構成

```
twitter-html-extractor/
├── main.py                       # CLIエントリーポイント
├── config.py                     # キーワード、保存先、待機秒数など
├── src/
│   ├── create_twitter_html_all.py  # ブラウザ操作（検索・詳細ページ）
│   ├── extract_tweets_from_html.py # HTMLからの抽出と保存
│   ├── merge_all_txt_to_csv.py     # CSVへの結合
│   ├── positions.py                # マウスポジション
│   ├── date_utils.py               # 日付と until の変換
│   └── chikirin_watch_list_api.py  # dashboard登録
├── data/
│   ├── input/                    # 取得したHTML（キーワード/YYMM/）
│   ├── output/                   # キーワード/{txt,json}/YYMM/ と csv/
│   └── config/positions.json     # 保存されたマウスポジション
├── tests/
└── docs/README.md
```

---

## ライセンス

このプロジェクトは MIT ライセンスの下で公開されています。

---

## 更新履歴

### [Unreleased]
- 保存先を年月（YYMM）フォルダに分け、`default` を `dtv` に改名して他のキーワードと同じ階層に変更
- 連続実行モードが毎回同じ期間を検索していた不具合を修正（最古のツイートより前へ遡る）
- `merge` で本文やツイートが欠ける不具合を修正
- `extract` が別キーワードのHTMLを読むことがある不具合を修正
- `extract` 単体が常に失敗する不具合を修正し、`--detail` を追加
- `--continuous` は `all` 専用に変更
- `src/*.py` の単体実行を廃止（`main.py` を使用）
- 連続実行モード（`--continuous` フラグ）を追加
- 引数処理のスコープ問題を修正
- エラーハンドリングを強化
- 位置情報の保存/読み込み機能を追加
- 負のマウス座標（マルチディスプレイ環境）における座標永続化のバグを修正
- 複数キーワードのカンマ区切り指定に対応
- ログ出力を体系化し、デバッグを容易に
- 日付未指定時に前日（JST）を自動設定（`html` / `all`）
- UI 操作時の待機秒数を `config.py` の `WAIT_SECONDS` に集約

### [1.0.0] - 2025-XX-XX

- v1.6.0: キーワードタイプ別フォルダ機能と分離マージ機能の実装
  - キーワードタイプ指定時に prefix 別フォルダが自動作成される機能を実装
  - HTML ファイルの自動検出機能（prefix 別フォルダ優先）を実装
  - マージ機能に--keyword-type オプションを追加（特定キーワードタイプのみマージ）
  - 分離 CSV ファイル作成機能を実装（all_tweets.csv, chikirin_tweets.csv 等）
  - prefix 別データフォルダ用の gitignore パターンを追加
- v1.5.0: chikirin キーワードタイプの追加と prefix 別フォルダ機能
  - "#ちきりんセレクト TV"キーワードと"chikirin"prefix を追加
  - prefix 別の専用フォルダ作成機能（`data/input/chikirin/`、`data/output/chikirin/`）
  - HTML 作成、抽出、マージ処理で prefix 別フォルダを自動検出・使用
  - 設定ファイルにキーワードタイプと prefix のマッピング機能を追加
  - テストケースの追加と更新
- v1.4.0: html コマンドの動作改善と--no-date オプションの追加
  - 通常の html コマンドで日付引数が必須に変更（YYMMDD 形式のみ）
  - `--no-since`を`--no-date`にリネーム（より分かりやすく）
  - 通常の html コマンドではクリップボードを使用せず、指定された日付の 23:59:59 を使用
  - --no-date オプションではクリップボードの until 日時が必須
  - 自動 extract 機能の追加（html コマンド実行時に自動的に extract 処理も実行）
  - エラーメッセージの改善（日付未指定・不正形式時）
  - テストの改善（pyautogui をモックしてテスト時の副作用を防止）
- v1.3.0: 設定ファイル化と since 指定オプション追加
  - 設定ファイル（config.py）の導入
  - 検索キーワードの外部化と種類別管理
  - since 指定なしでの検索オプション（--no-since）
  - カスタム検索キーワード指定オプション（--search-keyword）
  - 検索キーワード種類指定オプション（--keyword-type）
  - ファイルパス設定の統一化
- v1.2.0: Twitter HTML 自動化機能のアップグレード
  - Twitter の HTML ファイル作成を自動化（html コマンドで一貫自動化）
  - pyautogui を使用したブラウザ操作の自動化
  - 位置指定・検索・最新タブ選択・拡張ボタン押下・HTML 保存まで自動化
  - main.py の html コマンドで日付指定 → 自動保存
  - クリップボード保存用スクリプトの役割を統合
- v1.1.0: クリップボード機能追加
  - until 日付のクリップボード自動コピー機能（次回検索条件用）
  - クリップボードから HTML ファイル作成機能
  - main.py に html コマンド追加
  - pyperclip 依存関係追加
- v1.0.0: 初期リリース
  - HTML ファイルからのツイート抽出機能
  - テキスト・JSON 出力機能
  - CSV 変換機能
  - マージ機能
