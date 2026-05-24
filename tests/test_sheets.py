"""Google Sheets クライアントの純粋関数のテスト.

`SheetsClient` の認証ロジックは外部接続を伴うため、認証方式の引数バリデーション
(両方/未指定でエラー)のみテストする。
"""

from datetime import date, datetime

import pytest

from book_analytics.models import Book
from book_analytics.sheets import (
    BOOK_COLUMNS,
    SheetsClient,
    _book_to_row,
    _record_key,
    _to_cell,
)


def test_BOOK_COLUMNSは13カラム() -> None:
    assert len(BOOK_COLUMNS) == 13


def test_to_cellは日付をISO8601文字列に変換する() -> None:
    assert _to_cell(date(2026, 5, 24)) == "2026-05-24"


def test_to_cellはdatetimeをISO8601文字列に変換する() -> None:
    dt = datetime(2026, 5, 24, 14, 30)
    assert _to_cell(dt).startswith("2026-05-24T14:30")


def test_to_cellはTrueをTRUE文字列に変換する() -> None:
    assert _to_cell(True) == "TRUE"
    assert _to_cell(False) == "FALSE"


def test_to_cellはNoneを空文字列に変換する() -> None:
    assert _to_cell(None) == ""


def test_to_cellは他の型をそのまま返す() -> None:
    assert _to_cell(42) == 42
    assert _to_cell("hello") == "hello"


def test_book_to_rowは13カラム順序で値を返す() -> None:
    book = Book(
        title="君のクイズ",
        author="小川 哲",
        pages=192,
        isbn="9784022518378",
        publisher="朝日新聞出版",
        published_year=2022,
        finish_date=date(2026, 5, 18),
        content="読ませる力はかなり感じた",
        bookmeter_url="https://bookmeter.com/books/20248400",
        source="bookmeter",
        created_at=datetime(2026, 5, 24, 14, 30),
        updated_at=datetime(2026, 5, 24, 14, 30),
    )
    row = _book_to_row(book, 1)
    assert len(row) == 13
    assert row[BOOK_COLUMNS.index("id")] == 1
    assert row[BOOK_COLUMNS.index("title")] == "君のクイズ"
    assert row[BOOK_COLUMNS.index("author")] == "小川 哲"
    assert row[BOOK_COLUMNS.index("pages")] == 192
    assert row[BOOK_COLUMNS.index("isbn")] == "9784022518378"
    assert row[BOOK_COLUMNS.index("publisher")] == "朝日新聞出版"
    assert row[BOOK_COLUMNS.index("published_year")] == 2022
    assert row[BOOK_COLUMNS.index("finish_date")] == "2026-05-18"
    assert row[BOOK_COLUMNS.index("content")] == "読ませる力はかなり感じた"
    assert row[BOOK_COLUMNS.index("source")] == "bookmeter"


def test_record_keyは3項目タプルを返す() -> None:
    record = {"title": "本A", "author": "著者X", "finish_date": "2026-05-24"}
    assert _record_key(record) == ("本A", "著者X", "2026-05-24")


def test_record_keyはfinish_dateが空の場合Noneを返す() -> None:
    record = {"title": "本A", "author": "著者X", "finish_date": ""}
    assert _record_key(record) == ("本A", "著者X", None)


def test_SheetsClientは認証方式未指定でエラー() -> None:
    with pytest.raises(ValueError, match="Either credentials_path or oauth_client_path"):
        SheetsClient("test-spreadsheet")


def test_SheetsClientは認証方式両方指定でエラー() -> None:
    with pytest.raises(ValueError, match="Specify only one"):
        SheetsClient(
            "test-spreadsheet",
            credentials_path="/dev/null/sa.json",
            oauth_client_path="/dev/null/oauth.json",
        )
