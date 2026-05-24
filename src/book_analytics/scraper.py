"""読書メーター(bookmeter.com) から読書記録をスクレイピング.

参考: https://github.com/dogatana/export_bookmeter

注意事項:
- 認証不要(public な user_id を指定するだけ)
- レート制御: デフォルト 1.5 秒/リクエスト(運営に配慮)
- HTML 構造は読書メーター側の変更で壊れる可能性があるため要メンテ
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup, Tag

from book_analytics.models import Book

logger = logging.getLogger(__name__)

BASE_URL = "https://bookmeter.com"
DEFAULT_USER_AGENT = "book-analytics/0.1 (+https://gitlab.com/my-dev-study/book-analytics)"


@dataclass(frozen=True)
class ScraperConfig:
    """スクレイパー設定."""

    user_id: str
    request_interval_sec: float = 1.5
    user_agent: str = DEFAULT_USER_AGENT
    timeout_sec: float = 30.0


class BookmeterScraper:
    """読書メーターから読了本リストを取得するスクレイパー."""

    def __init__(
        self,
        config: ScraperConfig,
        *,
        session: requests.Session | None = None,
    ) -> None:
        self._config = config
        self._session = session or requests.Session()
        self._session.headers.update({"User-Agent": config.user_agent})

    def fetch_read_books(self) -> Iterator[Book]:
        """読了本リストを全ページ取得するジェネレータ."""
        page = 1
        while True:
            logger.info("Fetching page %d for user %s", page, self._config.user_id)
            html = self._fetch_page(page)
            books = list(parse_book_list(html))
            if not books:
                logger.info("Page %d empty, stop.", page)
                return
            yield from books
            page += 1
            time.sleep(self._config.request_interval_sec)

    def _fetch_page(self, page: int) -> str:
        url = f"{BASE_URL}/users/{self._config.user_id}/books/read"
        params = {"display_type": "grid", "page": page}
        response = self._session.get(url, params=params, timeout=self._config.timeout_sec)
        response.raise_for_status()
        return response.text


def parse_book_list(html: str) -> Iterator[Book]:
    """書籍一覧 HTML を解析して Book を yield する.

    dogatana/export_bookmeter のセレクタを bs4 で再実装.
    grid view を前提とする(`display_type=grid`).
    """
    soup = BeautifulSoup(html, "lxml")
    for li in soup.select("li.group__book"):
        book = _parse_book_li(li)
        if book is not None:
            yield book


def _parse_book_li(li: Tag) -> Book | None:
    """1冊分の <li class='group__book'> 要素を Book に変換."""
    cover_img = li.select_one("a img.cover__image")
    link = li.select_one("a[href*='/books/']")
    author_anchors = li.select("div.book__detail ul.detail__authors li a")

    if not isinstance(cover_img, Tag) or not isinstance(link, Tag):
        logger.warning("Skipping malformed book entry")
        return None

    title = str(cover_img.get("alt", "")).strip()
    if not title:
        logger.warning("Empty title, skipping")
        return None

    authors = ";".join(a.get_text(strip=True) for a in author_anchors)
    href = str(link.get("href", ""))
    bookmeter_url = f"{BASE_URL}{href}" if href.startswith("/") else href

    return Book(
        title=title,
        author=authors,
        bookmeter_url=bookmeter_url,
        source="bookmeter",
    )
