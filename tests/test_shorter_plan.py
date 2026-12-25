import json
from pathlib import Path

import pytest

from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.commands.export_timeline import ExportTimeline
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.queries.build_song_durations import BuildSongDurations
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts

_CUTS = tuple(float(second) for second in range(6, 180, 6))


def test_too_little_footage_raises_and_writes_nothing(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, landscape=3, portrait=0)
    output = tmp_path / "sunset-01.json"
    with pytest.raises(NotEnoughContentError, match="There's not enough content for a full video"):
        _plan(db_path=db_path, output=output)
    assert output.exists() is False
    history = MashupHistory(path=str(db_path))
    assert len(history.list_all()) == 0


def test_allow_shorter_saves_the_song_prefix(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, landscape=3, portrait=0)
    output = tmp_path / "sunset-01.json"
    plan = _plan(db_path=db_path, output=output, allow_shorter=True)
    assert plan.total_duration_seconds < 180.0
    assert len(plan.shots) < len(_DURATIONS)
    for index, shot in enumerate(plan.shots):
        assert shot.duration_seconds == _DURATIONS[index]
    _assert_no_overlap(shots=plan.shots)
    assert output.is_file()
    history = MashupHistory(path=str(db_path))
    assert len(history.list_all()) == 1
    saved = json.loads(output.read_text())
    assert saved["song_name"] == "sunset"


def test_longest_shorter_plan_wins_when_the_start_matters(tmp_path: Path) -> None:
    videos = (("2024-01-02-hike.mp4", 30, 64, 48), ("2024-01-03-clip_a.mp4", 30, 64, 48), ("2024-01-03-clip_b.mp4", 30, 64, 48))
    db_path = _library(tmp_path=tmp_path, landscape=0, portrait=0, videos=videos)
    plan = _plan(db_path=db_path, output=tmp_path / "sunset-01.json", allow_shorter=True, different_dates=True)
    assert plan.total_duration_seconds == 66.0


def test_enough_footage_keeps_the_same_plan(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, landscape=7, portrait=0)
    plain = _plan(db_path=db_path, output=tmp_path / "plain.json", save=False)
    shorter = _plan(db_path=db_path, output=tmp_path / "shorter.json", allow_shorter=True, save=False)
    assert plain.shots == shorter.shots
    assert plain.total_duration_seconds == 180.0


def test_full_plan_in_one_shape_beats_a_shorter_plan(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, landscape=2, portrait=7)
    plan = _plan(db_path=db_path, output=tmp_path / "sunset-01.json", allow_shorter=True, save=False)
    assert plan.total_duration_seconds == 180.0
    assert len(plan.shots) == len(_DURATIONS)
    for shot in plan.shots:
        assert Path(shot.video_path).name.startswith("portrait_")


def test_no_clip_fits_keeps_todays_error(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, landscape=3, portrait=0)
    cuts = (40.0,) + tuple(float(second) for second in range(46, 180, 6))
    durations = _song_durations(cuts=cuts, duration=180.0)
    with pytest.raises(RuntimeError, match="Could not build a mash-up plan from the scanned videos"):
        _plan(db_path=db_path, output=tmp_path / "off.json", durations=durations)
    with pytest.raises(RuntimeError, match="Could not build a mash-up plan from the scanned videos"):
        _plan(db_path=db_path, output=tmp_path / "on.json", durations=durations, allow_shorter=True)


def test_shorter_plan_exports_with_the_song(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, landscape=3, portrait=0)
    output = tmp_path / "sunset-01.json"
    _plan(db_path=db_path, output=output, allow_shorter=True)
    xml_path = tmp_path / "sunset-01.xml"
    exporter = ExportTimeline()
    exporter.call(project_path=str(output), output_path=str(xml_path), fps=30, name="sunset-01", db_path=str(db_path))
    text = xml_path.read_text()
    assert "sunset.mp4" in text and "audio-clip-1" in text


def _library(*, tmp_path: Path, landscape: int, portrait: int, videos=None) -> Path:
    folder = tmp_path / "beach"
    folder.mkdir()
    if videos is None:
        videos = _named(prefix="clip", count=landscape, size=(64, 48))
        videos = videos + _named(prefix="portrait", count=portrait, size=(48, 64))
    for name, seconds, width, height in videos:
        write_solid_video(path=folder / name, kind="checker", frame_count=seconds * 10, fps=10.0, width=width, height=height)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=folder, db_path=db_path)
    song_path = tmp_path / "sunset.mp4"
    write_solid_video(path=song_path, kind="stripes", frame_count=1800, fps=10.0)
    library = SongLibrary(path=str(db_path))
    song = SongCuts(name="sunset", source_path=str(song_path), audio_path=None, duration_seconds=180.0, cuts=_CUTS, created_at="2026-12-25T00:00:00+00:00")
    library.save(song=song)
    return db_path


def _named(*, prefix: str, count: int, size: tuple[int, int]) -> tuple:
    letters = "abcdefg"
    rows = []
    for index in range(count):
        rows.append((f"{prefix}_{letters[index]}.mp4", 30, size[0], size[1]))
    return tuple(rows)


def _song_durations(*, cuts: tuple[float, ...], duration: float) -> tuple[float, ...]:
    song = SongCuts(
        name="sunset", source_path="sunset.mp4", audio_path=None, duration_seconds=duration,
        cuts=cuts, created_at="2026-12-25T00:00:00+00:00",
    )
    builder = BuildSongDurations()
    return builder.call(song=song)


def _plan(*, db_path: Path, output: Path, allow_shorter: bool = False, save: bool = True, durations=None, different_dates: bool = False):
    chosen = _DURATIONS if durations is None else durations
    planner = PlanMashup()
    return planner.call(
        db_path=str(db_path), output_path=str(output), video_names=(), target_length=180.0,
        min_shot=2.0, max_shot=5.0, max_distance=10, strategy="variety", song_name="sunset",
        shot_durations=chosen, allow_shorter=allow_shorter, save=save, different_dates=different_dates,
    )


def _assert_no_overlap(*, shots) -> None:
    spans: dict[str, list[tuple[float, float]]] = {}
    for shot in shots:
        spans.setdefault(shot.video_path, []).append((shot.in_seconds, shot.out_seconds))
    for items in spans.values():
        ordered = sorted(items)
        for index in range(1, len(ordered)):
            assert ordered[index][0] + 0.0005 >= ordered[index - 1][1]


_DURATIONS = _song_durations(cuts=_CUTS, duration=180.0)
