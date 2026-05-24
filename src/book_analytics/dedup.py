"""重複検知キーと finish_date 正規化.

Sheets 既存行と JSON 由来 Book で同じ正規化経路を通し、upload 2回実行時の
重複追記を防ぐ。
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any

# Google Sheets / Excel シリアル日付の起点 (1899-12-30)
_SHEETS_EPOCH = date(1899, 12, 30)
# int/float はこの値以上ならシリアル日付とみなす (年数 2026 等と区別)
_DATE_SERIAL_MIN = 10_000

_JP_DATE_RE = re.compile(r"^(\d{4})年(\d{1,2})月(\d{1,2})日$")

_STRPTIME_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y/%-m/%-d",
    "%m/%d/%Y",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
)


def dedup_key(
    title: str,
    author: str,
    finish_date: date | datetime | str | int | float | None,
) -> tuple[str, str, str | None]:
    """重複検知用キー: (title, author, finish_date_iso)."""
    return (
        title.strip(),
        author.strip(),
        normalize_date_iso(finish_date),
    )


def normalize_date_iso(value: Any) -> str | None:
    """色んな日付表現を ISO8601 (YYYY-MM-DD) に正規化."""
    if value is None or value == "":
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, (int, float)) and value >= _DATE_SERIAL_MIN:
        return _serial_to_iso(int(value))

    s = str(value).strip()
    if not s:
        return None
    return _parse_date_string(s)


def _parse_date_string(s: str) -> str | None:
    jp = _JP_DATE_RE.match(s)
    if jp:
        y, m, d = (int(g) for g in jp.groups())
        return date(y, m, d).isoformat()

    if s.isdigit() and int(s) >= _DATE_SERIAL_MIN:
        return _serial_to_iso(int(s))

    for fmt in _STRPTIME_FORMATS:
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return s  # フォールバック: そのまま返す(マッチしないので「差分あり」扱いになる)


def _serial_to_iso(serial: int) -> str:
    return (_SHEETS_EPOCH + timedelta(days=serial)).isoformat()
