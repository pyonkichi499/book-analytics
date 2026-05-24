"""Google Sheets への読み書きクライアント.

認証方式は2系統サポート(排他):
- credentials_path: サービスアカウント鍵 JSON、または Workload Identity Federation の
  external_account credential config JSON。`google.auth.load_credentials_from_file`
  が内容(`type` フィールド)を見て自動判別。
- oauth_client_path: OAuth ユーザー認証(ローカル個人利用向け、初回ブラウザ認証)
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

import gspread
from google.auth import load_credentials_from_file

from book_analytics.dedup import dedup_key, normalize_date_iso
from book_analytics.models import Book

logger = logging.getLogger(__name__)

DEFAULT_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    # drive (full) を使う理由:
    # drive.file は「アプリが作成した or Picker UI で開いたファイル」だけ見える per-app scope。
    # SA に共有しただけのファイルは検索に出ないため client.open(name) が SpreadsheetNotFound。
    # 共有された Sheets を名前で開けるよう、Drive 全アクセスに広げる。
    "https://www.googleapis.com/auth/drive",
]

DEFAULT_OAUTH_TOKEN_PATH = Path("credentials/authorized_user.json")

# docs/data_model.md の books カラム順序(Sheets 1行目のヘッダに対応)
BOOK_COLUMNS: list[str] = [
    "id",
    "title",
    "author",
    "pages",
    "isbn",
    "publisher",
    "published_year",
    "finish_date",
    "content",
    "bookmeter_url",
    "source",
    "created_at",
    "updated_at",
]

# 日本語ヘッダ(手動テンプレ) → BOOK_COLUMNS 英語名。英語ヘッダはそのまま通す。
SHEET_HEADER_ALIASES: dict[str, str] = {
    "ID": "id",
    "書名": "title",
    "著者": "author",
    "ページ数": "pages",
    "ISBN": "isbn",
    "出版社": "publisher",
    "出版年": "published_year",
    "読了日": "finish_date",
    "感想": "content",
    "読書メーターURL": "bookmeter_url",
    "取得元": "source",
    "作成日時": "created_at",
    "更新日時": "updated_at",
}


class SheetsClient:
    """Google Sheets の books シートへの読み書きクライアント.

    `credentials_path`(SA鍵 or WIF cred config) か `oauth_client_path` の
    どちらか1つを指定する。両方/両方未指定は ValueError。
    """

    def __init__(
        self,
        spreadsheet_name: str,
        *,
        credentials_path: str | Path | None = None,
        oauth_client_path: str | Path | None = None,
        oauth_token_path: str | Path = DEFAULT_OAUTH_TOKEN_PATH,
        sheet_name: str = "books",
    ) -> None:
        if not credentials_path and not oauth_client_path:
            raise ValueError("Either credentials_path or oauth_client_path must be specified")
        if credentials_path and oauth_client_path:
            raise ValueError("Specify only one of credentials_path or oauth_client_path")

        self.spreadsheet_name = spreadsheet_name
        self.sheet_name = sheet_name
        self._client = self._build_client(credentials_path, oauth_client_path, oauth_token_path)
        self._worksheet = self._client.open(spreadsheet_name).worksheet(sheet_name)

    @staticmethod
    def _build_client(
        credentials_path: str | Path | None,
        oauth_client_path: str | Path | None,
        oauth_token_path: str | Path,
    ) -> gspread.Client:
        if credentials_path:
            # SA鍵 JSON / WIF external_account JSON のどちらも load_credentials_from_file が
            # `type` フィールドで自動判別する。プロジェクトIDは JSON 内に含まれるため
            # CLI から明示指定する必要はない(SA 方式は project_id フィールド、
            # WIF 方式は service_account_impersonation_url の SA email に含まれる)。
            logger.info("Authenticating via credentials file: %s", credentials_path)
            creds, _ = load_credentials_from_file(str(credentials_path), scopes=DEFAULT_SCOPES)
            return gspread.authorize(creds)
        assert oauth_client_path is not None  # for type checker
        token_path = Path(oauth_token_path)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        logger.info(
            "Authenticating with OAuth client: %s (token cache: %s)",
            oauth_client_path,
            token_path,
        )
        return gspread.oauth(
            credentials_filename=str(oauth_client_path),
            authorized_user_filename=str(token_path),
            scopes=DEFAULT_SCOPES,
        )

    def list_books(self) -> list[dict[str, Any]]:
        """全レコードを dict のリストで取得(ヘッダは BOOK_COLUMNS 名に正規化)."""
        raw = self._worksheet.get_all_records()
        return [_normalize_record(rec) for rec in raw]

    def sync_books(self, books: Iterable[Book]) -> tuple[int, int]:
        """重複検知 + 更新検知付きで Sheets を同期。

        - 新規 (title+author+finish_date が一致する既存行なし): 末尾に追記
        - 更新 (キー一致 & 他フィールド差分): 該当行を上書き
          - id / created_at は既存値を保持
          - updated_at は now() に書き換え
        - 変化なし: 何もしない

        Returns: (追加件数, 更新件数)
        """
        existing_records = self.list_books()
        existing_by_key: dict[tuple[str, str, str | None], tuple[int, dict[str, Any]]] = {}
        for i, rec in enumerate(existing_records):
            sheet_row = i + 2  # 1行目はヘッダなので +2
            existing_by_key[_record_key(rec)] = (sheet_row, rec)

        new_rows: list[list[Any]] = []
        update_requests: list[dict[str, Any]] = []
        next_id = self._next_id()

        for book in books:
            key = book.unique_key
            if key in existing_by_key:
                sheet_row, existing = existing_by_key[key]
                if _needs_update(existing, book):
                    cells = _build_update_row(existing, book)
                    range_name = f"A{sheet_row}:{_LAST_COL}{sheet_row}"
                    update_requests.append({"range": range_name, "values": [cells]})
            else:
                row = _book_to_row(book, next_id)
                new_rows.append(row)
                next_id += 1

        if update_requests:
            self._worksheet.batch_update(update_requests, value_input_option="USER_ENTERED")
        if new_rows:
            self._worksheet.append_rows(new_rows, value_input_option="USER_ENTERED")

        return (len(new_rows), len(update_requests))

    def append_books(self, books: Iterable[Book]) -> int:
        """[deprecated] 互換用エイリアス。新規追加件数のみ返す。"""
        added, _ = self.sync_books(books)
        return added

    def _next_id(self) -> int:
        records = self.list_books()
        if not records:
            return 1
        return max(int(r.get("id", 0) or 0) for r in records) + 1


def _normalize_record(record: dict[str, Any]) -> dict[str, Any]:
    """get_all_records() のキーを BOOK_COLUMNS 英語名に統一."""
    normalized: dict[str, Any] = {}
    for key, value in record.items():
        canonical = SHEET_HEADER_ALIASES.get(key, key)
        normalized[canonical] = value
    if "isbn" in normalized and normalized["isbn"] not in (None, ""):
        normalized["isbn"] = str(normalized["isbn"])
    return normalized


def _record_key(record: dict[str, Any]) -> tuple[str, str, str | None]:
    """既存レコードから (title, author, finish_date_iso) キーを抽出."""
    return dedup_key(
        str(record.get("title", "")),
        str(record.get("author", "")),
        record.get("finish_date"),
    )


def _book_to_row(book: Book, book_id: int) -> list[Any]:
    """Book を Sheets の1行(BOOK_COLUMNS 順序)に変換."""
    d = asdict(book)
    d["id"] = book_id
    return [_to_cell(d.get(col)) for col in BOOK_COLUMNS]


def _to_cell(value: Any) -> Any:
    """Sheets セル値への正規化(date→ISO文字列、bool→TRUE/FALSE、None→空文字列)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


