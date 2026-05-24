"""CLI コマンドの基本動作テスト."""

from click.testing import CliRunner

from book_analytics.cli import cli


def test_cliコマンドはヘルプを表示できる() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "読書記録" in result.output


def test_cliコマンドはバージョンを表示できる() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["--version"])
    assert result.exit_code == 0
