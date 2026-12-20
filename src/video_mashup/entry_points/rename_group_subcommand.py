import sys
from pathlib import Path

from video_mashup.commands.rename_group import RenameGroup
from video_mashup.queries.default_db_path import DefaultDbPath


def rename_group_subcommand(*, old: str, new: str, db_path: str | None) -> None:
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    database = Path(chosen_db).expanduser()
    if database.is_file() is False:
        print(f"Database not found: {chosen_db}", file=sys.stderr)
        raise SystemExit(1)
    command = RenameGroup()
    try:
        renamed = command.call(db_path=str(database), old=old, new=new)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    video_word = "videos"
    if renamed == 1:
        video_word = "video"
    print(f"Renamed {renamed} {video_word} from {old.strip()} to {new.strip()}")
