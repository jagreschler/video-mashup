from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.presenters.format_length import FormatLength
from video_mashup.value_objects.export_result import ExportResult


class FormatMusicVideoMade:
    def call(self, *, song_name: str, made: ExportResult) -> str:
        formatter = FormatLength()
        length = formatter.call(seconds=made.duration_seconds)
        amount = FormatAmount()
        clips = amount.call(count=made.shot_count, singular="clip", plural="clips")
        text = f"Made {song_name} ({clips}, {length}) -> {made.output_path}"
        return text
