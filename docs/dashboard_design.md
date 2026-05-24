# Data Studio ダッシュボード設計

book-analytics の Data Studio(旧 Looker Studio、日本: データポータル)ダッシュボード仕様。

## 接続

1. https://lookerstudio.google.com (リダイレクトで Data Studio に遷移)
2. 「空のレポート」 → データソース「Google Sheets」
3. `book-analytics-records` の `books` シートを選択
4. フィールド型を確認/修正:
   - `finish_date`: 日付
   - `pages`, `published_year`, `id`: 数値
   - その他: テキスト

## ページ構成(2ページ)

### Page 1: 月別サマリー(メイン)

| 配置 | チャート | 設定 |
|---|---|---|
| 上段 | スコアカード × 3 | 累計冊数 / 累計ページ数 / 今年冊数 |
| 中段左 | 縦棒グラフ | X: 月(`finish_date`), Y: 冊数 [COUNT]。期間: 直近2年 |
| 中段右 | 縦棒グラフ | X: 月, Y: SUM(`pages`)。期間: 直近2年 |
| 下段 | 折れ線グラフ | 年別累計推移(計算フィールド: 累積冊数) |

### Page 2: 著者・出版社

| 配置 | チャート |
|---|---|
| 左 | 横棒グラフ: 著者ランキング Top10(COUNT by `author`) |
| 右 | 横棒グラフ: 出版社別冊数 Top10(COUNT by `publisher`) |
| 下 | テーブル: 著者別の冊数 / ページ数合計 |

## 計算フィールド例

```
読了年        = YEAR(finish_date)
読了月        = MONTH(finish_date)
読了年月      = FORMAT_DATETIME("%Y-%m", finish_date)
今年読了      = IF(YEAR(finish_date) = YEAR(TODAY()), 1, 0)
```

## フィルタコントロール

- 期間フィルタ(`finish_date` 範囲スライダ)
- 著者チップ
- 出版社チップ

## 共有設定

1. レポート右上の「共有」 → 「リンクを取得」
2. 「リンクを知っている全員」 → 「閲覧者」で公開
3. URL を README に追記(任意)

## スマホ対応

- レポートは Data Studio の標準でレスポンシブ
- Data Studio モバイルアプリ(iOS/Android)からも閲覧可能
- 各チャートを大きめに、テキスト最小 16px 推奨

## 自動更新

- Sheets を更新すると Data Studio は数分以内に自動反映
- 手動更新: レポート右上の「データを更新」
- 完全自動化: GitLab CI Scheduled Pipelines で定期スクレイピング+アップロード
