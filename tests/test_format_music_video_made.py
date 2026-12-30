from video_mashup.presenters.format_music_video_made import FormatMusicVideoMade
from video_mashup.value_objects.export_result import ExportResult


def test_format_music_video_made_shows_song_clips_and_length() -> None:
    made = ExportResult(
        shot_count=3, duration_seconds=4.0, duration_frames=120, fps=30,
        output_path="/tmp/sunset.xml",
    )
    formatter = FormatMusicVideoMade()
    text = formatter.call(song_name="sunset", made=made)
    assert "sunset" in text
    assert "3 clips" in text
    assert "0:04" in text
