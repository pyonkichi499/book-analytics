"""Google Sheets クライアントの純粋関数のテスト.

`SheetsClient` の認証ロジックは外部接続を伴うため、認証方式の引数バリデーション
(両方/未指定でエラー)のみテストする。
"""

from datetime import date, datetime

import pytest

from book_analytics.models import Book
from book_analytics.sheets import (
    _LAST_COL,
    BOOK_COLUMNS,
    SheetsClient,
    _book_to_row,
    _build_update_row,
    _col_letter,
    _needs_update,
    _normalize_record,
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


def test_record_keyはSheets日付スラッシュ形式をISO正規化する() -> None:
    record = {"title": "本A", "author": "著者X", "finish_date": "2026/05/18"}
    assert _record_key(record) == ("本A", "著者X", "2026-05-18")


def test_record_keyはタイトルと著者の前後空白を除去する() -> None:
    record = {"title": "  本A  ", "author": " 著者X ", "finish_date": "2026-05-18"}
    assert _record_key(record) == ("本A", "著者X", "2026-05-18")


def test_normalize_recordは日本語ヘッダを英語カラム名に変換する() -> None:
    raw = {
        "ID": 1,
        "書名": "本A",
        "著者": "著者X",
        "ページ数": 192,
        "ISBN": 9784022518378,
        "出版社": "出版社A",
        "出版年": 2022,
        "読了日": "2026/05/18",
        "感想": "感想A",
        "読書メーターURL": "https://bookmeter.com/books/1",
        "取得元": "bookmeter",
        "作成日時": "2026-05-20T10:00:00",
        "更新日時": "2026-05-20T10:00:00",
    }
    rec = _normalize_record(raw)
    assert rec["title"] == "本A"
    assert rec["finish_date"] == "2026/05/18"
    assert rec["isbn"] == "9784022518378"
    assert _record_key(rec) == ("本A", "著者X", "2026-05-18")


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


# ---------- 更新検知 ----------


def _sample_book(content: str | None = "感想A") -> Book:
    return Book(
        title="本A",
        author="著者X",
        pages=192,
        isbn="9784022518378",
        publisher="出版社A",
        published_year=2022,
        finish_date=date(2026, 5, 18),
        content=content,
        bookmeter_url="https://bookmeter.com/books/12345",
        source="bookmeter",
        created_at=datetime(2026, 5, 24, 14, 30),
        updated_at=datetime(2026, 5, 24, 14, 30),
    )


def _sample_existing(content: str = "感想A") -> dict:
    return {
        "id": 5,
        "title": "本A",
        "author": "著者X",
        "pages": 192,
        "isbn": "9784022518378",
        "publisher": "出版社A",
        "published_year": 2022,
        "finish_date": "2026-05-18",
        "content": content,
        "bookmeter_url": "https://bookmeter.com/books/12345",
        "source": "bookmeter",
        "created_at": "2026-05-20T10:00:00",
        "updated_at": "2026-05-20T10:00:00",
    }


def test_needs_updateは全フィールド一致でFalse() -> None:
    assert _needs_update(_sample_existing(), _sample_book()) is False


def test_needs_updateは感想差分でTrue() -> None:
    assert _needs_update(_sample_existing("古い感想"), _sample_book("新しい感想")) is True


def test_needs_updateはpublisher差分でTrue() -> None:
    existing = _sample_existing()
    existing["publisher"] = "別の出版社"
    assert _needs_update(existing, _sample_book()) is True


def test_needs_updateはupdated_at差分は無視してFalse() -> None:
    existing = _sample_existing()
    existing["updated_at"] = "1900-01-01T00:00:00"
    assert _needs_update(existing, _sample_book()) is False


def test_build_update_rowはidとcreated_atを保持する() -> None:
    existing = _sample_existing()
    row = _build_update_row(existing, _sample_book("更新後の感想"))
    assert row[BOOK_COLUMNS.index("id")] == 5  # 既存 id 保持
    assert row[BOOK_COLUMNS.index("created_at")] == "2026-05-20T10:00:00"
    assert row[BOOK_COLUMNS.index("content")] == "更新後の感想"
    # updated_at は now で書き換わってる(空でない、created_at と違う)
    assert row[BOOK_COLUMNS.index("updated_at")] != "2026-05-20T10:00:00"
    assert row[BOOK_COLUMNS.index("updated_at")] != ""


def test_col_letterは正しい列レターを返す() -> None:
    assert _col_letter(1) == "A"
    assert _col_letter(13) == "M"
    assert _col_letter(26) == "Z"
    assert _col_letter(27) == "AA"


def test_LAST_COLは13カラム目のMを指す() -> None:
    assert _LAST_COL == "M"
