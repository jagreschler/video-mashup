from pathlib import Path

from scan_helpers import run_cli


def test_ui_help_describes_the_desktop_window() -> None:
    top_help = run_cli(["--help"])
    ui_help = run_cli(["ui", "--help"])
    assert top_help.returncode == 0
    assert "Open the desktop window for making a mash-up." in top_help.stdout
    assert ui_help.returncode == 0
    assert "--db" in ui_help.stdout
    assert "--no-open" not in ui_help.stdout


def test_ui_rejects_no_open() -> None:
    result = run_cli(["ui", "--no-open"])
    assert result.returncode == 2
    assert "--no-open" in result.stderr


def test_ui_missing_database_exits_1(tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite3"
    result = run_cli(["ui", "--db", str(missing)])
    assert result.returncode == 1
    assert f"Database not found: {missing}" in result.stderr
