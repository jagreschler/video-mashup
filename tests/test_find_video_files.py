from pathlib import Path

from video_builders import write_solid_video
from video_mashup.queries.find_video_files import FindVideoFiles


def test_finds_videos_recursively_sorted_and_skips_other_files(tmp_path: Path) -> None:
    nested = tmp_path / "clips"
    nested.mkdir()
    write_solid_video(path=tmp_path / "b.mp4", kind="checker", frame_count=4)
    write_solid_video(path=nested / "a.MOV", kind="circle", frame_count=4)
    write_solid_video(path=tmp_path / "c.MKV", kind="stripes", frame_count=4)
    (tmp_path / "notes.txt").write_text("not a video")
    (tmp_path / "empty.mp4").write_bytes(b"")
    (tmp_path / "photo.jpg").write_bytes(b"jpeg")

    finder = FindVideoFiles()
    found = finder.call(folder=str(tmp_path))

    assert found == ("b.mp4", "c.MKV", "clips/a.MOV")
