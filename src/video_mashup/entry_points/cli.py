import argparse
from importlib.metadata import version

from video_mashup.entry_points.scan_subcommand import scan_subcommand


def main(argv: list[str] | None = None) -> None:
    package_version = version("video-mashup")
    parser = build_parser(package_version=package_version)
    arguments = parser.parse_args(argv)
    if arguments.command == "scan":
        scan_subcommand(
            folder=arguments.folder,
            fps=arguments.fps,
            output=arguments.output,
        )
        return
    parser.print_help()


def build_parser(*, package_version: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="video-mashup",
        description="Scan videos and fingerprint sampled frames.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=package_version,
    )
    subcommands = parser.add_subparsers(dest="command", required=False)
    scan = subcommands.add_parser(
        "scan",
        help="Sample frames from videos in a folder and write frames.json.",
    )
    scan.add_argument("folder")
    scan.add_argument("--fps", type=float, default=2.0)
    scan.add_argument("--output", default="frames.json")
    return parser


if __name__ == "__main__":
    main()
