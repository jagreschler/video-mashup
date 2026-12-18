import sys
from pathlib import Path

from video_mashup.commands.prune_missing_videos import PruneMissingVideos
from video_mashup.queries.default_db_path import DefaultDbPath
from video_mashup.value_objects.prune_result import PruneResult


def prune_subcommand(*, folder: str | None, db_path: str | None) -> None:
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    database = Path(chosen_db).expanduser()
    if database.is_file() is False:
        print(f"Database not found: {chosen_db}", file=sys.stderr)
        raise SystemExit(1)
    chosen_folder = None
    if folder is not None:
        chosen_folder = Path(folder).expanduser().resolve()
        if chosen_folder.is_dir() is False:
            print(f"Folder not found: {folder}", file=sys.stderr)
            raise SystemExit(1)
    pruner = PruneMissingVideos()
    try:
        result = pruner.call(db_path=str(database), folder=chosen_folder)
    except (RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    summary = _summary(result=result)
    print(summary)


def _summary(*, result: PruneResult) -> str:
    video_word = "videos"
    if result.removed_videos == 1:
        video_word = "video"
    frame_word = "frames"
    if result.removed_frames == 1:
        frame_word = "frame"
    kept_word = "videos"
    if result.kept_videos == 1:
        kept_word = "video"
    return (
        f"Removed {result.removed_videos} missing {video_word} "
        f"({result.removed_frames} {frame_word}), "
        f"kept {result.kept_videos} {kept_word} -> {result.db_path}"
    )
