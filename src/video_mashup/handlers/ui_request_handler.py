import html
import sqlite3
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from video_mashup.commands.make_mashup import MakeMashup
from video_mashup.presenters.render_date_warning_html import RenderDateWarningHtml
from video_mashup.presenters.render_make_result_html import RenderMakeResultHtml
from video_mashup.presenters.render_ui_html import RenderUiHtml
from video_mashup.queries.find_groups import FindGroups
from video_mashup.queries.find_video_folders import FindVideoFolders
from video_mashup.queries.needs_date_warning import NeedsDateWarning
from video_mashup.queries.read_form_choices import ReadFormChoices
from video_mashup.queries.read_make_request import ReadMakeRequest
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.form_choices import FormChoices
from video_mashup.value_objects.make_request import MakeRequest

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
        choices = FormChoices()
        if parsed.path == "/":
            reader = ReadFormChoices()
            choices = reader.call(query=parsed.query)
        self._send(status=200, body=self._page(choices=choices))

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
        try:
            reader = ReadMakeRequest()
            request = reader.call(fields=fields)
            warning = self._warning(request=request)
            if warning is not None:
                self._send(status=200, body=warning)
                return
            maker = MakeMashup()
            made = maker.call(
                db_path=self.db_path, output_folder=".", topic=request.topic, song_name=request.song_name,
                orientation=request.orientation, folder=request.folder, different_dates=request.different_dates,
            )
        except (RuntimeError, OSError, ValueError, sqlite3.Error) as error:
            safe_error = html.escape(str(error))
            self._answer(status=400, message_html=f"<p>{safe_error}</p>")
            return
        presenter = RenderMakeResultHtml()
        message = presenter.call(
            song=request.song_name, clip_count=made.shot_count, length_seconds=made.duration_seconds,
            xml_path=made.output_path,
        )
        self._answer(status=200, message_html=message)

    def log_message(self, format: str, *args) -> None:
        return

    def _allowed(self, *, header: str, prefix: str) -> bool:
        value = self.headers.get(header)
        port = self.server.server_address[1]
        return value == f"{prefix}127.0.0.1:{port}" or value == f"{prefix}localhost:{port}"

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

    def _warning(self, *, request: MakeRequest) -> str | None:
        if request.different_dates is False or request.make_anyway is True:
            return None
        checker = NeedsDateWarning()
        needed = checker.call(
            db_path=self.db_path, topic=request.topic, folder=request.folder, orientation=request.orientation,
        )
        if needed is False:
            return None
        presenter = RenderDateWarningHtml()
        return presenter.call(
            topic=request.topic, folder=request.folder, song=request.song_name, orientation=request.orientation,
        )

    def _page(self, *, message_html: str | None = None, choices: FormChoices | None = None) -> str:
        store = FingerprintStore(path=self.db_path)
        with store:
            videos = store.list_videos()
        finder = FindGroups()
        topics = finder.call(videos=videos)
        folder_finder = FindVideoFolders()
        folders = folder_finder.call(videos=videos)
        library = SongLibrary(path=self.db_path)
        songs = library.list_all()
        presenter = RenderUiHtml()
        return presenter.call(topics=topics, songs=songs, folders=folders, message_html=message_html, choices=choices)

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
