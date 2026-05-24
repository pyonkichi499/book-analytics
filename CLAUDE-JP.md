# CLAUDE.md — book-analytics プロジェクト指示

## プロジェクト概要
読書メーター(bookmeter.com)の読書記録を Google Sheets に集約し、
Data Studio(旧 Looker Studio)で長期の読書傾向を可視化するパーソナル分析ツール。

## アーキテクチャ
- データ原本: Google Sheets
- 可視化: Data Studio(旧 Looker Studio、日本: データポータル)
- ETL/CLI: Python (Rye + Click + pytest)
- CI/CD: GitLab CI

詳細は [README.md](README.md) を参照。

## 開発ルール

### コードスタイル
- Python 3.12+、型ヒント必須(グローバル CLAUDE.md 準拠)
- 4スペースインデント
- Ruff で lint/format(`rye run ruff check/format`)
- 行長 100文字

### テスト
- テストメソッド名は日本語: `test_{シナリオ名}` 形式
  - 例: `test_ユーザーが存在しない場合はエラーを返す`
- TDD: 失敗するテスト → 実装 → リファクタ
- コミット前に `rye run pytest tests/ -v`

### コミット
- 機能ごとに小さくコミット
- メッセージは日本語可
- コミット前に `ccusage` でトークン使用量確認、devlog 更新

### 開発ダイアリー
- 形式: `devlog/YYYY-MM-DD.md`
- テンプレートは `devlog/README.md`

## スクレイピング配慮事項
- 読書メーターへのアクセスはレート制御(1リクエスト/秒以下)
- 自分のアカウントの自分の記録のみ取得
- 利用規約・robots.txt 遵守
- 認証情報は環境変数(.env)管理、コミットしない

## 機密情報
- Google サービスアカウントキー: `credentials/*.json`(.gitignore済み)
- 読書メーター認証: 環境変数 `BOOKMETER_USERNAME` / `BOOKMETER_PASSWORD`

## 言語
- 日本語でやり取り
- コード識別子は英語、コメント・docstring・テスト名は日本語可

## 対応ファイル
英語版は [CLAUDE.md](CLAUDE.md)。常に同期させること。
