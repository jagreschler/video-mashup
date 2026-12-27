import json
from pathlib import Path

from mashup_output_helpers import timestamped_outputs
from short_library_helpers import scan
from video_builders import write_solid_video
from video_mashup.commands.make_seamless_mashup import MakeSeamlessMashup


def test_make_seamless_mashup_uses_four_to_eight_second_shots(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    maker = MakeSeamlessMashup()
    maker.call(
        db_path=str(db_path), output_folder=str(tmp_path), orientation="landscape",
        different_dates=False, target_length=12.0, topic="beach",
    )
    json_files = timestamped_outputs(folder=tmp_path, ending="beach", extension="json")
    assert len(json_files) == 1
    plan = json.loads(json_files[0].read_text())
    settings = plan["settings"]
    assert settings["min_shot_seconds"] == 4.0
    assert settings["max_shot_seconds"] == 8.0
    shots = plan["shots"]
    assert len(shots) > 0
    for shot in shots:
        duration = shot["duration_seconds"]
        assert duration + 0.0005 >= 4.0
        assert duration - 0.0005 <= 8.0


def _library(*, tmp_path: Path) -> Path:
    folder = tmp_path / "videos"
    folder.mkdir()
    write_solid_video(path=folder / "beach.mp4", kind="checker", frame_count=120, fps=10.0)
    write_solid_video(path=folder / "sunset.mp4", kind="stripes", frame_count=120, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan(folder=folder, db_path=db_path)
    return db_path
