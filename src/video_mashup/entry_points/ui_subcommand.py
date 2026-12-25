import sys
from pathlib import Path

from video_mashup.queries.default_db_path import DefaultDbPath
from video_mashup.ui.commands.serve_ui import ServeUi


def ui_subcommand(*, db_path: str | None, open_browser: bool) -> None:
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    database = Path(chosen_db).expanduser()
    if database.is_file() is False:
        print(f"Database not found: {chosen_db}", file=sys.stderr)
        raise SystemExit(1)
    server = ServeUi()
    server.call(db_path=str(database), open_browser=open_browser)
