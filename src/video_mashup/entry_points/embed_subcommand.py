import sys
from pathlib import Path

from video_mashup.commands.embed_videos import EmbedVideos
from video_mashup.queries.default_db_path import DefaultDbPath
from video_mashup.value_objects.embed_result import EmbedResult


def embed_subcommand(*, db_path: str | None, group: str | None, batch_size: int) -> None:
    if batch_size < 1:
        print("--batch-size must be greater than 0", file=sys.stderr)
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
    database = Path(chosen_db).expanduser()
    if database.is_file() is False:
        print(f"Database not found: {chosen_db}", file=sys.stderr)
        raise SystemExit(1)
    embedder = EmbedVideos()
    try:
        result = embedder.call(
            db_path=str(database),
            group=chosen_group,
            batch_size=batch_size,
            on_video_embedded=_progress,
            on_video_copied=_copied,
        )
    except (RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    print(_summary(result=result))


def _progress(path: str, frames_embedded: int) -> None:
    name = Path(path).name
    print(f"Embedded {frames_embedded} frames from {name}")


def _copied(path: str, frames_copied: int) -> None:
    name = Path(path).name
    print(f"Copied {frames_copied} frames from an identical video for {name}")


def _summary(*, result: EmbedResult) -> str:
    return (
        f"Embedded {result.videos_embedded} videos, "
        f"{result.frames_embedded} frames, "
        f"{result.videos_skipped} skipped, "
        f"{result.already_embedded} already embedded, "
        f"copied {result.videos_copied}"
    )
