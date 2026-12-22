import sys
from pathlib import Path

from video_mashup.commands.save_match_cuts import SaveMatchCuts
from video_mashup.queries.default_db_path import DefaultDbPath


def matches_subcommand(
    *, db_path: str | None, min_similarity: float, max_distance: int, group: str | None,
) -> None:
    if min_similarity < 0.0 or min_similarity > 1.0:
        print("--min-similarity must be between 0.0 and 1.0", file=sys.stderr)
        raise SystemExit(1)
    if max_distance < 0 or max_distance > 64:
        print("--max-distance must be between 0 and 64", file=sys.stderr)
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
    saver = SaveMatchCuts()
    try:
        saved = saver.call(
            db_path=str(database), min_similarity=min_similarity, max_distance=max_distance,
            group=chosen_group, on_progress=_progress,
        )
    except (RuntimeError, OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    print(f"Saved {saved} match cuts")


def _progress(index: int, total: int, path_a: str, path_b: str) -> None:
    name_a = Path(path_a).name
    name_b = Path(path_b).name
    print(f"[{index}/{total}] {name_a} {name_b}", flush=True)
