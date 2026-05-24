# Google Sheets テンプレ仕様

book-analytics の入力先となる Google Sheets の構造仕様。
[data_model.md](data_model.md) の `books` テーブル定義に対応。

## 構成

- Spreadsheet: `book-analytics-records`
- Sheet: `books` (1シートのみ)

## ヘッダ行(1行目、列順厳守)

```
id | title | author | pages | isbn | publisher | published_year | finish_date | content | bookmeter_url | source | created_at | updated_at
```

(13カラム)

## データ検証(Sheets の「データ検証」機能)

| 列 | 検証ルール |
|---|---|
| `pages` | 数値 > 0 |
| `published_year` | 数値 1500-2100 |
| `finish_date` | 日付 |
| `source` | リスト: bookmeter, manual |

## 列幅・書式

- `title`, `author`, `content`: 折り返し表示
- `content` は長い感想本文が入るので列幅広め推奨
- `finish_date`: 書式 `YYYY-MM-DD`
- `created_at` / `updated_at`: 書式 `YYYY-MM-DD HH:mm:ss`
- 数値列: 右寄せ

## 並び替え・フィルタ

- デフォルトソート: `finish_date` 降順
- フィルタビュー候補: 「直近1年」「今年」

## 名前付き範囲(Data Studio 連携用)

- `books_all` = `books!A1:M` (全13列)

## 編集権限

- 自分: 編集権限
- ETL 用サービスアカウント: 編集権限(`xxx@xxx.iam.gserviceaccount.com`)
- 公開時 Data Studio: 閲覧のみ(リンク共有 or サービスアカウント経由)

## 初期化手順

1. Google ドライブで新規スプレッドシート作成、名前を `book-analytics-records` に
2. シート名を `Sheet1` → `books` にリネーム
3. 1行目に上記13ヘッダを貼り付け(列順厳守)
4. 各列にデータ検証ルール適用
5. 列幅・書式調整
6. サービスアカウント email を編集権限で共有(ETL CLI 用)
7. Data Studio に接続(`dashboard_design.md` 参照)

## サンプル行

```csv
1,"君のクイズ","小川 哲",192,9784022518378,朝日新聞出版,2022,2026-05-18,"読ませる力はかなり感じた...",https://bookmeter.com/books/20248400,bookmeter,2026-05-24T14:30:00,2026-05-24T14:30:00
```
