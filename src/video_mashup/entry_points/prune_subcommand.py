import sys
from pathlib import Path

from video_mashup.commands.prune_missing_mashups import PruneMissingMashups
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
    mashups = PruneMissingMashups()
    try:
        result = pruner.call(db_path=str(database), folder=chosen_folder)
        removed_mashups = mashups.call(db_path=str(database))
    except (RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    summary = _summary(result=result, removed_mashups=removed_mashups)
    print(summary)


def _summary(*, result: PruneResult, removed_mashups: int) -> str:
    video_word = "videos"
    if result.removed_videos == 1:
        video_word = "video"
    frame_word = "frames"
    if result.removed_frames == 1:
        frame_word = "frame"
    kept_word = "videos"
    if result.kept_videos == 1:
        kept_word = "video"
    mashup_word = "mash-ups"
    if removed_mashups == 1:
        mashup_word = "mash-up"
    return (
        f"Removed {result.removed_videos} missing {video_word} "
        f"({result.removed_frames} {frame_word}), "
        f"kept {result.kept_videos} {kept_word}, "
        f"removed {removed_mashups} missing {mashup_word} -> {result.db_path}"
    )
