"""データモデル定義(docs/data_model.md の books テーブルに対応)."""

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass
class Book:
    """読書記録1冊分(リーン13カラム構成)."""

    title: str
    author: str
    pages: int | None = None
    isbn: str | None = None  # ISBN-13 (OpenBD 補完後)
    publisher: str | None = None
    published_year: int | None = None
    finish_date: date | None = None
    content: str | None = None  # 感想本文(読書メーターレビューの content)
    bookmeter_url: str | None = None
    source: str = "bookmeter"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @property
    def unique_key(self) -> tuple[str, str, str | None]:
        """重複検知用キー: (title, author, finish_date_iso)."""
        finish_str = self.finish_date.isoformat() if self.finish_date else None
        return (self.title, self.author, finish_str)
