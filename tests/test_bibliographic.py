"""OpenBD クライアントのテスト."""

import json
from pathlib import Path

from book_analytics.bibliographic import _parse_year, parse_openbd_response

FIXTURES = Path(__file__).parent / "fixtures"


def _load_fixture(name: str) -> list:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_parse_openbd_responseはisbnキーで辞書化する() -> None:
    data = _load_fixture("openbd_response.json")
    result = parse_openbd_response(data)
    assert "9784022518378" in result


def test_parse_openbd_responseはpublisherを取得する() -> None:
    data = _load_fixture("openbd_response.json")
    result = parse_openbd_response(data)
    assert result["9784022518378"]["publisher"] == "朝日新聞出版"


def test_parse_openbd_responseはpubdateから年を取り出す() -> None:
    data = _load_fixture("openbd_response.json")
    result = parse_openbd_response(data)
    assert result["9784022518378"]["published_year"] == 2022


def test_parse_openbd_responseはnull要素をスキップする() -> None:
    data = _load_fixture("openbd_response.json")
    result = parse_openbd_response(data)
    # 2要素中、null が1つ、有効が1つ
    assert len(result) == 1


def test_parse_openbd_responseは空入力で空辞書を返す() -> None:
    assert parse_openbd_response([]) == {}


def test_parse_yearは8桁数字から年を取る() -> None:
    assert _parse_year("20221012") == 2022


def test_parse_yearはハイフン区切りでも動作する() -> None:
    assert _parse_year("2022-10-12") == 2022


def test_parse_yearは4桁のみでも動作する() -> None:
    assert _parse_year("2022") == 2022


def test_parse_yearは範囲外を弾く() -> None:
    assert _parse_year("99991231") is None
    assert _parse_year("12340101") is None


def test_parse_yearはNoneや空文字でNoneを返す() -> None:
    assert _parse_year(None) is None
    assert _parse_year("") is None
