import sys
from pathlib import Path

from video_mashup.commands.scan_videos import ScanVideos
from video_mashup.value_objects.frame_index import FrameIndex


def scan_subcommand(*, folder: str, fps: float, output: str) -> None:
    folder_path = Path(folder)
    if folder_path.is_dir() is False:
        print(f"Folder not found: {folder}", file=sys.stderr)
        raise SystemExit(1)
    if fps <= 0:
        print("--fps must be greater than 0", file=sys.stderr)
        raise SystemExit(1)
    scanner = ScanVideos()
    try:
        index = scanner.call(folder=folder, sample_fps=fps, output=output)
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    summary = _summary(index=index, output=output)
    print(summary)


def _summary(*, index: FrameIndex, output: str) -> str:
    video_count = len(index.videos)
    frame_count = 0
    for video in index.videos:
        frame_count = frame_count + len(video.frames)
    video_word = "videos"
    if video_count == 1:
        video_word = "video"
    frame_word = "frames"
    if frame_count == 1:
        frame_word = "frame"
    return f"Scanned {video_count} {video_word}, {frame_count} {frame_word} -> {output}"
