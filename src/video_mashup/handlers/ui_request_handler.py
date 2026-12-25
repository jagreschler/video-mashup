from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from video_mashup.commands.make_mashup import MakeMashup
from video_mashup.presenters.render_make_result_html import RenderMakeResultHtml
from video_mashup.presenters.render_ui_html import RenderUiHtml
from video_mashup.queries.find_groups import FindGroups
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.song_library import SongLibrary

_FORM_LIMIT = 4096


class UiRequestHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, db_path: str, **kwargs) -> None:
        self.db_path = db_path
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:
        if self._host_ok() is False:
            self._send(status=403, body="Forbidden")
            return
        parsed = urlparse(self.path)
        if parsed.path != "/":
            self._send(status=404, body="Not found")
            return
        self._send(status=200, body=self._page())

    def do_POST(self) -> None:
        if self._host_ok() is False:
            self._send(status=403, body="Forbidden")
            return
        parsed = urlparse(self.path)
        if parsed.path != "/make":
            self._send(status=404, body="Not found")
            return
        if self._origin_ok() is False:
            self._send(status=403, body="Forbidden")
            return
        fields = self._fields()
        if fields is None:
            self._result(status=400, error="The form is too large.")
            return
        topic = fields.get("topic")
        song = fields.get("song")
        orientation = fields.get("orientation")
        problem = self._choice_problem(topic=topic, song=song, orientation=orientation)
        if problem is not None:
            self._result(status=400, error=problem)
            return
        try:
            maker = MakeMashup()
            made = maker.call(
                db_path=self.db_path, folder=".", topic=topic, song_name=song, orientation=orientation,
            )
        except (RuntimeError, OSError, ValueError) as error:
            self._result(status=200, error=str(error))
            return
        presenter = RenderMakeResultHtml()
        page = presenter.call(song=made[0], clip_count=made[1], length_seconds=made[2], xml_path=made[3])
        self._send(status=200, body=page)

    def log_message(self, format: str, *args) -> None:
        return

    def _host_ok(self) -> bool:
        host = self.headers.get("Host")
        address_info = self.server.server_address
        port = address_info[1]
        return host == f"127.0.0.1:{port}" or host == f"localhost:{port}"

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        address_info = self.server.server_address
        port = address_info[1]
        return origin == f"http://127.0.0.1:{port}" or origin == f"http://localhost:{port}"

    def _fields(self) -> dict[str, str] | None:
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            return None
        length = int(raw_length)
        if length > _FORM_LIMIT:
            return None
        raw = self.rfile.read(length)
        text = raw.decode()
        parsed = parse_qs(text, keep_blank_values=True)
        fields = {}
        for key, values in parsed.items():
            fields[key] = values[0]
        return fields

    def _choice_problem(self, *, topic: str | None, song: str | None, orientation: str | None) -> str | None:
        if topic is None or song is None or orientation is None:
            return "Choose a topic, a song, and a shape."
        if orientation != "landscape" and orientation != "portrait":
            return "Choose Landscape or Portrait."
        store = FingerprintStore(path=self.db_path)
        with store:
            videos = store.list_videos()
        finder = FindGroups()
        topics = finder.call(videos=videos)
        known = False
        for name, _count in topics:
            if name == topic and name != "(ungrouped)":
                known = True
        if known is False:
            return f"Unknown topic: {topic}"
        library = SongLibrary(path=self.db_path)
        found = library.find(name=song)
        if found is None:
            return f"Unknown song: {song}"
        return None

    def _page(self) -> str:
        store = FingerprintStore(path=self.db_path)
        with store:
            videos = store.list_videos()
        finder = FindGroups()
        topics = finder.call(videos=videos)
        library = SongLibrary(path=self.db_path)
        songs = library.list_all()
        presenter = RenderUiHtml()
        return presenter.call(topics=topics, songs=songs)

    def _result(self, *, status: int, error: str) -> None:
        presenter = RenderMakeResultHtml()
        page = presenter.call(error=error)
        self._send(status=status, body=page)

    def _send(self, *, status: int, body: str) -> None:
        data = body.encode()
        try:
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
