import argparse
from importlib.metadata import version

from video_mashup.entry_points.candidates_subcommand import candidates_subcommand
from video_mashup.entry_points.embed_subcommand import embed_subcommand
from video_mashup.entry_points.export_subcommand import export_subcommand
from video_mashup.entry_points.plan_subcommand import plan_subcommand
from video_mashup.entry_points.preview_subcommand import preview_subcommand
from video_mashup.entry_points.prune_subcommand import prune_subcommand
from video_mashup.entry_points.scan_audio_subcommand import scan_audio_subcommand
from video_mashup.entry_points.scan_song_subcommand import scan_song_subcommand
from video_mashup.entry_points.scan_subcommand import scan_subcommand


def main(argv: list[str] | None = None) -> None:
    package_version = version("video-mashup")
    parser = build_parser(package_version=package_version)
    arguments = parser.parse_args(argv)
    if arguments.command == "scan":
        scan_subcommand(folder=arguments.folder, fps=arguments.fps, db_path=arguments.db, group=arguments.group)
        return
    if arguments.command == "scan-audio":
        scan_audio_subcommand(folder=arguments.folder, db_path=arguments.db)
        return
    if arguments.command == "scan-song":
        scan_song_subcommand(
            path=arguments.path, name=arguments.name, audio_path=arguments.audio,
            threshold=arguments.threshold, min_gap=arguments.min_gap, db_path=arguments.db,
            force=arguments.force,
        )
        return
    if arguments.command == "candidates":
        candidates_subcommand(
            db_path=arguments.db, max_distance=arguments.max_distance, top_pairs=arguments.top_pairs,
            top_cuts=arguments.top_cuts, report_path=arguments.report, open_browser=arguments.no_open is False,
            different_dates=arguments.different_dates, group=arguments.group,
            min_similarity=arguments.min_similarity, visual_score=arguments.no_visual_score is False,
            name=arguments.name, same_name=arguments.same_name,
        )
        return
    if arguments.command == "plan":
        plan_subcommand(
            video_names=tuple(arguments.videos), db_path=arguments.db, output_path=arguments.output,
            target_length=arguments.target_length, min_shot=arguments.min_shot, max_shot=arguments.max_shot,
            max_distance=arguments.max_distance, different_dates=arguments.different_dates,
            min_similarity=arguments.min_similarity, refine=arguments.no_refine is False,
            group=arguments.group, name=arguments.name, same_name=arguments.same_name,
            pairs_dir=arguments.pairs_dir, top_pairs=arguments.top_pairs,
            max_videos=arguments.max_videos, count=arguments.count, output_dir=arguments.output_dir,
            song=arguments.song, strategy=arguments.strategy,
        )
        return
    if arguments.command == "preview":
        preview_subcommand(path=arguments.path, output_path=arguments.output, open_browser=arguments.no_open is False)
        return
    if arguments.command == "export":
        export_subcommand(
            project_path=arguments.project, output_path=arguments.output, fps=arguments.fps, name=arguments.name,
            db_path=arguments.db, audio_path=arguments.audio,
        )
        return
    if arguments.command == "prune":
        prune_subcommand(folder=arguments.folder, db_path=arguments.db)
        return
    if arguments.command == "embed":
        embed_subcommand(db_path=arguments.db, group=arguments.group, batch_size=arguments.batch_size)
        return
    parser.print_help()


def build_parser(*, package_version: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="video-mashup", description="Scan videos, plan a mash-up, and export a Filmora timeline.",
    )
    parser.add_argument("--version", action="version", version=package_version)
    subcommands = parser.add_subparsers(dest="command", required=False)
    scan = subcommands.add_parser("scan", help="Sample frames from videos in a folder and store fingerprints.")
    scan.add_argument("folder")
    scan.add_argument("--fps", type=float, default=2.0)
    scan.add_argument("--db", default=None)
    scan.add_argument("--group", default=None)
    scan_audio = subcommands.add_parser("scan-audio", help="Index audio files so export can attach a matching song track.")
    scan_audio.add_argument("folder")
    scan_audio.add_argument("--db", default=None)
    scan_song = subcommands.add_parser("scan-song", help="Detect scene cuts in finished music videos and save them.")
    scan_song.add_argument("path")
    scan_song.add_argument("--name", default=None)
    scan_song.add_argument("--audio", default=None)
    scan_song.add_argument("--threshold", type=float, default=0.35)
    scan_song.add_argument("--min-gap", type=float, default=1.5)
    scan_song.add_argument("--db", default=None)
    scan_song.add_argument("--force", action="store_true")
    candidates = subcommands.add_parser("candidates", help="Rank video pairs that share match-cut frames.")
    candidates.add_argument("--db", default=None)
    candidates.add_argument("--max-distance", type=int, default=10)
    candidates.add_argument("--top-pairs", type=int, default=20)
    candidates.add_argument("--top-cuts", type=int, default=6)
    candidates.add_argument("--report", default=None)
    candidates.add_argument("--no-open", action="store_true")
    candidates.add_argument("--different-dates", action="store_true")
    candidates.add_argument("--group", default=None)
    candidates.add_argument("--min-similarity", type=float, default=0.65)
    candidates.add_argument("--no-visual-score", action="store_true")
    candidates.add_argument("--name", default=None)
    candidates.add_argument("--same-name", action="store_true")
    plan = subcommands.add_parser("plan", help="Build a match-cut mash-up plan and write a JSON project file.")
    plan.add_argument("videos", nargs="*")
    plan.add_argument("--db", default=None)
    plan.add_argument("--output", default="mashup.json")
    plan.add_argument("--target-length", type=float, default=30.0)
    plan.add_argument("--min-shot", type=float, default=2.0)
    plan.add_argument("--max-shot", type=float, default=5.0)
    plan.add_argument("--max-distance", type=int, default=10)
    plan.add_argument("--different-dates", action="store_true")
    plan.add_argument("--min-similarity", type=float, default=0.65)
    plan.add_argument("--no-refine", action="store_true")
    plan.add_argument("--group", default=None)
    plan.add_argument("--name", default=None)
    plan.add_argument("--same-name", action="store_true")
    plan.add_argument("--pairs-dir", default=None)
    plan.add_argument("--top-pairs", type=int, default=20)
    plan.add_argument("--max-videos", type=int, default=8)
    plan.add_argument("--count", type=int, default=1)
    plan.add_argument("--output-dir", default=None)
    plan.add_argument("--song", default=None)
    plan.add_argument("--strategy", choices=("smooth", "variety"), default="smooth")
    preview = subcommands.add_parser("preview", help="Write an HTML gallery of planned mash-ups.")
    preview.add_argument("path")
    preview.add_argument("--output", default=None)
    preview.add_argument("--no-open", action="store_true")
    export = subcommands.add_parser("export", help="Write a Final Cut Pro 7 XML timeline from a mash-up project.")
    export.add_argument("project", nargs="?", default=None)
    export.add_argument("--output", default=None)
    export.add_argument("--fps", type=int, default=30)
    export.add_argument("--name", default=None)
    export.add_argument("--db", default=None)
    export.add_argument("--audio", default=None)
    prune = subcommands.add_parser("prune", help="Remove cached videos and mash-up history whose files are no longer on disk.")
    prune.add_argument("folder", nargs="?", default=None)
    prune.add_argument("--db", default=None)
    embed = subcommands.add_parser("embed", help="Store DINOv2 embeddings for scanned frames.")
    embed.add_argument("--group", default=None)
    embed.add_argument("--db", default=None)
    embed.add_argument("--batch-size", type=int, default=32)
    return parser


if __name__ == "__main__":
    main()
