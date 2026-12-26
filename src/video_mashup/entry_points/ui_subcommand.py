import os
import sys
from pathlib import Path

from video_mashup.commands.open_desktop_ui import OpenDesktopUi
from video_mashup.queries.default_db_path import DefaultDbPath


def ui_subcommand(*, db_path: str | None) -> None:
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    database = Path(chosen_db).expanduser()
    if database.is_file() is False:
        print(f"Database not found: {chosen_db}", file=sys.stderr)
        raise SystemExit(1)
    opener = OpenDesktopUi()
    opener.call(db_path=str(database), output_folder=os.getcwd())
