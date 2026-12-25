import functools
import webbrowser
from http.server import ThreadingHTTPServer

from video_mashup.handlers.ui_request_handler import UiRequestHandler


class ServeUi:
    def call(self, *, db_path: str, open_browser: bool) -> None:
        handler = functools.partial(UiRequestHandler, db_path=db_path)
        try:
            with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                address_info = server.server_address
                port = address_info[1]
                address = f"http://127.0.0.1:{port}"
                print(address, flush=True)
                print("Ctrl+C stops it.", flush=True)
                if open_browser is True:
                    webbrowser.open(address)
                server.serve_forever()
        except KeyboardInterrupt:
            pass
