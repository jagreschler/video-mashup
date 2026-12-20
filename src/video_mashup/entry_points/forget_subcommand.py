import sys
from pathlib import Path

from video_mashup.commands.forget_videos import ForgetVideos
from video_mashup.queries.default_db_path import DefaultDbPath


def forget_subcommand(*, path: str | None, group: str | None, db_path: str | None) -> None:
    chosen_group = group
    if chosen_group is not None:
        chosen_group = chosen_group.strip()
        if chosen_group == "":
            print("--group must not be empty", file=sys.stderr)
            raise SystemExit(1)
    if path is None and chosen_group is None:
        print("forget needs PATH or --group", file=sys.stderr)
        raise SystemExit(1)
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    database = Path(chosen_db).expanduser()
    if database.is_file() is False:
        print(f"Database not found: {chosen_db}", file=sys.stderr)
        raise SystemExit(1)
    command = ForgetVideos()
    try:
        removed_videos, removed_frames = command.call(
            db_path=str(database), path=path, group=chosen_group,
        )
    except ValueError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    video_word = "videos"
    if removed_videos == 1:
        video_word = "video"
    frame_word = "frames"
    if removed_frames == 1:
        frame_word = "frame"
    print(f"Removed {removed_videos} {video_word} ({removed_frames} {frame_word})")
