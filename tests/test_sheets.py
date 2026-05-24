"""Google Sheets クライアントの純粋関数のテスト.

`SheetsClient` 本体は実 gspread を必要とするためここではテスト対象外
(integration test で扱う想定).
"""

from datetime import date, datetime

from book_analytics.models import Book
from book_analytics.sheets import BOOK_COLUMNS, _book_to_row, _record_key, _to_cell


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


def test_book_to_rowは20カラム順序で値を返す() -> None:
    book = Book(
        title="テスト",
        author="著者A",
        finish_date=date(2026, 5, 24),
        source="bookmeter",
        created_at=datetime(2026, 5, 24, 14, 30),
        updated_at=datetime(2026, 5, 24, 14, 30),
    )
    row = _book_to_row(book, 1)
    assert len(row) == len(BOOK_COLUMNS) == 20
    assert row[BOOK_COLUMNS.index("id")] == 1
    assert row[BOOK_COLUMNS.index("title")] == "テスト"
    assert row[BOOK_COLUMNS.index("author")] == "著者A"
    assert row[BOOK_COLUMNS.index("finish_date")] == "2026-05-24"
    assert row[BOOK_COLUMNS.index("source")] == "bookmeter"


def test_record_keyは3項目タプルを返す() -> None:
    record = {"title": "本A", "author": "著者X", "finish_date": "2026-05-24"}
    assert _record_key(record) == ("本A", "著者X", "2026-05-24")


def test_record_keyはfinish_dateが空の場合Noneを返す() -> None:
    record = {"title": "本A", "author": "著者X", "finish_date": ""}
    assert _record_key(record) == ("本A", "著者X", None)
