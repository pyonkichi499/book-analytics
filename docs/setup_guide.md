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

(認証情報は不要です。本ツールは公開 JSON API のみ利用します)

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
4. 1行目に [data_model.md](data_model.md) 準拠の13列ヘッダを貼り付け
5. **サービスアカウント email を編集権限で共有**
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
# 1. JSON API + OpenBD で全件取得(books.json が生成される)
rye run book-analytics scrape --user-id YOUR_USER_ID --output books.json

# 2. Sheets へアップロード
rye run book-analytics upload \
  --spreadsheet book-analytics-records \
  --credentials credentials/service_account.json \
  --input books.json
```

想定実行時間: 約 30 秒(books/read.json 9 ページ + reviews.json 17 ページ + OpenBD 1 リクエスト)

## 7. Data Studio 接続

[dashboard_design.md](dashboard_design.md) 参照。

## トラブルシューティング

### スクレイピングで 0 件 / 取得失敗

- bookmeter の JSON API URL が変更された可能性。`src/book_analytics/scraper.py` の `BASE_URL` とパスを確認
- ブラウザで `https://bookmeter.com/users/YOUR_USER_ID/books/read.json` に直接アクセスして JSON が返るか確認

### Sheets書き込みで権限エラー

- スプレッドシートをサービスアカウント email に**編集権限**で共有しているか確認
- Sheets API / Drive API が有効化されているか確認(手順 3.2)
- サービスアカウント JSON のプロジェクトと API 有効化したプロジェクトが同じか確認

### OpenBD で書誌情報が取れない

- 古い本や同人誌は OpenBD に登録がない場合あり → `publisher` / `published_year` が NULL になるだけ、エラーではない
- `--no-openbd` でスキップして書誌補完なしで動かす選択肢もあり

### CI(GitLab) で実行したい

- GitLab Project の Settings → CI/CD → Variables で以下を masked + protected で登録:
  - `BOOKMETER_USER_ID`
  - `SHEETS_SPREADSHEET_NAME`
  - `GOOGLE_APPLICATION_CREDENTIALS_JSON`(JSON 全体を文字列として)
- `.gitlab-ci.yml` の `before_script` に `echo "$GOOGLE_APPLICATION_CREDENTIALS_JSON" > credentials/service_account.json` を追加
- Scheduled Pipelines で週次・月次の自動同期を設定
