import sys
from pathlib import Path

from video_mashup.commands.scan_audio import ScanAudio
from video_mashup.queries.default_db_path import DefaultDbPath


def scan_audio_subcommand(*, folder: str, db_path: str | None) -> None:
    folder_path = Path(folder).expanduser()
    if folder_path.is_dir() is False:
        print(f"Folder not found: {folder}", file=sys.stderr)
        raise SystemExit(1)
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    scanner = ScanAudio()
    try:
        result = scanner.call(folder=folder, db_path=chosen_db)
    except (RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    print(f"{result.saved} audio file(s) -> {result.db_path} ({result.matched} matched to saved songs)")
