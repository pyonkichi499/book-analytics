"""Book モデルのテスト."""

from datetime import date

from book_analytics.models import Book


def test_Bookは必須フィールドのみで作成できる() -> None:
    book = Book(title="テスト", author="著者A")
    assert book.title == "テスト"
    assert book.author == "著者A"
    assert book.source == "bookmeter"
    assert book.content is None
    assert book.isbn is None


def test_Bookのunique_keyはタイトル著者読了日のタプルを返す() -> None:
    book = Book(title="本A", author="著者X", finish_date=date(2026, 5, 24))
    assert book.unique_key == ("本A", "著者X", "2026-05-24")


def test_Bookのunique_keyはfinish_dateがNoneでも動作する() -> None:
    book = Book(title="本A", author="著者X")
    assert book.unique_key == ("本A", "著者X", None)


def test_Bookのunique_keyはtitleとauthorの前後空白を除去する() -> None:
    book = Book(title="  本A  ", author=" 著者X ", finish_date=date(2026, 5, 24))
    assert book.unique_key == ("本A", "著者X", "2026-05-24")
