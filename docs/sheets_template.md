# Google Sheets テンプレ仕様

book-analytics の入力先となる Google Sheets の構造仕様。
`docs/data_model.md` の `books` テーブル定義に対応。

## 構成

- Spreadsheet: `book-analytics-records`
- Sheet: `books` (1シートのみ、Phase 1 段階)

## ヘッダ行(1行目)

```
id | title | author | pages | isbn | publisher | published_year | genre | start_date | finish_date | rating | format | purchased_date | purchased_price | is_reread | memo | bookmeter_url | source | created_at | updated_at
```

## データ検証(Sheets の「データ検証」機能)

| 列 | 検証ルール |
|---|---|
| `pages` | 数値 > 0 |
| `published_year` | 数値 1500-2100 |
| `start_date` / `finish_date` / `purchased_date` | 日付 |
| `rating` | リスト: 1, 2, 3, 4, 5, (空) |
| `format` | リスト: 紙, 電子, オーディオ |
| `is_reread` | チェックボックス |
| `source` | リスト: bookmeter, manual |

## 列幅・書式

- `title`, `author`, `memo`: 折り返し表示
- 日付列: 書式 `YYYY-MM-DD`
- 数値列: 右寄せ

## 並び替え・フィルタ

- デフォルトソート: `finish_date` 降順
- フィルタビュー候補: 「直近1年」「今年」「未評価」「再読のみ」

## 名前付き範囲(Data Studio 連携用)

- `books_all` = `books!A1:T` (全列、Data Studio から参照)

## 編集権限

- 自分: 編集権限
- ETL 用サービスアカウント: 編集権限(`service_account@xxx.iam.gserviceaccount.com`)
- 公開時 Data Studio: 閲覧のみ(リンク共有 or サービスアカウント経由)

## 初期化手順

1. Google ドライブで新規スプレッドシート作成、名前を `book-analytics-records` に
2. シート名を `Sheet1` → `books` にリネーム
3. 1行目に上記ヘッダを貼り付け(列順厳守)
4. 各列にデータ検証ルール適用
5. 列幅・書式調整
6. (Phase 1)サービスアカウントを発行し編集権限付与
7. (Phase 2)Data Studio に接続

## サンプル行

```csv
1,"7つの習慣","スティーブン・R・コヴィー",560,9784863940246,キングベアー出版,2013,"自己啓発;ビジネス",2026-04-15,2026-05-10,5,紙,2026-04-01,2200,FALSE,"刺さるフレーズが多かった",https://bookmeter.com/books/4895030,manual,2026-05-24T14:30:00,2026-05-24T14:30:00
```

## 将来拡張時の方針

- 1万行を超えたら別シート(年単位など)に分割検討
- `reading_sessions`(日別読書ログ)を追加する場合は別シート `sessions` を新設
