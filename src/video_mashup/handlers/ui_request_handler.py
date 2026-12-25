from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse

from video_mashup.presenters.render_ui_html import RenderUiHtml
from video_mashup.queries.find_groups import FindGroups
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.song_library import SongLibrary


class UiRequestHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, db_path: str, **kwargs) -> None:
        self.db_path = db_path
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:
        host = self.headers.get("Host")
        address_info = self.server.server_address
        port = address_info[1]
        local_host = f"127.0.0.1:{port}"
        named_host = f"localhost:{port}"
        if host != local_host and host != named_host:
            self._send(status=403, body="Forbidden")
            return
        parsed = urlparse(self.path)
        if parsed.path != "/":
            self._send(status=404, body="Not found")
            return
        page = self._page()
        self._send(status=200, body=page)

    def log_message(self, format: str, *args) -> None:
        return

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

    def _send(self, *, status: int, body: str) -> None:
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
