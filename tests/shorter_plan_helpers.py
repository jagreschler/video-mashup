from pathlib import Path

from scan_helpers import scan_folder
from video_builders import write_solid_video
from song_cut_helpers import save_song_cuts
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.queries.build_song_segments import BuildSongSegments
from video_mashup.value_objects.song_cuts import SongCuts

CUTS = tuple(float(second) for second in range(6, 180, 6))


def library(*, tmp_path: Path, landscape: int, portrait: int, videos=None) -> Path:
    folder = tmp_path / "beach"
    folder.mkdir()
    if videos is None:
        videos = named(prefix="clip", count=landscape, size=(64, 48))
        videos = videos + named(prefix="portrait", count=portrait, size=(48, 64))
    for name, seconds, width, height in videos:
        write_solid_video(
            path=folder / name, kind="checker", frame_count=seconds * 10, fps=10.0, width=width, height=height,
        )
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=folder, db_path=db_path)
    song_path = tmp_path / "sunset.mp4"
    write_solid_video(path=song_path, kind="stripes", frame_count=1800, fps=10.0)
    song = SongCuts(
        name="sunset", source_path=str(song_path), audio_path=None, duration_seconds=180.0,
        cuts=CUTS, created_at="2026-12-25T00:00:00+00:00",
    )
    save_song_cuts(db_path=db_path, song=song)
    return db_path


def named(*, prefix: str, count: int, size: tuple[int, int]) -> tuple:
    letters = "abcdefg"
    rows = []
    for index in range(count):
        rows.append((f"{prefix}_{letters[index]}.mp4", 30, size[0], size[1]))
    return tuple(rows)


def song_durations(*, cuts: tuple[float, ...], duration: float) -> tuple[float, ...]:
    song = SongCuts(
        name="sunset", source_path="sunset.mp4", audio_path=None, duration_seconds=duration,
        cuts=cuts, created_at="2026-12-25T00:00:00+00:00",
    )
    builder = BuildSongSegments()
    segments = builder.call(cuts=song.cuts, duration_seconds=song.duration_seconds)
    intervals = []
    for segment in segments:
        intervals.append(round(segment.end_seconds - segment.start_seconds, 3))
    if len(intervals) >= 2 and intervals[-1] < 0.5:
        merged = round(intervals[-2] + intervals[-1], 3)
        intervals[-2] = merged
        intervals.pop()
    return tuple(intervals)


def plan(
    *, db_path: Path, output: Path, allow_shorter: bool = False, save: bool = True,
    durations=None, different_dates: bool = False,
):
    chosen = DURATIONS if durations is None else durations
    planner = PlanMashup()
    return planner.call(
        db_path=str(db_path), output_path=str(output), video_names=(), target_length=180.0,
        min_shot=2.0, max_shot=5.0, max_distance=10, strategy="variety", song_name="sunset",
        shot_durations=chosen, allow_shorter=allow_shorter, save=save, different_dates=different_dates,
    )


def assert_no_overlap(*, shots) -> None:
    spans: dict[str, list[tuple[float, float]]] = {}
    for shot in shots:
        items = spans.get(shot.video_path)
        if items is None:
            items = []
            spans[shot.video_path] = items
        items.append((shot.in_seconds, shot.out_seconds))
    for items in spans.values():
        ordered = sorted(items)
        for index in range(1, len(ordered)):
            assert ordered[index][0] + 0.0005 >= ordered[index - 1][1]


DURATIONS = song_durations(cuts=CUTS, duration=180.0)
