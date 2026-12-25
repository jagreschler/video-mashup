import html

from video_mashup.presenters.format_length import FormatLength


class RenderMakeResultHtml:
    def call(self, *, song: str, clip_count: int, length_seconds: float, xml_path: str) -> str:
        safe_song = html.escape(song)
        safe_path = html.escape(xml_path)
        formatter = FormatLength()
        length = formatter.call(seconds=length_seconds)
        clips = "1 clip"
        if clip_count != 1:
            clips = f"{clip_count} clips"
        return (
            f"<p>{safe_song}</p>\n"
            f"<p>{clips} · {length}</p>\n"
            f"<p>{safe_path}</p>\n"
            "<p>In Filmora: File, Import Media, Import Timeline XML</p>"
        )
