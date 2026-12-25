from video_mashup.presenters.render_song_choices_html import RenderSongChoicesHtml
from video_mashup.presenters.render_video_choices_html import RenderVideoChoicesHtml
from video_mashup.value_objects.form_choices import FormChoices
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
        choices: FormChoices | None = None,
    ) -> str:
        picked = choices
        if picked is None:
            picked = FormChoices()
        video_choices = RenderVideoChoicesHtml()
        topic_list = video_choices.call(topics=topics, folders=folders)
        topic_body = self._section(title="Topics", body=topic_list)
        song_choices = RenderSongChoicesHtml()
        song_body = song_choices.call(songs=songs, song_name=picked.song_name)
        form_body = f"{topic_body}\n{song_body}"
        can_make = self._can_make(topics=topics, songs=songs)
        if can_make is True:
            form_body = (
                "<form method=\"post\" action=\"/make\">\n"
                f"{topic_body}\n{song_body}\n{self._orientation(choices=picked)}\n"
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

    def _orientation(self, *, choices: FormChoices) -> str:
        landscape = ""
        portrait = ""
        if choices.orientation == "portrait":
            portrait = " checked"
        else:
            landscape = " checked"
        dates = ""
        if choices.different_dates is True:
            dates = " checked"
        body = (
            "<ul>\n"
            f"<li><label><input type=\"radio\" name=\"orientation\" value=\"landscape\"{landscape}> Landscape</label></li>\n"
            f"<li><label><input type=\"radio\" name=\"orientation\" value=\"portrait\"{portrait}> Portrait</label></li>\n"
            "</ul>\n"
            f"<label><input type=\"checkbox\" name=\"different_dates\" value=\"on\"{dates}> Different dates</label>\n"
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
