# Data Studio ダッシュボード設計

book-analytics の Data Studio(旧 Looker Studio、日本: データポータル)ダッシュボード仕様。

## 接続

1. https://lookerstudio.google.com (リダイレクトで Data Studio に遷移)
2. 「空のレポート」 → データソース「Google Sheets」
3. `book-analytics-records` の `books` シートを選択
4. フィールド型を確認/修正:
   - `finish_date` / `start_date` / `purchased_date`: 日付
   - `pages` / `rating` / `purchased_price` / `published_year`: 数値
   - `is_reread`: テキスト(TRUE/FALSE)
   - その他: テキスト

## ページ構成

### Page 1: 月別サマリー(メインダッシュボード)

| 配置 | チャート | 設定 |
|---|---|---|
| 上段 | スコアカード × 4 | 累計冊数 / 累計ページ数 / 今年冊数 / 今年ページ数 |
| 中段左 | 縦棒グラフ | X: 月(`finish_date`), Y: 冊数 [COUNT]。期間: 直近2年 |
| 中段右 | 縦棒グラフ | X: 月, Y: SUM(`pages`)。期間: 直近2年 |
| 下段 | 折れ線グラフ | 月別累計推移(計算フィールド: 累積冊数) |

### Page 2: 著者・ジャンル

| 配置 | チャート |
|---|---|
| 左 | 横棒グラフ: 著者ランキング Top10(COUNT by `author`) |
| 右 | 円グラフ: ジャンル分布(COUNT by `genre`) |
| 下 | テーブル: 著者別の冊数 / ページ数合計 / 平均評価 |

### Page 3: 評価・読書ペース

| 配置 | チャート |
|---|---|
| 左 | ヒストグラム: 評価分布(`rating` 1-5) |
| 右 | 散布図: `pages` × `読了日数` |
| 下 | カレンダーヒートマップ: 読了日(GitHub の草風) |

## 計算フィールド例

```
読了年        = YEAR(finish_date)
読了月        = MONTH(finish_date)
読了年月      = FORMAT_DATETIME("%Y-%m", finish_date)
読了日数      = DATE_DIFF(finish_date, start_date)
ページ数/日   = pages / NULLIF(読了日数, 0)
今年読了      = IF(YEAR(finish_date) = YEAR(TODAY()), 1, 0)
```

## フィルタコントロール

- 期間フィルタ(`finish_date` 範囲スライダ)
- ジャンルチップ
- 評価チップ
- フォーマット(紙 / 電子 / オーディオ)
- 再読フラグ

## 共有設定

1. レポート右上の「共有」 → 「リンクを取得」
2. 「リンクを知っている全員」 → 「閲覧者」で公開
3. URL を README に追記してポートフォリオ化

## スマホ対応

- レポートは Data Studio の標準でレスポンシブ
- Data Studio モバイルアプリ(iOS/Android)からも閲覧可能
- 各チャートを大きめに、テキスト最小 16px 推奨

## 自動更新

- Sheets を更新すると Data Studio は数分以内に自動反映
- 手動更新: レポート右上の「データを更新」
- 完全自動化: GitLab CI Scheduled Pipelines で毎週スクレイピング+アップロード
