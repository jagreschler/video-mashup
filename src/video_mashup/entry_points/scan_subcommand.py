import sys
from pathlib import Path

from video_mashup.commands.scan_videos import ScanVideos
from video_mashup.queries.default_db_path import DefaultDbPath
from video_mashup.value_objects.scan_result import ScanResult


def scan_subcommand(*, folder: str, fps: float, db_path: str | None, group: str | None) -> None:
    folder_path = Path(folder)
    if folder_path.is_dir() is False:
        print(f"Folder not found: {folder}", file=sys.stderr)
        raise SystemExit(1)
    if fps <= 0:
        print("--fps must be greater than 0", file=sys.stderr)
        raise SystemExit(1)
    chosen_group = group
    if chosen_group is not None:
        chosen_group = chosen_group.strip()
        if chosen_group == "":
            print("--group must not be empty", file=sys.stderr)
            raise SystemExit(1)
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    scanner = ScanVideos()
    try:
        result = scanner.call(folder=folder, sample_fps=fps, db_path=chosen_db, group=chosen_group)
    except (RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    summary = _summary(result=result)
    print(summary)


def _summary(*, result: ScanResult) -> str:
    video_word = "videos"
    if result.scanned == 1:
        video_word = "video"
    frame_word = "frames"
    if result.frames_stored == 1:
        frame_word = "frame"
    duplicate_word = "duplicates"
    if result.copied == 1:
        duplicate_word = "duplicate"
    return (
        f"Scanned {result.scanned} {video_word}, "
        f"{result.cached} cached, "
        f"copied {result.copied} {duplicate_word}, "
        f"{result.frames_stored} {frame_word} stored -> {result.db_path}"
    )
