import sys
from pathlib import Path

from video_mashup.queries.default_db_path import DefaultDbPath
from video_mashup.queries.find_group_videos import FindGroupVideos
from video_mashup.queries.find_groups import FindGroups
from video_mashup.repositories.fingerprint_store import FingerprintStore


def groups_subcommand(*, group: str | None, db_path: str | None) -> None:
    chosen_group = group
    if chosen_group is not None:
        chosen_group = chosen_group.strip()
        if chosen_group == "":
            print("GROUP must not be empty", file=sys.stderr)
            raise SystemExit(1)
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    database = Path(chosen_db).expanduser()
    if database.is_file() is False:
        print(f"Database not found: {chosen_db}", file=sys.stderr)
        raise SystemExit(1)
    store = FingerprintStore(path=str(database))
    with store:
        videos = store.list_videos()
    if chosen_group is not None:
        finder = FindGroupVideos()
        paths = finder.call(videos=videos, group=chosen_group)
        if len(paths) == 0:
            print(f"No videos in group: {chosen_group}")
            return
        for path in paths:
            print(path)
        return
    if len(videos) == 0:
        print("No videos in database.")
        return
    groups = FindGroups()
    rows = groups.call(videos=videos)
    for name, count in rows:
        print(f"{name}: {count}")
