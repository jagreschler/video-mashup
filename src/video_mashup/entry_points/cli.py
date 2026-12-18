import argparse
from importlib.metadata import version

from video_mashup.entry_points.candidates_subcommand import candidates_subcommand
from video_mashup.entry_points.scan_subcommand import scan_subcommand


def main(argv: list[str] | None = None) -> None:
    package_version = version("video-mashup")
    parser = build_parser(package_version=package_version)
    arguments = parser.parse_args(argv)
    if arguments.command == "scan":
        scan_subcommand(
            folder=arguments.folder,
            fps=arguments.fps,
            db_path=arguments.db,
        )
        return
    if arguments.command == "candidates":
        candidates_subcommand(
            db_path=arguments.db,
            max_distance=arguments.max_distance,
            top_pairs=arguments.top_pairs,
            top_cuts=arguments.top_cuts,
            report_path=arguments.report,
            open_browser=arguments.no_open is False,
        )
        return
    parser.print_help()


def build_parser(*, package_version: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="video-mashup",
        description="Scan videos and rank match-cut candidates.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=package_version,
    )
    subcommands = parser.add_subparsers(dest="command", required=False)
    scan = subcommands.add_parser(
        "scan",
        help="Sample frames from videos in a folder and store fingerprints.",
    )
    scan.add_argument("folder")
    scan.add_argument("--fps", type=float, default=2.0)
    scan.add_argument("--db", default=None)
    candidates = subcommands.add_parser(
        "candidates",
        help="Rank video pairs that share match-cut frames.",
    )
    candidates.add_argument("--db", default=None)
    candidates.add_argument("--max-distance", type=int, default=10)
    candidates.add_argument("--top-pairs", type=int, default=20)
    candidates.add_argument("--top-cuts", type=int, default=6)
    candidates.add_argument("--report", default=None)
    candidates.add_argument("--no-open", action="store_true")
    return parser


if __name__ == "__main__":
    main()
