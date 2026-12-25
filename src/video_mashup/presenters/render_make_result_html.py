import html


class RenderMakeResultHtml:
    def call(self, *, song: str, clip_count: int, length_seconds: float, xml_path: str) -> str:
        safe_song = html.escape(song)
        safe_path = html.escape(xml_path)
        length = self._length(seconds=length_seconds)
        clips = "1 clip"
        if clip_count != 1:
            clips = f"{clip_count} clips"
        return (
            f"<p>{safe_song}</p>\n"
            f"<p>{clips} · {length}</p>\n"
            f"<p>{safe_path}</p>\n"
            "<p>In Filmora: File, Import Media, Import Timeline XML</p>"
        )

    def _length(self, *, seconds: float) -> str:
        whole = int(seconds)
        minutes = whole // 60
        rest = whole % 60
        return f"{minutes}:{rest:02d}"
