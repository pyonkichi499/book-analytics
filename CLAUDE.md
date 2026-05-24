# CLAUDE.md — book-analytics project instructions

## Project overview
Personal book reading analytics tool that aggregates 読書メーター (bookmeter.com) records into Google Sheets, with long-term visualization in Data Studio (formerly Looker Studio).

## Architecture
- Data source: Google Sheets
- Visualization: Data Studio (formerly Looker Studio; Japan: データポータル)
- ETL/CLI: Python (Rye + Click + pytest)
- CI/CD: GitLab CI

See [README.md](README.md) for details.

## Development rules

### Code style
- Python 3.12+, type hints required (per global CLAUDE.md)
- 4-space indentation
- Ruff for lint/format (`rye run ruff check/format`)
- Line length 100

### Testing
- Test method names in Japanese: `test_{scenario}` format
  - Example: `test_ユーザーが存在しない場合はエラーを返す`
- TDD: failing test → implement → refactor
- Run `rye run pytest tests/ -v` before committing

### Commit
- Small, focused commits per feature
- Messages in Japanese OK
- Before commit: check `ccusage` token usage, update devlog

### Devlog
- Format: `devlog/YYYY-MM-DD.md`
- Template at `devlog/README.md`

## Scraping etiquette
- Rate limit to ≤ 1 request/sec for 読書メーター
- Only fetch your own records from your own account
- Respect terms of service and robots.txt
- Manage credentials via env vars (.env), never commit

## Secrets
- Google service account key: `credentials/*.json` (in .gitignore)
- 読書メーター auth: env vars `BOOKMETER_USERNAME` / `BOOKMETER_PASSWORD`

## Language
- Respond in Japanese
- Code identifiers in English; comments/docstrings/test names may be Japanese

## Companion file
This file's Japanese version is [CLAUDE-JP.md](CLAUDE-JP.md). Keep both in sync.
