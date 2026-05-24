# book-analytics

> 読書メーターの読書記録を集約・分析するパーソナル読書分析ツール

読書メーター([bookmeter.com](https://bookmeter.com/)) のグラフは直近1ヶ月しか見られないため、
記録を Google Sheets に集約・永続バックアップしつつ、Data Studio(旧 Looker Studio)で長期の読書傾向を可視化します。

## アーキテクチャ

```
[読書メーター JSON API] ──┐
   /users/{id}/books/read.json
   /users/{id}/reviews.json    ├──→ [Python ETL] ──→ [Google Sheets] ──→ [Data Studio]
                                ↓                       (データ原本)       (公開ダッシュボード)
[OpenBD API] ─────────────┘                                                  ↑
   publisher / pubdate 補完                                       PC・スマホ同一URL
```

| レイヤ | 採用技術 |
|---|---|
| データソース | 読書メーター JSON API(認証不要) |
| 書誌補完 | OpenBD |
| データ原本 | Google Sheets |
| 可視化 | Data Studio(旧 Looker Studio、日本: データポータル) |
| ETL/CLI | Python (Rye + Click + pytest + requests) |
| CI/CD | GitLab CI |

## クイックスタート

### 必要環境
- Python 3.12+
- [Rye](https://rye-up.com/)

### セットアップ

```bash
git clone git@gitlab.com:my-dev-study/book-analytics.git
cd book-analytics
rye sync
```

### CLI起動

```bash
rye run book-analytics --help
```

## 開発

```bash
# テスト実行
rye run pytest tests/ -v

# Lint / Format
rye run ruff check src/ tests/
rye run ruff format src/ tests/
```

## ドキュメント

- [セットアップガイド](docs/setup_guide.md)(Python/GCP/Sheets/Data Studio 一式)
- [データモデル](docs/data_model.md)
- [Google Sheets テンプレ仕様](docs/sheets_template.md)
- [Data Studio ダッシュボード設計](docs/dashboard_design.md)
- [開発ダイアリー](devlog/)

## ロードマップ

- **Phase 0** ✅ プロジェクト雛形・データモデル設計
- **Phase 1** ✅ ETL/CLI 雛形 / Google Sheets書き込み / pytest + GitLab CI
- **Phase 1b** 🚧 JSON API ベース ETL 再実装(HTML スクレイパー全廃 + OpenBD 補完)
- **Phase 2** ⏳ Data Studio 接続・ダッシュボード公開(セットアップガイド準備済)

## ライセンス

[MIT](LICENSE.txt)
