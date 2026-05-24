# セットアップガイド

book-analytics を実環境で動かすために必要な外部サービス設定。

## 1. Python 環境

```bash
# Rye が未インストールなら
curl -sSf https://rye.astral.sh/get | bash

# プロジェクトセットアップ
cd book-analytics
rye sync
```

## 2. 読書メーターのユーザーID確認

1. https://bookmeter.com にログイン
2. 右上のアイコン → マイページ
3. URL `https://bookmeter.com/users/{USER_ID}` の `{USER_ID}` 部分(数字)を控える

## 3. Google Cloud Project + Sheets API

### 3.1 プロジェクト作成

1. https://console.cloud.google.com にアクセス
2. 上部のプロジェクト選択 → 「新しいプロジェクト」
3. プロジェクト名: `book-analytics`(任意)、作成

### 3.2 API有効化

1. 左メニュー → 「APIとサービス」 → 「ライブラリ」
2. 以下2つを検索して有効化:
   - **Google Sheets API**
   - **Google Drive API**

### 3.3 サービスアカウント作成

1. 左メニュー → 「APIとサービス」 → 「認証情報」
2. 「+ 認証情報を作成」 → 「サービスアカウント」
3. 名前: `book-analytics-bot`(任意)
4. 役割: 不要(スキップ)→ 「完了」
5. 作成したサービスアカウントをクリック → 「キー」タブ → 「鍵を追加」 → 「JSON」
6. ダウンロードされた JSON を `credentials/service_account.json` に保存
   - ⚠️ **このファイルは .gitignore 対象。絶対にコミットしない**

## 4. Google Sheets テンプレ作成

詳細は [sheets_template.md](sheets_template.md) 参照。要約:

1. https://sheets.google.com で新規スプレッドシート作成
2. 名前を `book-analytics-records` に
3. シート名を `Sheet1` → `books` にリネーム
4. 1行目に [data_model.md](data_model.md) 準拠の20列ヘッダを貼り付け
5. **サービスアカウントの email(`xxx@xxx.iam.gserviceaccount.com`)を編集権限で共有**
   - これを忘れると CLI から書き込めない

## 5. 環境変数設定

```bash
cp .env.example .env
# エディタで .env を編集して値を埋める
```

主要変数:
- `BOOKMETER_USER_ID`: 手順 2 の数字
- `SHEETS_SPREADSHEET_NAME`: `book-analytics-records`
- `GOOGLE_APPLICATION_CREDENTIALS`: `credentials/service_account.json`

## 6. 動作確認

```bash
# 1. スクレイピング(books.json が生成される)
rye run book-analytics scrape --user-id YOUR_USER_ID --output books.json

# 2. Sheets へアップロード
rye run book-analytics upload \
  --spreadsheet book-analytics-records \
  --credentials credentials/service_account.json \
  --input books.json
```

## 7. Data Studio 接続

[dashboard_design.md](dashboard_design.md) 参照。

## トラブルシューティング

### スクレイピングで0件しか取れない

読書メーター側のHTML構造が変わった可能性。
1. `curl -s "https://bookmeter.com/users/YOUR_USER_ID/books/read?display_type=grid" -o page1.html`
2. `page1.html` を開いて `<li class="group__book">` が存在するか確認
3. なければ `src/book_analytics/scraper.py` のセレクタを実HTMLと突き合わせて修正
4. `tests/fixtures/bookmeter_books_page.html` も合わせて更新してテスト再実行

### Sheets書き込みで権限エラー

- スプレッドシートをサービスアカウントemailに**編集権限**で共有しているか確認
- Sheets API/Drive API が有効化されているか確認(手順 3.2)
- サービスアカウントJSONのプロジェクトと API有効化したプロジェクトが同じか確認

### スクレイピングがブロックされた / 503

- `--interval` を 3.0 以上に
- 一度に全ページ取得せず、`--limit`(将来実装予定)で部分取得
- User-Agent を本物のブラウザに近づける(`scraper.py` の `DEFAULT_USER_AGENT`)

### CI(GitLab) で実行したい

- GitLab Project の Settings → CI/CD → Variables で以下を masked + protected で登録:
  - `BOOKMETER_USER_ID`
  - `SHEETS_SPREADSHEET_NAME`
  - `GOOGLE_APPLICATION_CREDENTIALS_JSON`(JSON 全体を文字列として)
- `.gitlab-ci.yml` の `before_script` に `echo "$GOOGLE_APPLICATION_CREDENTIALS_JSON" > credentials/service_account.json` を追加
- Scheduled Pipelines で週次・月次の自動同期を設定
