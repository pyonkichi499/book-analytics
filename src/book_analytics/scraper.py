"""読書メーター(bookmeter.com) JSON API クライアント.

エンドポイント:
- GET /users/{user_id}/books/read.json?page=N  (20件/ページ、全冊リスト)
- GET /users/{user_id}/reviews.json?page=N     (10件/ページ、感想本文)

両方とも認証不要(公開エンドポイント)。
詳細は memory: bookmeter-json-api 参照。
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import date, datetime
from typing import Any

import requests

from book_analytics.models import Book

logger = logging.getLogger(__name__)

BASE_URL = "https://bookmeter.com"
DEFAULT_USER_AGENT = "book-analytics/0.1 (+https://gitlab.com/my-dev-study/book-analytics)"

# Amazon URL から ASIN/ISBN-10 を抽出する正規表現(3パターン対応)
_ASIN_PATTERN = re.compile(r"(?:/dp/|/ASIN/|creativeASIN=)([A-Z0-9]{10})")


@dataclass(frozen=True)
class ScraperConfig:
    """スクレイパー設定."""

    user_id: str
    request_interval_sec: float = 1.0
    user_agent: str = DEFAULT_USER_AGENT
    timeout_sec: float = 30.0


class BookmeterClient:
    """読書メーター JSON API クライアント."""

    def __init__(
        self,
        config: ScraperConfig,
        *,
        session: requests.Session | None = None,
    ) -> None:
        self._config = config
        self._session = session or requests.Session()
        self._session.headers.update({"User-Agent": config.user_agent})

    def fetch_read_books(self) -> Iterator[dict[str, Any]]:
        """books/read.json から全 resource を yield."""
        yield from self._paginate(f"/users/{self._config.user_id}/books/read.json")

    def fetch_reviews(self) -> Iterator[dict[str, Any]]:
        """reviews.json から全 resource を yield."""
        yield from self._paginate(f"/users/{self._config.user_id}/reviews.json")

    def _paginate(self, path: str) -> Iterator[dict[str, Any]]:
        page = 1
        while True:
            logger.info("Fetching %s page %d", path, page)
            data = self._fetch_json(path, page)
            resources = data.get("resources") or []
            if not resources:
                return
            yield from resources
            metadata = data.get("metadata") or {}
            offset = int(metadata.get("offset") or 0)
            limit = int(metadata.get("limit") or 0)
            count = int(metadata.get("count") or 0)
            if limit > 0 and offset + limit >= count:
                return
            page += 1
            time.sleep(self._config.request_interval_sec)

    def _fetch_json(self, path: str, page: int) -> dict[str, Any]:
        url = f"{BASE_URL}{path}"
        response = self._session.get(
            url,
            params={"page": page},
            timeout=self._config.timeout_sec,
        )
        response.raise_for_status()
        return response.json()


def parse_read_book(resource: dict[str, Any]) -> Book:
    """books/read.json の resource を Book に変換."""
    book_info = resource.get("book") or {}
    amazon_urls = book_info.get("amazon_urls") or {}
    return Book(
        title=str(book_info.get("title") or "").strip(),
        author=_normalize_author(resource, book_info),
        pages=_int_or_none(book_info.get("page") or resource.get("page")),
        isbn=_extract_isbn(amazon_urls.get("registration") or amazon_urls.get("wish_book") or ""),
        finish_date=_parse_date(resource.get("created_at")),
        bookmeter_url=_make_url(book_info.get("path")),
        source="bookmeter",
    )


def parse_review(resource: dict[str, Any]) -> tuple[int | None, str]:
    """reviews.json の resource から (book_id, content) を抽出."""
    book = (resource.get("contents") or {}).get("book") or {}
    book_id = book.get("id")
    content = (resource.get("content") or "").strip()
    return (int(book_id) if isinstance(book_id, int) else None, content)


def attach_review_content(book: Book, book_id: int | None, reviews: dict[int, str]) -> Book:
    """Book に reviews 辞書から対応する感想本文をマージ."""
    if book_id is None or book_id not in reviews:
        return book
    return replace(book, content=reviews[book_id])


# ---------- 内部ヘルパ ----------


def _normalize_author(resource: dict[str, Any], book_info: dict[str, Any]) -> str:
    """resource の author_name を優先、なければ book.author.name."""
    name = resource.get("author_name")
    if name:
        return str(name).strip()
    nested = (book_info.get("author") or {}).get("name")
    return str(nested).strip() if nested else ""


def _extract_isbn(amazon_url: str) -> str | None:
    """Amazon URL から ISBN-10/ASIN を抽出 → 数字10桁なら ISBN-13 に変換."""
    if not amazon_url:
        return None
    m = _ASIN_PATTERN.search(amazon_url)
    if not m:
        return None
    asin = m.group(1)
    if asin.isdigit() and len(asin) == 10:
        return isbn10_to_isbn13(asin)
    return asin  # 純粋な ASIN(英字含む)はそのまま返す


def isbn10_to_isbn13(isbn10: str) -> str:
    """ISBN-10 → ISBN-13 変換(978 プレフィックス + 新チェックディジット)."""
    if len(isbn10) != 10 or not isbn10.isdigit():
        return isbn10
    prefix = "978" + isbn10[:9]
    total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(prefix))
    check = (10 - total % 10) % 10
    return prefix + str(check)


def _parse_date(date_str: str | None) -> date | None:
    """'2026/05/18' 形式の日付を date に変換."""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y/%m/%d").date()
    except (ValueError, TypeError):
        return None


def _int_or_none(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def _make_url(path: str | None) -> str | None:
    if not path:
        return None
    return f"{BASE_URL}{path}" if path.startswith("/") else path
