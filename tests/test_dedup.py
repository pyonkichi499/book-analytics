"""重複検知キーと日付正規化のテスト."""

from datetime import date, datetime

import pytest

from book_analytics.dedup import dedup_key, normalize_date_iso
from book_analytics.models import Book
from book_analytics.sheets import _record_key

_SHEETS_EPOCH = date(1899, 12, 30)
_TARGET = date(2026, 5, 18)
_SERIAL = (_TARGET - _SHEETS_EPOCH).days


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2026-05-18", "2026-05-18"),
        ("2026/05/18", "2026-05-18"),
        ("2026/5/18", "2026-05-18"),
        ("2026-05-18 00:00:00", "2026-05-18"),
        ("2026-05-18T00:00:00", "2026-05-18"),
        (_SERIAL, "2026-05-18"),
        (float(_SERIAL), "2026-05-18"),
        (str(_SERIAL), "2026-05-18"),
        ("2026年5月18日", "2026-05-18"),
        (date(2026, 5, 18), "2026-05-18"),
        (datetime(2026, 5, 18, 0, 0, 0), "2026-05-18"),
        (None, None),
        ("", None),
    ],
)
def test_normalize_date_isoはSheets由来の多様な表現をISOに統一する(
    value: object,
    expected: str | None,
) -> None:
    assert normalize_date_iso(value) == expected


def test_dedup_keyはtitleとauthorの前後空白を除去する() -> None:
    key = dedup_key("  本A  ", " 著者X ", date(2026, 5, 18))
    assert key == ("本A", "著者X", "2026-05-18")


@pytest.mark.parametrize(
    "finish_date_value",
    [
        "2026-05-18",
        "2026/05/18",
        "2026-05-18 00:00:00",
        _SERIAL,
        float(_SERIAL),
        str(_SERIAL),
        "2026年5月18日",
    ],
)
def test_record_keyとBook_unique_keyは同一正規化で一致する(finish_date_value: object) -> None:
    book = Book(title="本A", author="著者X", finish_date=date(2026, 5, 18))
    record = {"title": "本A", "author": "著者X", "finish_date": finish_date_value}
    assert _record_key(record) == book.unique_key


def test_record_keyとBook_unique_keyは空白付きtitleでも一致する() -> None:
    book = Book(title="  本A  ", author=" 著者X ", finish_date=date(2026, 5, 18))
    record = {"title": "  本A  ", "author": " 著者X ", "finish_date": "2026/05/18"}
    assert _record_key(record) == book.unique_key
