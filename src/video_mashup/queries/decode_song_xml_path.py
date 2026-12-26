from urllib.parse import unquote, urlparse


class DecodeSongXmlPath:
    def call(self, *, url: str) -> str | None:
        parsed = urlparse(url)
        path = unquote(parsed.path)
        if path == "":
            return None
        return path
