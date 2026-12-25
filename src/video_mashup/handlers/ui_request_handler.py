import html
import sqlite3
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from video_mashup.commands.make_mashup import MakeMashup
from video_mashup.presenters.render_make_result_html import RenderMakeResultHtml
from video_mashup.presenters.render_ui_html import RenderUiHtml
from video_mashup.queries.find_groups import FindGroups
from video_mashup.queries.find_topic_folders import FindTopicFolders
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.song_library import SongLibrary

_FORM_LIMIT = 4096


class UiRequestHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, db_path: str, **kwargs) -> None:
        self.db_path = db_path
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:
        if self._allowed(header="Host", prefix="") is False:
            self._send(status=403, body="Forbidden")
            return
        parsed = urlparse(self.path)
        if parsed.path != "/" and parsed.path != "/make":
            self._send(status=404, body="Not found")
            return
        self._send(status=200, body=self._page())

    def do_POST(self) -> None:
        if self._allowed(header="Host", prefix="") is False:
            self._send(status=403, body="Forbidden")
            return
        parsed = urlparse(self.path)
        if parsed.path != "/make":
            self._send(status=404, body="Not found")
            return
        if self._allowed(header="Origin", prefix="http://") is False:
            self._send(status=403, body="Forbidden")
            return
        fields = self._fields()
        if fields is None:
            self._answer(status=400, message_html="<p>The form could not be read.</p>")
            return
        choice = fields.get("topic")
        song = fields.get("song")
        orientation = fields.get("orientation")
        parsed_choice = None
        if choice is not None:
            parsed_choice = self._choice(raw=choice)
        if parsed_choice is None or song is None or orientation is None:
            self._answer(status=400, message_html="<p>Choose a topic, a song, and a shape.</p>")
            return
        topic, folder = parsed_choice
        if orientation != "landscape" and orientation != "portrait":
            self._answer(status=400, message_html="<p>Choose Landscape or Portrait.</p>")
            return
        try:
            maker = MakeMashup()
            made = maker.call(
                db_path=self.db_path, output_folder=".", topic=topic, song_name=song,
                orientation=orientation, folder=folder,
            )
        except (RuntimeError, OSError, ValueError, sqlite3.Error) as error:
            safe_error = html.escape(str(error))
            self._answer(status=400, message_html=f"<p>{safe_error}</p>")
            return
        presenter = RenderMakeResultHtml()
        message = presenter.call(
            song=song, clip_count=made.shot_count, length_seconds=made.duration_seconds, xml_path=made.output_path,
        )
        self._answer(status=200, message_html=message)

    def log_message(self, format: str, *args) -> None:
        return

    def _allowed(self, *, header: str, prefix: str) -> bool:
        value = self.headers.get(header)
        port = self.server.server_address[1]
        return value == f"{prefix}127.0.0.1:{port}" or value == f"{prefix}localhost:{port}"

    def _choice(self, *, raw: str) -> tuple[str, str | None] | None:
        if "=" not in raw:
            return raw, None
        parsed = parse_qs(raw, keep_blank_values=True)
        topics = parsed.get("topic")
        if topics is None or len(topics) == 0 or topics[0] == "":
            return None
        if "folder" not in parsed:
            return topics[0], None
        return topics[0], parsed["folder"][0]

    def _fields(self) -> dict[str, str] | None:
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            return None
        try:
            length = int(raw_length)
        except ValueError:
            return None
        if length < 0 or length > _FORM_LIMIT:
            return None
        raw = self.rfile.read(length)
        try:
            text = raw.decode()
        except UnicodeDecodeError:
            return None
        parsed = parse_qs(text, keep_blank_values=True)
        fields = {}
        for key, values in parsed.items():
            fields[key] = values[0]
        return fields

    def _page(self, *, message_html: str | None = None) -> str:
        store = FingerprintStore(path=self.db_path)
        with store:
            videos = store.list_videos()
        finder = FindGroups()
        topics = finder.call(videos=videos)
        folder_finder = FindTopicFolders()
        folders = []
        for name, _count in topics:
            if name == "(ungrouped)":
                continue
            rows = folder_finder.call(videos=videos, topic=name)
            folders.append((name, rows))
        library = SongLibrary(path=self.db_path)
        songs = library.list_all()
        presenter = RenderUiHtml()
        return presenter.call(topics=topics, songs=songs, folders=tuple(folders), message_html=message_html)

    def _answer(self, *, status: int, message_html: str) -> None:
        page = self._page(message_html=message_html)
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
