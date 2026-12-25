import webbrowser
from http.server import ThreadingHTTPServer

from video_mashup.ui.handlers.ui_request_handler import UiRequestHandler


class ServeUi:
    def call(self, *, db_path: str, open_browser: bool) -> None:
        server = None
        try:
            UiRequestHandler.database = db_path
            server = ThreadingHTTPServer(("127.0.0.1", 0), UiRequestHandler)
            port = server.server_address[1]
            UiRequestHandler.listen_port = port
            address = f"http://127.0.0.1:{port}"
            print(address, flush=True)
            print("Ctrl+C stops it.", flush=True)
            if open_browser is True:
                webbrowser.open(address)
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if server is not None:
                server.server_close()
