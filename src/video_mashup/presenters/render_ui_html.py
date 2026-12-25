import html

from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.presenters.render_video_choices_html import RenderVideoChoicesHtml
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.video_folder import VideoFolder

_STYLE = """
body{font-family:sans-serif;background:#111;color:#eee;margin:32px;font-size:22px;line-height:1.6;padding-bottom:140px;}
h1,h2{font-weight:600;}
section{margin:36px 0;}
ul{list-style:none;padding:0;}
li{margin:16px 0;}
label{display:block;cursor:pointer;}
details{margin:8px 0 8px 24px;}
.bar{position:fixed;bottom:0;left:0;right:0;background:#111;padding:16px 32px;}
button{font-size:22px;padding:8px 24px;}
"""


class RenderUiHtml:
    def call(
        self,
        *,
        topics: tuple[tuple[str, int], ...],
        songs: tuple[SongCuts, ...],
        folders: tuple[VideoFolder, ...],
        message_html: str | None = None,
    ) -> str:
        choices = RenderVideoChoicesHtml()
        topic_list = choices.call(topics=topics, folders=folders)
        topic_body = self._section(title="Topics", body=topic_list)
        song_body = self._songs(songs=songs)
        form_body = f"{topic_body}\n{song_body}"
        can_make = self._can_make(topics=topics, songs=songs)
        if can_make is True:
            form_body = (
                "<form method=\"post\" action=\"/make\">\n"
                f"{topic_body}\n{song_body}\n{self._orientation()}\n"
                "<div class=\"bar\"><button type=\"submit\">Make</button></div>\n"
                "</form>"
            )
        message = ""
        if message_html is not None:
            message = f"{message_html}\n"
        return (
            "<!DOCTYPE html>\n<html>\n<head>\n"
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            "<title>Video mash-up</title>\n"
            f"<style>{_STYLE}</style>\n</head>\n<body>\n"
            "<h1>Mash-up</h1>\n"
            f"{message}{form_body}\n"
            "</body>\n</html>\n"
        )

    def _songs(self, *, songs: tuple[SongCuts, ...]) -> str:
        if len(songs) == 0:
            return self._section(title="Songs", body="<p>No songs yet. Run video-mashup scan-song.</p>")
        items = []
        amount = FormatAmount()
        for song in songs:
            safe_name = html.escape(song.name)
            length = self._length(seconds=song.duration_seconds)
            cuts = amount.call(count=len(song.cuts), singular="cut", plural="cuts")
            text = f"{safe_name} · {length} · {cuts}"
            value = html.escape(song.name, quote=True)
            items.append(
                f"<li><label><input type=\"radio\" name=\"song\" value=\"{value}\" required> {text}</label></li>"
            )
        rows = "\n".join(items)
        return self._section(title="Songs", body=f"<ul>\n{rows}\n</ul>")

    def _orientation(self) -> str:
        body = (
            "<ul>\n"
            "<li><label><input type=\"radio\" name=\"orientation\" value=\"landscape\" checked> Landscape</label></li>\n"
            "<li><label><input type=\"radio\" name=\"orientation\" value=\"portrait\"> Portrait</label></li>\n"
            "</ul>\n"
            "<label><input type=\"checkbox\" name=\"different_dates\" value=\"on\"> Different dates</label>\n"
            "<p>When checked, videos from the same date won't play back to back.</p>"
        )
        return self._section(title="Shape", body=body)

    def _can_make(self, *, topics: tuple[tuple[str, int], ...], songs: tuple[SongCuts, ...]) -> bool:
        if len(songs) == 0:
            return False
        for name, _count in topics:
            if name != "(ungrouped)":
                return True
        return False

    def _section(self, *, title: str, body: str) -> str:
        return f"<section>\n<h2>{title}</h2>\n{body}\n</section>"

    def _length(self, *, seconds: float) -> str:
        whole = int(seconds)
        minutes = whole // 60
        rest = whole % 60
        return f"{minutes}:{rest:02d}"
