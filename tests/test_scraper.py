"""読書メーター スクレイパーのテスト."""

from pathlib import Path

from book_analytics.scraper import parse_book_list

FIXTURES = Path(__file__).parent / "fixtures"


def _load_fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parse_book_listは2冊を抽出できる() -> None:
    html = _load_fixture("bookmeter_books_page.html")
    books = list(parse_book_list(html))
    assert len(books) == 2


def test_parse_book_listは書名をimgのalt属性から取得する() -> None:
    html = _load_fixture("bookmeter_books_page.html")
    books = list(parse_book_list(html))
    assert books[0].title == "テスト書名1"
    assert books[1].title == "テスト書名2"


def test_parse_book_listは複数著者をセミコロン区切りで連結する() -> None:
    html = _load_fixture("bookmeter_books_page.html")
    books = list(parse_book_list(html))
    assert books[0].author == "著者A;著者B"
    assert books[1].author == "著者C"


def test_parse_book_listは読書メーターURLを絶対パスで生成する() -> None:
    html = _load_fixture("bookmeter_books_page.html")
    books = list(parse_book_list(html))
    assert books[0].bookmeter_url == "https://bookmeter.com/books/12345"
    assert books[1].bookmeter_url == "https://bookmeter.com/books/67890"


def test_parse_book_listは空ページに対して空リストを返す() -> None:
    html = _load_fixture("bookmeter_empty_page.html")
    books = list(parse_book_list(html))
    assert books == []


def test_parse_book_listはsourceフィールドにbookmeterを設定する() -> None:
    html = _load_fixture("bookmeter_books_page.html")
    books = list(parse_book_list(html))
    assert all(b.source == "bookmeter" for b in books)
