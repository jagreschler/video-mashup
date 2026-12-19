import sys
from pathlib import Path

from video_mashup.commands.scan_song import ScanSong
from video_mashup.queries.default_db_path import DefaultDbPath


def scan_song_subcommand(
    *, path: str, name: str | None, audio_path: str | None, threshold: float, min_gap: float,
    db_path: str | None, force: bool = False,
) -> None:
    target = Path(path).expanduser()
    if target.exists() is False:
        print(f"Path not found: {path}", file=sys.stderr)
        raise SystemExit(1)
    if target.is_dir() is True and name is not None:
        print("--name cannot be used when PATH is a folder", file=sys.stderr)
        raise SystemExit(1)
    if target.is_dir() is True and audio_path is not None:
        print("--audio cannot be used when PATH is a folder", file=sys.stderr)
        raise SystemExit(1)
    if threshold <= 0.0 or threshold >= 1.0:
        print("--threshold must be greater than 0.0 and less than 1.0", file=sys.stderr)
        raise SystemExit(1)
    if min_gap < 0.0:
        print("--min-gap must be at least 0.0", file=sys.stderr)
        raise SystemExit(1)
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    counts = {"scanned": 0, "skipped": 0}

    def on_progress(*, event: str, index: int, total: int, name: str, cuts: int) -> None:
        if event == "start":
            print(f"Found {total} video(s) to scan...", flush=True)
            return
        if event == "skipped":
            counts["skipped"] = counts["skipped"] + 1
            print(f"[{index}/{total}] {name} — skipped", flush=True)
            return
        counts["scanned"] = counts["scanned"] + 1
        print(f"[{index}/{total}] {name} — {cuts} cuts", flush=True)

    scanner = ScanSong()
    try:
        scanner.call(
            path=path, db_path=chosen_db, name=name, audio_path=audio_path,
            threshold=threshold, min_gap=min_gap, force=force, on_progress=on_progress,
        )
    except (RuntimeError, OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    if counts["skipped"] == 0:
        print(f"Saved {counts['scanned']} song(s).")
        return
    print(f"Saved {counts['scanned']} song(s), skipped {counts['skipped']} song(s).")
