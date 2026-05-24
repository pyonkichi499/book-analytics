# データモデル

book-analytics で記録する読書データの構造定義。

## 設計方針
- ゴール: 過去傾向分析 + 永続バックアップ
- リーン構成(13カラム): 自動取得不能なフィールドは含めない
- 取得元: 読書メーター JSON API + OpenBD

## テーブル: `books`

1冊1レコード。Google Sheets では1シート = このテーブル。

| # | カラム | 型 | 必須 | 取得元 | 例 |
|---|---|---|---|---|---|
| 1 | `id` | int | ✓ | 連番(Sheets 行番号 - 1) | `1` |
| 2 | `title` | string | ✓ | bookmeter `book.title` | `"君のクイズ"` |
| 3 | `author` | string | ✓ | bookmeter `author_name`(複数は `;` 区切り) | `"小川 哲"` |
| 4 | `pages` | int |  | bookmeter `book.page` | `192` |
| 5 | `isbn` | string |  | Amazon URL から ISBN-10 抽出 → ISBN-13 変換 | `"9784022518378"` |
| 6 | `publisher` | string |  | OpenBD `summary.publisher` | `"朝日新聞出版"` |
| 7 | `published_year` | int |  | OpenBD `summary.pubdate` から年抽出 | `2022` |
| 8 | `finish_date` | date | ✓ | bookmeter `created_at` (YYYY/MM/DD → date) | `2026-05-18` |
| 9 | `content` | string |  | bookmeter reviews `content`(感想本文、複数行可) | `"読ませる力はかなり感じた..."` |
| 10 | `bookmeter_url` | string |  | `https://bookmeter.com{book.path}` | `"https://bookmeter.com/books/20248400"` |
| 11 | `source` | string | ✓ | データ取得元(固定 "bookmeter") | `"bookmeter"` |
| 12 | `created_at` | datetime | ✓ | レコード作成日時 | `2026-05-24T14:30:00` |
| 13 | `updated_at` | datetime | ✓ | 最終更新日時 | `2026-05-24T14:30:00` |

## 派生指標(集計時に計算)

- `year`, `month`, `quarter` = `finish_date` から導出
- 月別冊数、月別ページ数、累計、著者別集計

## 不整合の扱い

- `finish_date` は books/read.json の `created_at` を採用(読了時刻 ≈ 読了日)
- `pages` 不明 → NULL 許容、グラフ集計時は除外
- `isbn` Amazon URL がなければ NULL、OpenBD 補完もスキップ
- 感想未投稿の本(全 164冊中 1冊)は `content` が NULL

## 重複検知

`title` + `author` + `finish_date` の 3 項目一致を重複と見なす。
ETL CLI でこのキーで upsert する。

## 意図的に除外した項目(参考)

過去の20カラム案から削除した理由:

| 削除項目 | 削除理由 |
|---|---|
| `rating` | bookmeter に星評価の概念がない |
| `nice_count` / `image_url` / `bookcase_names` | リーン化のため(将来必要なら再導入) |
| `start_date` | bookmeter に読み始め日の記録機能なし |
| `purchased_date` / `purchased_price` | bookmeter の管轄外、手動入力前提だが非現実的 |
| `format`(紙/電子) | API では取れない、手動運用しない |
| `is_reread` | bookmeter で同じ本を複数回登録するだけで表現可能 |
