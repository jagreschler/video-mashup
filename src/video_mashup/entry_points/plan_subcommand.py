import sys
from pathlib import Path

from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.commands.plan_mashup_batch import PlanMashupBatch
from video_mashup.commands.plan_pair_mashups import PlanPairMashups
from video_mashup.queries.find_song_durations import FindSongDurations
from video_mashup.queries.default_db_path import DefaultDbPath
from video_mashup.entry_points.plan_summary import batch_summary
from video_mashup.entry_points.plan_summary import plan_summary
from video_mashup.entry_points.refuse_recap_options import RefuseRecapOptions
from video_mashup.queries.find_song_by_query import FindSongByQuery
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.mashup_plan import MashupPlan


def plan_subcommand(
    *, video_names: tuple[str, ...], db_path: str | None, output_path: str, target_length: float,
    min_shot: float, max_shot: float, max_distance: int, different_dates: bool, min_similarity: float,
    refine: bool, group: str | None, name: str | None = None, same_name: bool = False,
    pairs_dir: str | None = None, top_pairs: int = 20, max_videos: int = 8, count: int = 1,
    output_dir: str | None = None, song: str | None = None, strategy: str = "smooth",
    orientation: str | None = None, min_visual_score: float = 0.55, recap_length: float | None = None,
    photo_folders: tuple[str, ...] = (), photo_under: float = 4.0,
) -> None:
    recap_options = RefuseRecapOptions()
    recap_options.call(recap_length=recap_length, song=song, pairs_dir=pairs_dir)
    if count < 1:
        print("--count must be at least 1", file=sys.stderr)
        raise SystemExit(1)
    if max_videos < 2:
        print("--max-videos must be at least 2", file=sys.stderr)
        raise SystemExit(1)
    if min_similarity < 0.0 or min_similarity > 1.0:
        print("--min-similarity must be between 0.0 and 1.0", file=sys.stderr)
        raise SystemExit(1)
    if min_visual_score < 0.0 or min_visual_score > 1.0:
        print("--min-visual-score must be between 0.0 and 1.0", file=sys.stderr)
        raise SystemExit(1)
    chosen_group = _text(value=group, flag="--group")
    chosen_name = _text(value=name, flag="--name")
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    database = Path(chosen_db).expanduser()
    if database.is_file() is False:
        print(f"Database not found: {chosen_db}", file=sys.stderr)
        raise SystemExit(1)
    if target_length <= 0:
        print("--target-length must be greater than 0", file=sys.stderr)
        raise SystemExit(1)
    if min_shot < 1.0:
        print("--min-shot must be at least 1.0", file=sys.stderr)
        raise SystemExit(1)
    if max_shot < min_shot:
        print("--max-shot must be greater than or equal to --min-shot", file=sys.stderr)
        raise SystemExit(1)
    if max_distance < 0 or max_distance > 64:
        print("--max-distance must be between 0 and 64", file=sys.stderr)
        raise SystemExit(1)
    if pairs_dir is not None and (count > 1 or output_dir is not None):
        print("--pairs-dir cannot be combined with --count or --output-dir", file=sys.stderr)
        raise SystemExit(1)
    if pairs_dir is not None:
        if top_pairs < 1:
            print("--top-pairs must be greater than 0", file=sys.stderr)
            raise SystemExit(1)
        batch = PlanPairMashups()
        try:
            written = batch.call(
                db_path=str(database), pairs_dir=pairs_dir, video_names=video_names,
                target_length=target_length, min_shot=min_shot, max_shot=max_shot,
                max_distance=max_distance, top_pairs=top_pairs, different_dates=different_dates,
                refine=refine, min_similarity=min_similarity, group=chosen_group,
                name=chosen_name, same_name=same_name, orientation=orientation,
                min_visual_score=min_visual_score,
            )
        except (RuntimeError, OSError, ValueError) as error:
            print(str(error), file=sys.stderr)
            raise SystemExit(1)
        print(batch_summary(count=len(written), pairs_dir=pairs_dir))
        return
    if count > 1 or output_dir is not None:
        folder = output_dir
        if folder is None:
            folder = "mashups"
        batch = PlanMashupBatch()
        def on_progress(index: int, total: int, plan: MashupPlan) -> None:
            print(f"[{index}/{total}] {plan_summary(plan=plan)}", flush=True)
        try:
            batch.call(
                db_path=str(database), output_dir=folder, count=count, video_names=video_names,
                target_length=target_length, min_shot=min_shot, max_shot=max_shot, max_distance=max_distance,
                different_dates=different_dates, refine=refine, min_similarity=min_similarity,
                group=chosen_group, name=chosen_name, same_name=same_name, max_videos=max_videos, song=song,
                on_progress=on_progress, strategy=strategy, orientation=orientation,
                min_visual_score=min_visual_score, recap_length=recap_length,
                photo_folders=photo_folders, photo_under=photo_under,
            )
        except (RuntimeError, OSError, ValueError) as error:
            print(str(error), file=sys.stderr)
            raise SystemExit(1)
        return
    song_name, shot_durations = None, None
    if song is not None:
        try:
            song_name, shot_durations = _song_plan(db_path=str(database), song=song)
        except ValueError as error:
            print(str(error), file=sys.stderr)
            raise SystemExit(1)
    planner = PlanMashup()
    try:
        plan = planner.call(
            db_path=str(database), output_path=output_path, video_names=video_names, target_length=target_length,
            min_shot=min_shot, max_shot=max_shot, max_distance=max_distance, different_dates=different_dates,
            refine=refine, min_similarity=min_similarity, group=chosen_group, name=chosen_name,
            same_name=same_name, max_videos=max_videos, song_name=song_name, shot_durations=shot_durations,
            strategy=strategy, orientation=orientation, min_visual_score=min_visual_score,
            recap_length=recap_length, photo_folders=photo_folders, photo_under=photo_under,
        )
    except (RuntimeError, OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    print(plan_summary(plan=plan))


def _text(*, value: str | None, flag: str) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    if stripped == "":
        print(f"{flag} must not be empty", file=sys.stderr)
        raise SystemExit(1)
    return stripped


def _song_plan(*, db_path: str, song: str):
    library = SongLibrary(path=db_path)
    finder = FindSongByQuery()
    found = finder.call(songs=library, query=song)
    finder_durations = FindSongDurations()
    durations = finder_durations.call(db_path=db_path, song_name=found.name)
    return found.name, durations
