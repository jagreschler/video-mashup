import html
from urllib.parse import urlencode

_STYLE = """
body{font-family:sans-serif;background:#111;color:#eee;margin:32px;font-size:22px;line-height:1.6;}
h1{font-weight:600;}
button{font-size:22px;padding:8px 24px;}
a{color:#eee;}
"""


class RenderDateWarningHtml:
    def call(self, *, topic: str, folder: str | None, song: str, orientation: str) -> str:
        name = topic
        if folder is not None:
            name = folder
        safe_name = html.escape(name)
        text = (
            f"All the {html.escape(orientation)} videos in {safe_name} have the same date, "
            "so Different dates won't do anything."
        )
        choice = {"topic": topic}
        if folder is not None:
            choice["folder"] = folder
        encoded = urlencode(choice)
        safe_choice = html.escape(encoded, quote=True)
        safe_song = html.escape(song, quote=True)
        safe_orientation = html.escape(orientation, quote=True)
        cancel_query = urlencode({"song": song, "orientation": orientation, "different_dates": "on"})
        cancel_href = html.escape("/?" + cancel_query, quote=True)
        return (
            "<!DOCTYPE html>\n<html>\n<head>\n"
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            "<title>Video mash-up</title>\n"
            f"<style>{_STYLE}</style>\n</head>\n<body>\n"
            "<h1>Mash-up</h1>\n"
            f"<p>{text}</p>\n"
            "<form method=\"post\" action=\"/make\">\n"
            f"<input type=\"hidden\" name=\"topic\" value=\"{safe_choice}\">\n"
            f"<input type=\"hidden\" name=\"song\" value=\"{safe_song}\">\n"
            f"<input type=\"hidden\" name=\"orientation\" value=\"{safe_orientation}\">\n"
            "<input type=\"hidden\" name=\"different_dates\" value=\"on\">\n"
            "<input type=\"hidden\" name=\"make_anyway\" value=\"on\">\n"
            "<button type=\"submit\">Make it anyway</button>\n"
            "</form>\n"
            f"<p><a href=\"{cancel_href}\">Cancel</a></p>\n"
            "</body>\n</html>\n"
        )
