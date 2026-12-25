import html

from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.value_objects.song_cuts import SongCuts


class RenderSongChoicesHtml:
    def call(self, *, songs: tuple[SongCuts, ...], song_name: str | None) -> str:
        if len(songs) == 0:
            return self._section(body="<p>No songs yet. Run video-mashup scan-song.</p>")
        items = []
        amount = FormatAmount()
        for song in songs:
            safe_name = html.escape(song.name)
            length = self._length(seconds=song.duration_seconds)
            cuts = amount.call(count=len(song.cuts), singular="cut", plural="cuts")
            text = f"{safe_name} · {length} · {cuts}"
            value = html.escape(song.name, quote=True)
            checked = ""
            if song_name is not None and song.name == song_name:
                checked = " checked"
            items.append(
                f"<li><label><input type=\"radio\" name=\"song\" value=\"{value}\" required{checked}> {text}</label></li>"
            )
        rows = "\n".join(items)
        return self._section(body=f"<ul>\n{rows}\n</ul>")

    def _section(self, *, body: str) -> str:
        return f"<section>\n<h2>Songs</h2>\n{body}\n</section>"

    def _length(self, *, seconds: float) -> str:
        whole = int(seconds)
        minutes = whole // 60
        rest = whole % 60
        return f"{minutes}:{rest:02d}"
