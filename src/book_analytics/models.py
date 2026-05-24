"""データモデル定義(docs/data_model.md の books テーブルに対応)."""

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass
class Book:
    """読書記録1冊分."""

    title: str
    author: str  # 複数著者は ";" 区切り
    finish_date: date | None = None
    pages: int | None = None
    isbn: str | None = None
    publisher: str | None = None
    published_year: int | None = None
    genre: str | None = None
    start_date: date | None = None
    rating: int | None = None
    format: str | None = None
    purchased_date: date | None = None
    purchased_price: int | None = None
    is_reread: bool = False
    memo: str | None = None
    bookmeter_url: str | None = None
    source: str = "bookmeter"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @property
    def unique_key(self) -> tuple[str, str, str | None]:
        """重複検知用キー: (title, author, finish_date_iso)."""
        finish_str = self.finish_date.isoformat() if self.finish_date else None
        return (self.title, self.author, finish_str)
