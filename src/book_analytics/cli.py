"""読書記録ツールの CLI エントリポイント."""

import json
import logging
from dataclasses import asdict, replace
from datetime import date, datetime
from pathlib import Path
from typing import Any

import click

from book_analytics.bibliographic import fetch_bibliographic
from book_analytics.models import Book
from book_analytics.scraper import (
    BookmeterClient,
    ScraperConfig,
    attach_review_content,
    parse_read_book,
    parse_review,
)
from book_analytics.sheets import SheetsClient


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s - %(message)s")


@click.group()
@click.version_option()
@click.option("-v", "--verbose", is_flag=True, help="詳細ログを出力")
def cli(verbose: bool) -> None:
    """読書記録の取り込み・分析を行うCLI."""
    _setup_logging(verbose)


@cli.command()
@click.option(
    "--user-id",
    required=True,
    envvar="BOOKMETER_USER_ID",
    help="bookmeter.com のユーザーID",
)
@click.option(
    "--interval",
    default=1.0,
    type=float,
    show_default=True,
    help="API リクエスト間隔(秒)",
)
@click.option(
    "--no-openbd",
    is_flag=True,
    help="OpenBD による書誌補完をスキップ",
)
@click.option(
    "--output",
    type=click.Path(path_type=Path),
    default=Path("books.json"),
    show_default=True,
    help="出力 JSON パス",
)
def scrape(user_id: str, interval: float, no_openbd: bool, output: Path) -> None:
    """読書メーター JSON API + OpenBD から読書記録を取得して JSON 保存."""
    config = ScraperConfig(user_id=user_id, request_interval_sec=interval)
    client = BookmeterClient(config)

    # 1. books/read.json → 全冊リスト
    books_with_id: list[tuple[Book, int | None]] = []
    for resource in client.fetch_read_books():
        book = parse_read_book(resource)
        book_id = (resource.get("book") or {}).get("id")
        books_with_id.append((book, int(book_id) if isinstance(book_id, int) else None))
    click.echo(f"books/read.json: {len(books_with_id)} 冊取得")

    # 2. reviews.json → 感想本文 (book_id → content)
    reviews: dict[int, str] = {}
    for resource in client.fetch_reviews():
        book_id, content = parse_review(resource)
        if book_id is not None and content:
            reviews[book_id] = content
    click.echo(f"reviews.json: {len(reviews)} 感想取得")

    # 3. 感想マージ
    merged = [attach_review_content(b, bid, reviews) for b, bid in books_with_id]

    # 4. OpenBD 補完(ISBN-13 のみ対象)
    if not no_openbd:
        isbns = [b.isbn for b in merged if b.isbn and len(b.isbn) == 13]
        biblio = fetch_bibliographic(isbns)
        click.echo(f"OpenBD: {len(biblio)} 件補完")
        merged = [_enrich_with_openbd(b, biblio) for b in merged]

    # 5. JSON 出力
    output.write_text(
        json.dumps([_book_to_dict(b) for b in merged], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    click.echo(f"取得 {len(merged)} 件を {output} に保存しました")


@cli.command()
@click.option(
    "--spreadsheet",
    required=True,
    envvar="SHEETS_SPREADSHEET_NAME",
    help="スプレッドシート名",
)
@click.option(
    "--credentials",
    envvar="GOOGLE_APPLICATION_CREDENTIALS",
    type=click.Path(exists=True, path_type=Path),
    help="SA鍵 or WIF external_account JSON パス(--oauth-client と排他)",
)
@click.option(
    "--oauth-client",
    envvar="OAUTH_CLIENT_SECRET",
    type=click.Path(exists=True, path_type=Path),
    help="OAuth クライアントJSONパス(--credentials と排他、初回はブラウザ認証)",
)
@click.option(
    "--input",
    "input_path",
    required=True,
    type=click.Path(exists=True, path_type=Path),
    help="入力 JSON",
)
def upload(
    spreadsheet: str,
    credentials: Path | None,
    oauth_client: Path | None,
    input_path: Path,
) -> None:
    """JSON ファイルから Google Sheets に Book を追記."""
    if not credentials and not oauth_client:
        raise click.UsageError(
            "Either --credentials (Service Account) or --oauth-client (OAuth) must be specified"
        )
    if credentials and oauth_client:
        raise click.UsageError("Specify only one of --credentials or --oauth-client")

    raw = json.loads(input_path.read_text(encoding="utf-8"))
    books = [_dict_to_book(d) for d in raw]
    client = SheetsClient(
        spreadsheet,
        credentials_path=credentials,
        oauth_client_path=oauth_client,
    )
    added, updated = client.sync_books(books)
    click.echo(f"追加: {added} 件 / 更新: {updated} 件")


def _enrich_with_openbd(book: Book, biblio: dict[str, dict[str, Any]]) -> Book:
    """OpenBD 結果で publisher / published_year を補完(既存値があれば優先)."""
    if not book.isbn or book.isbn not in biblio:
        return book
    info = biblio[book.isbn]
    return replace(
        book,
        publisher=book.publisher or info.get("publisher"),
        published_year=book.published_year or info.get("published_year"),
    )


def _book_to_dict(book: Book) -> dict[str, Any]:
    d = asdict(book)
    for k, v in list(d.items()):
        if isinstance(v, datetime):
            d[k] = v.isoformat()
        elif isinstance(v, date):
            d[k] = v.isoformat()
    return d


def _dict_to_book(d: dict[str, Any]) -> Book:
    payload = dict(d)
    if payload.get("finish_date"):
        payload["finish_date"] = date.fromisoformat(payload["finish_date"])
    else:
        payload["finish_date"] = None
    for dt_field in ("created_at", "updated_at"):
        raw = payload.get(dt_field)
        payload[dt_field] = datetime.fromisoformat(raw) if raw else datetime.now()
    return Book(**payload)


if __name__ == "__main__":
    cli()
