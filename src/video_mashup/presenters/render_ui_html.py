import html

from video_mashup.value_objects.song_cuts import SongCuts

_STYLE = """
body{font-family:sans-serif;background:#111;color:#eee;margin:32px;font-size:22px;line-height:1.6;}
h1,h2{font-weight:600;}
section{margin:48px 0;}
li{margin:16px 0;}
"""


class RenderUiHtml:
    def call(self, *, topics: tuple[tuple[str, int], ...], songs: tuple[SongCuts, ...]) -> str:
        topic_body = self._topics(topics=topics)
        song_body = self._songs(songs=songs)
        return (
            "<!DOCTYPE html>\n<html>\n<head>\n"
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            "<title>Video mash-up</title>\n"
            f"<style>{_STYLE}</style>\n</head>\n<body>\n"
            "<h1>Mash-up</h1>\n"
            f"{topic_body}\n{song_body}\n"
            "</body>\n</html>\n"
        )

    def _topics(self, *, topics: tuple[tuple[str, int], ...]) -> str:
        if len(topics) == 0:
            return self._section(title="Topics", body="<p>No topics yet. Run video-mashup scan.</p>")
        items = []
        for name, count in topics:
            safe_name = html.escape(name)
            videos = self._amount(count=count, singular="video", plural="videos")
            items.append(f"<li>{safe_name} · {videos}</li>")
        rows = "\n".join(items)
        return self._section(title="Topics", body=f"<ul>\n{rows}\n</ul>")

    def _songs(self, *, songs: tuple[SongCuts, ...]) -> str:
        if len(songs) == 0:
            return self._section(title="Songs", body="<p>No songs yet. Run video-mashup scan-song.</p>")
        items = []
        for song in songs:
            safe_name = html.escape(song.name)
            length = self._length(seconds=song.duration_seconds)
            cuts = self._amount(count=len(song.cuts), singular="cut", plural="cuts")
            items.append(f"<li>{safe_name} · {length} · {cuts}</li>")
        rows = "\n".join(items)
        return self._section(title="Songs", body=f"<ul>\n{rows}\n</ul>")

    def _section(self, *, title: str, body: str) -> str:
        return f"<section>\n<h2>{title}</h2>\n{body}\n</section>"

    def _amount(self, *, count: int, singular: str, plural: str) -> str:
        if count == 1:
            return f"1 {singular}"
        return f"{count} {plural}"

    def _length(self, *, seconds: float) -> str:
        whole = int(seconds)
        minutes = whole // 60
        rest = whole % 60
        return f"{minutes}:{rest:02d}"
