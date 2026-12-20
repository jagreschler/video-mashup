import sys
import webbrowser
from pathlib import Path

from video_mashup.commands.rank_candidates import RankCandidates
from video_mashup.entry_points.candidates_summary import candidates_summary
from video_mashup.queries.default_db_path import DefaultDbPath
from video_mashup.queries.default_report_path import DefaultReportPath


def candidates_subcommand(
    *,
    db_path: str | None,
    max_distance: int,
    top_pairs: int,
    top_cuts: int,
    report_path: str | None,
    open_browser: bool,
    different_dates: bool,
    group: str | None,
    min_similarity: float,
    visual_score: bool,
    name: str | None = None,
    same_name: bool = False,
    orientation: str | None = None,
) -> None:
    if min_similarity < 0.0 or min_similarity > 1.0:
        print("--min-similarity must be between 0.0 and 1.0", file=sys.stderr)
        raise SystemExit(1)
    chosen_group = group
    if chosen_group is not None:
        chosen_group = chosen_group.strip()
        if chosen_group == "":
            print("--group must not be empty", file=sys.stderr)
            raise SystemExit(1)
    chosen_name = name
    if chosen_name is not None:
        chosen_name = chosen_name.strip()
        if chosen_name == "":
            print("--name must not be empty", file=sys.stderr)
            raise SystemExit(1)
    chosen_db = db_path
    if chosen_db is None:
        default_db = DefaultDbPath()
        chosen_db = default_db.call()
    database = Path(chosen_db).expanduser()
    if database.is_file() is False:
        print(f"Database not found: {chosen_db}", file=sys.stderr)
        raise SystemExit(1)
    if max_distance < 0 or max_distance > 64:
        print("--max-distance must be between 0 and 64", file=sys.stderr)
        raise SystemExit(1)
    if top_pairs <= 0:
        print("--top-pairs must be greater than 0", file=sys.stderr)
        raise SystemExit(1)
    if top_cuts <= 0:
        print("--top-cuts must be greater than 0", file=sys.stderr)
        raise SystemExit(1)
    chosen_report = report_path
    if chosen_report is None:
        default_report = DefaultReportPath()
        chosen_report = default_report.call()
    ranker = RankCandidates()
    try:
        result = ranker.call(
            db_path=str(database),
            max_distance=max_distance,
            top_pairs=top_pairs,
            top_cuts=top_cuts,
            report_path=chosen_report,
            different_dates=different_dates,
            group=chosen_group,
            min_similarity=min_similarity,
            visual_score=visual_score,
            name=chosen_name,
            same_name=same_name,
            orientation=orientation,
        )
    except (RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    summary = candidates_summary(result=result)
    print(summary)
    if open_browser:
        report = Path(chosen_report).expanduser()
        resolved = report.resolve()
        webbrowser.open(resolved.as_uri())
