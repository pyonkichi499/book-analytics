# book-analytics

> 読書メーターの読書記録を集約・分析するパーソナル読書分析ツール

読書メーター([bookmeter.com](https://bookmeter.com/)) のグラフは直近1ヶ月しか見られないため、
記録を Google Sheets に集約・永続バックアップしつつ、Data Studio(旧 Looker Studio)で長期の読書傾向を可視化します。

## アーキテクチャ

```
                          (スクレイピング: Python CLI)
[読書メーター] ─────────────────────────────────┐
                                                 ↓
                                          ┌─ Google Sheets ─┐
[スマホ/PC 手動入力] ───────────────────→ │  (データ原本)   │
                                          └────────┬────────┘
                                                   ↓ 直結
                                            Data Studio
                                          (公開ダッシュボード)
                                                   ↑
                                        PC・スマホ同一URL
```

| レイヤ | 採用技術 |
|---|---|
| データ原本 | Google Sheets |
| 可視化 | Data Studio(旧 Looker Studio、日本: データポータル) |
| ETL/CLI | Python (Rye + Click + pytest) |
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
- **Phase 1** ✅ 読書メーター取込CLI / Google Sheets書き込みCLI / pytest+GitLab CI
- **Phase 2** 🚧 Data Studio 接続・ダッシュボード公開(セットアップガイド準備済)
- **Phase 3** ⏳ ポートフォリオ仕上げ

## ライセンス

[MIT](LICENSE.txt)