# 更新検知から除外するメタ列(これらが違うだけでは update しない)
_META_COLUMNS = {"id", "created_at", "updated_at"}


def _needs_update(existing: dict[str, Any], new_book: Book) -> bool:
    """既存 Sheets レコードと scrape した Book で、メタ以外のフィールドに差分があるか."""
    new_d = asdict(new_book)
    for col in BOOK_COLUMNS:
        if col in _META_COLUMNS:
            continue
        if col == "finish_date":
            existing_cell = normalize_date_iso(existing.get(col))
            new_cell = normalize_date_iso(new_d.get(col))
        else:
            existing_cell = str(existing.get(col, "")).strip()
            new_cell = str(_to_cell(new_d.get(col))).strip()
        if existing_cell != new_cell:
            return True
    return False


def _build_update_row(existing: dict[str, Any], new_book: Book) -> list[Any]:
    """既存 id / created_at を保持しつつ、他フィールドを new_book で上書きした行を返す."""
    preserved_id = int(existing.get("id", 0) or 0)
    preserved_created_at = str(existing.get("created_at", "") or _to_cell(datetime.now()))
    now_iso = _to_cell(datetime.now())

    new_d = asdict(new_book)
    cells: list[Any] = []
    for col in BOOK_COLUMNS:
        if col == "id":
            cells.append(preserved_id)
        elif col == "created_at":
            cells.append(preserved_created_at)
        elif col == "updated_at":
            cells.append(now_iso)
        else:
            cells.append(_to_cell(new_d.get(col)))
    return cells


def _col_letter(n: int) -> str:
    """1-indexed 列番号 → Sheets 列レター(1→A, 13→M, 27→AA)."""
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(ord("A") + r) + s
    return s


_LAST_COL = _col_letter(len(BOOK_COLUMNS))  # "M" for 13 columns
