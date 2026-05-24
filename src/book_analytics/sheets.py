"""Google Sheets への読み書きクライアント.

サービスアカウント認証で gspread 経由でアクセス.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

import gspread
from google.oauth2.service_account import Credentials

from book_analytics.models import Book

logger = logging.getLogger(__name__)

DEFAULT_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.file",
]

# docs/data_model.md の books カラム順序(Sheets 1行目のヘッダに対応)
BOOK_COLUMNS: list[str] = [
    "id",
    "title",
    "author",
    "pages",
    "isbn",
    "publisher",
    "published_year",
    "genre",
    "start_date",
    "finish_date",
    "rating",
    "format",
    "purchased_date",
    "purchased_price",
    "is_reread",
    "memo",
    "bookmeter_url",
    "source",
    "created_at",
    "updated_at",
]


class SheetsClient:
    """Google Sheets の books シートへの読み書きクライアント."""

    def __init__(
        self,
        spreadsheet_name: str,
        credentials_path: str | Path,
        sheet_name: str = "books",
    ) -> None:
        self.spreadsheet_name = spreadsheet_name
        self.sheet_name = sheet_name
        creds = Credentials.from_service_account_file(str(credentials_path), scopes=DEFAULT_SCOPES)
        self._client = gspread.authorize(creds)
        self._worksheet = self._client.open(spreadsheet_name).worksheet(sheet_name)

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
