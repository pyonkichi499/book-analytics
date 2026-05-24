# データモデル

book-analytics で記録する読書データの構造定義。

## 設計方針
- ゴール: 過去傾向分析 + 永続バックアップ
- 200冊超の蓄積を扱う
- 読書メーターのバックアップを兼ねるため拡張寄り

## テーブル: `books`

1冊1レコード。Google Sheets では1シート=このテーブル。

| カラム | 型 | 必須 | 説明 | 例 |
|---|---|---|---|---|
| `id` | int | ✓ | 連番(Sheets では行番号 - 1) | `1` |
| `title` | string | ✓ | 書名 | `"7つの習慣"` |
| `author` | string | ✓ | 著者(複数の場合は `;` 区切り) | `"スティーブン・R・コヴィー"` |
| `pages` | int |  | 総ページ数 | `560` |
| `isbn` | string |  | ISBN-13(なければISBN-10) | `"9784863940246"` |
| `publisher` | string |  | 出版社 | `"キングベアー出版"` |
| `published_year` | int |  | 出版年 | `2013` |
| `genre` | string |  | ジャンル/タグ(複数は `;` 区切り) | `"自己啓発;ビジネス"` |
| `start_date` | date |  | 読み始め日(YYYY-MM-DD) | `2026-04-15` |
| `finish_date` | date | ✓ | 読了日(YYYY-MM-DD) | `2026-05-10` |
| `rating` | int |  | 評価(1-5) | `5` |
| `format` | string |  | 紙/電子/オーディオ | `"紙"` |
| `purchased_date` | date |  | 購入日 | `2026-04-01` |
| `purchased_price` | int |  | 購入価格(円) | `2200` |
| `is_reread` | bool |  | 再読フラグ | `FALSE` |
| `memo` | string |  | 感想メモ(数十〜数百字) | `"…"` |
| `bookmeter_url` | string |  | 読書メーターURL | `"https://bookmeter.com/books/..."` |
| `source` | string | ✓ | データ取得元(`bookmeter` / `manual`) | `"bookmeter"` |
| `created_at` | datetime | ✓ | レコード作成日時 | `2026-05-24T14:30:00` |
| `updated_at` | datetime | ✓ | 最終更新日時 | `2026-05-24T14:30:00` |

### 派生指標(集計時に計算)

- `reading_days` = `finish_date - start_date`
- `pages_per_day` = `pages / reading_days`
- `year`, `month`, `quarter` = `finish_date` から導出

## 派生テーブル(将来検討)

将来 SQLite/BigQuery 等に投入する場合のリレーション例:

- `authors`: id, name(著者の正規化)
- `genres`: id, name(タグの正規化)
- `books_authors`: book_id, author_id(多対多)
- `books_genres`: book_id, genre_id(多対多)
- `reading_sessions`: id, book_id, date, pages_read(日別の読書ログ、将来拡張)

Phase 1 では `books` シングルテーブルで運用。

## 不整合の扱い

- `finish_date` 必須だが、`start_date` は不明なケースあり(過去データ移行時など) → NULL許容
- `pages` 不明 → NULL許容、グラフ集計時は除外
- `rating` 0 または空 = 未評価扱い

## バリデーション

入力時の主なルール(Sheets のデータ検証で実装):

- `finish_date` <= 今日
- `start_date` <= `finish_date`(両方ある場合)
- `pages` > 0
- `rating` ∈ {1,2,3,4,5} または空
- `format` ∈ {紙, 電子, オーディオ}
- `is_reread` ∈ {TRUE, FALSE}

## 重複検知

`title` + `author` + `finish_date` の3項目一致を重複と見なす(再読は `is_reread=TRUE` で区別)。
ETL CLI でこの3項目をキーに upsert する。
