"""Google Sheets への読み書きクライアント.

認証方式は2系統サポート(排他):
- credentials_path: サービスアカウント鍵 JSON、または Workload Identity Federation の
  external_account credential config JSON。`google.auth.load_credentials_from_file`
  が内容(`type` フィールド)を見て自動判別。
- oauth_client_path: OAuth ユーザー認証(ローカル個人利用向け、初回ブラウザ認証)
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

import gspread
from google.auth import load_credentials_from_file

from book_analytics.models import Book

logger = logging.getLogger(__name__)

DEFAULT_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    # drive (full) を使う理由:
    # drive.file は「アプリが作成した or Picker UI で開いたファイル」だけ見える per-app scope。
    # SA に共有しただけのファイルは検索に出ないため client.open(name) が SpreadsheetNotFound。
    # 共有された Sheets を名前で開けるよう、Drive 全アクセスに広げる。
    "https://www.googleapis.com/auth/drive",
]

DEFAULT_OAUTH_TOKEN_PATH = Path("credentials/authorized_user.json")

# docs/data_model.md の books カラム順序(Sheets 1行目のヘッダに対応)
BOOK_COLUMNS: list[str] = [
    "id",
    "title",
    "author",
    "pages",
    "isbn",
    "publisher",
    "published_year",
    "finish_date",
    "content",
    "bookmeter_url",
    "source",
    "created_at",
    "updated_at",
]


class SheetsClient:
    """Google Sheets の books シートへの読み書きクライアント.

    `credentials_path`(SA鍵 or WIF cred config) か `oauth_client_path` の
    どちらか1つを指定する。両方/両方未指定は ValueError。
    """

    def __init__(
        self,
        spreadsheet_name: str,
        *,
        credentials_path: str | Path | None = None,
        oauth_client_path: str | Path | None = None,
        oauth_token_path: str | Path = DEFAULT_OAUTH_TOKEN_PATH,
        sheet_name: str = "books",
    ) -> None:
        if not credentials_path and not oauth_client_path:
            raise ValueError("Either credentials_path or oauth_client_path must be specified")
        if credentials_path and oauth_client_path:
            raise ValueError("Specify only one of credentials_path or oauth_client_path")

        self.spreadsheet_name = spreadsheet_name
        self.sheet_name = sheet_name
        self._client = self._build_client(credentials_path, oauth_client_path, oauth_token_path)
        self._worksheet = self._client.open(spreadsheet_name).worksheet(sheet_name)

    @staticmethod
    def _build_client(
        credentials_path: str | Path | None,
        oauth_client_path: str | Path | None,
        oauth_token_path: str | Path,
    ) -> gspread.Client:
        if credentials_path:
            # SA鍵 JSON / WIF external_account JSON のどちらも load_credentials_from_file が
            # `type` フィールドで自動判別する。プロジェクトIDは JSON 内に含まれるため
            # CLI から明示指定する必要はない(SA 方式は project_id フィールド、
            # WIF 方式は service_account_impersonation_url の SA email に含まれる)。
            logger.info("Authenticating via credentials file: %s", credentials_path)
            creds, _ = load_credentials_from_file(str(credentials_path), scopes=DEFAULT_SCOPES)
            return gspread.authorize(creds)
        assert oauth_client_path is not None  # for type checker
        token_path = Path(oauth_token_path)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        logger.info(
            "Authenticating with OAuth client: %s (token cache: %s)",
            oauth_client_path,
            token_path,
        )
        return gspread.oauth(
            credentials_filename=str(oauth_client_path),
            authorized_user_filename=str(token_path),
            scopes=DEFAULT_SCOPES,
        )

    def list_books(self) -> list[dict[str, Any]]:
        """全レコードを dict のリストで取得."""
        return self._worksheet.get_all_records()

    def append_books(self, books: Iterable[Book]) -> int:
        """新規 Book を末尾に追記。重複は title+author+finish_date でスキップ.

        Returns: 追加した件数.
        """
        existing_keys = {_record_key(rec) for rec in self.list_books()}
        new_rows: list[list[Any]] = []
        next_id = self._next_id()
        for book in books:
            if book.unique_key in existing_keys:
                continue
            row = _book_to_row(book, next_id)
            new_rows.append(row)
            next_id += 1
        if new_rows:
            self._worksheet.append_rows(new_rows, value_input_option="USER_ENTERED")
        return len(new_rows)

    def _next_id(self) -> int:
        records = self.list_books()
        if not records:
            return 1
        return max(int(r.get("id", 0) or 0) for r in records) + 1


def _record_key(record: dict[str, Any]) -> tuple[str, str, str | None]:
    """既存レコードから (title, author, finish_date_iso) キーを抽出."""
    finish_raw = record.get("finish_date")
    finish_str = str(finish_raw) if finish_raw else None
    return (str(record.get("title", "")), str(record.get("author", "")), finish_str)


def _book_to_row(book: Book, book_id: int) -> list[Any]:
    """Book を Sheets の1行(BOOK_COLUMNS 順序)に変換."""
    d = asdict(book)
    d["id"] = book_id
    return [_to_cell(d.get(col)) for col in BOOK_COLUMNS]


def _to_cell(value: Any) -> Any:
    """Sheets セル値への正規化(date→ISO文字列、bool→TRUE/FALSE、None→空文字列)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value
