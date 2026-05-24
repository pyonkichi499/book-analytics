"""読書記録ツールの CLI エントリポイント."""

import json
import logging
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

import click

from book_analytics.models import Book
from book_analytics.scraper import BookmeterScraper, ScraperConfig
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
    "--user-id", required=True, envvar="BOOKMETER_USER_ID", help="bookmeter.com のユーザーID"
)
@click.option("--interval", default=1.5, type=float, show_default=True, help="ページ間の待機秒数")
@click.option(
    "--output",
    type=click.Path(path_type=Path),
    default=Path("books.json"),
    show_default=True,
    help="出力JSONパス",
)
def scrape(user_id: str, interval: float, output: Path) -> None:
    """読書メーターから読了本リストをスクレイピングして JSON に保存."""
    config = ScraperConfig(user_id=user_id, request_interval_sec=interval)
    scraper = BookmeterScraper(config)
    books: list[Book] = list(scraper.fetch_read_books())
    output.write_text(
        json.dumps([_book_to_dict(b) for b in books], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    click.echo(f"取得 {len(books)} 件を {output} に保存しました")


@cli.command()
@click.option(
    "--spreadsheet", required=True, envvar="SHEETS_SPREADSHEET_NAME", help="スプレッドシート名"
)
@click.option(
    "--credentials",
    required=True,
    envvar="GOOGLE_APPLICATION_CREDENTIALS",
    type=click.Path(exists=True, path_type=Path),
    help="サービスアカウントJSONパス",
)
@click.option(
    "--input",
    "input_path",
    required=True,
    type=click.Path(exists=True, path_type=Path),
    help="入力 JSON",
)
def upload(spreadsheet: str, credentials: Path, input_path: Path) -> None:
    """JSON ファイルから Google Sheets に Book を追記."""
    raw = json.loads(input_path.read_text(encoding="utf-8"))
    books = [_dict_to_book(d) for d in raw]
    client = SheetsClient(spreadsheet, credentials)
    added = client.append_books(books)
    click.echo(f"追加: {added} 件 (重複スキップ済)")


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
    for date_field in ("start_date", "finish_date", "purchased_date"):
        raw = payload.get(date_field)
        payload[date_field] = date.fromisoformat(raw) if raw else None
    for dt_field in ("created_at", "updated_at"):
        raw = payload.get(dt_field)
        payload[dt_field] = datetime.fromisoformat(raw) if raw else datetime.now()
    return Book(**payload)


if __name__ == "__main__":
    cli()
