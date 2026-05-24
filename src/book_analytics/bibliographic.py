"""OpenBD クライアント: ISBN-13 → 書誌情報.

OpenBD: https://openbd.jp/
- 認証不要、無料、無制限
- バッチ取得: 最大 1000 ISBN/req
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from typing import Any

import requests

logger = logging.getLogger(__name__)

OPENBD_GET_URL = "https://api.openbd.jp/v1/get"


def fetch_bibliographic(
    isbns: Iterable[str],
    *,
    session: requests.Session | None = None,
    timeout: float = 30.0,
) -> dict[str, dict[str, Any]]:
    """ISBN-13 リストから { isbn: {publisher, published_year, ...} } を返す.

    OpenBD は ISBN を見つけられないと配列要素を null で返す。
    """
    isbn_list = [i for i in isbns if i]
    if not isbn_list:
        return {}
    sess = session or requests.Session()
    logger.info("Fetching %d ISBNs from OpenBD", len(isbn_list))
    response = sess.get(
        OPENBD_GET_URL,
        params={"isbn": ",".join(isbn_list)},
        timeout=timeout,
    )
    response.raise_for_status()
    data = response.json()
    return parse_openbd_response(data)


def parse_openbd_response(data: list[dict[str, Any] | None]) -> dict[str, dict[str, Any]]:
    """OpenBD レスポンス配列を { isbn: parsed } 辞書に変換."""
    result: dict[str, dict[str, Any]] = {}
    for entry in data or []:
        if entry is None:
            continue
        parsed = _parse_entry(entry)
        if parsed and parsed.get("isbn"):
            result[parsed["isbn"]] = parsed
    return result


def _parse_entry(entry: dict[str, Any]) -> dict[str, Any] | None:
    """OpenBD の1エントリから必要フィールドを抽出."""
    summary = entry.get("summary") or {}
    isbn = summary.get("isbn")
    if not isbn:
        return None
    return {
        "isbn": isbn,
        "publisher": _str_or_none(summary.get("publisher")),
        "published_year": _parse_year(summary.get("pubdate")),
        "title": _str_or_none(summary.get("title")),
        "author": _str_or_none(summary.get("author")),
    }


def _parse_year(pubdate: str | None) -> int | None:
    """'YYYYMMDD' / 'YYYY-MM-DD' / 'YYYY' から年(int)を取り出す."""
    if not pubdate:
        return None
    digits = "".join(c for c in str(pubdate) if c.isdigit())
    if len(digits) >= 4:
        try:
            year = int(digits[:4])
            if 1500 <= year <= 2100:
                return year
        except ValueError:
            pass
    return None


def _str_or_none(value: Any) -> str | None:
    if value is None or value == "":
        return None
    return str(value).strip() or None
