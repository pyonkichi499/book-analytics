"""読書メーター JSON API パーサのテスト."""

import json
from datetime import date
from pathlib import Path

from book_analytics.scraper import (
    attach_review_content,
    isbn10_to_isbn13,
    parse_read_book,
    parse_review,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _load_json(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


# ---------- parse_read_book ----------


def test_parse_read_bookはタイトルと著者を抽出する() -> None:
    data = _load_json("bookmeter_books_read_page1.json")
    book = parse_read_book(data["resources"][0])
    assert book.title == "君のクイズ"
    assert book.author == "小川 哲"


def test_parse_read_bookは読了日をdate型に変換する() -> None:
    data = _load_json("bookmeter_books_read_page1.json")
    book = parse_read_book(data["resources"][0])
    assert book.finish_date == date(2026, 5, 18)


def test_parse_read_bookはページ数を整数で取得する() -> None:
    data = _load_json("bookmeter_books_read_page1.json")
    book = parse_read_book(data["resources"][0])
    assert book.pages == 192


def test_parse_read_bookはAmazon_URLからISBN13を生成する() -> None:
    data = _load_json("bookmeter_books_read_page1.json")
    book = parse_read_book(data["resources"][0])
    # ISBN-10: 4022518375 → ISBN-13: 9784022518378
    assert book.isbn == "9784022518378"


def test_parse_read_bookはbookmeter_urlを絶対パスで生成する() -> None:
    data = _load_json("bookmeter_books_read_page1.json")
    book = parse_read_book(data["resources"][0])
    assert book.bookmeter_url == "https://bookmeter.com/books/20248400"


def test_parse_read_bookはsourceにbookmeterを設定する() -> None:
    data = _load_json("bookmeter_books_read_page1.json")
    book = parse_read_book(data["resources"][0])
    assert book.source == "bookmeter"


# ---------- parse_review ----------


def test_parse_reviewはbook_idとcontentを抽出する() -> None:
    data = _load_json("bookmeter_reviews_page1.json")
    book_id, content = parse_review(data["resources"][0])
    assert book_id == 20248400
    assert content.startswith("読ませる力はかなり感じた")


def test_parse_reviewはcontentが空でもNoneにしない() -> None:
    resource = {"contents": {"book": {"id": 100}}, "content": ""}
    book_id, content = parse_review(resource)
    assert book_id == 100
    assert content == ""


# ---------- attach_review_content ----------


def test_attach_review_contentは該当感想をBookに紐付ける() -> None:
    book = parse_read_book(_load_json("bookmeter_books_read_page1.json")["resources"][0])
    reviews = {20248400: "感想本文サンプル"}
    merged = attach_review_content(book, 20248400, reviews)
    assert merged.content == "感想本文サンプル"


def test_attach_review_contentは該当なしならcontentを変更しない() -> None:
    book = parse_read_book(_load_json("bookmeter_books_read_page1.json")["resources"][0])
    merged = attach_review_content(book, 99999, {20248400: "別の感想"})
    assert merged.content is None


# ---------- isbn10_to_isbn13 ----------


def test_isbn10_to_isbn13は正しいチェックディジットを計算する() -> None:
    # 君のクイズ ISBN-10: 4022518375
    assert isbn10_to_isbn13("4022518375") == "9784022518378"


def test_isbn10_to_isbn13は不正形式をそのまま返す() -> None:
    assert isbn10_to_isbn13("XYZ") == "XYZ"
    assert isbn10_to_isbn13("12345") == "12345"
