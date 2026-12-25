import html
from urllib.parse import urlencode

from video_mashup.presenters.render_page_html import RenderPageHtml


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
        body = (
            f"<p>{text}</p>\n"
            "<form method=\"post\" action=\"/make\">\n"
            f"<input type=\"hidden\" name=\"topic\" value=\"{safe_choice}\">\n"
            f"<input type=\"hidden\" name=\"song\" value=\"{safe_song}\">\n"
            f"<input type=\"hidden\" name=\"orientation\" value=\"{safe_orientation}\">\n"
            "<input type=\"hidden\" name=\"different_dates\" value=\"on\">\n"
            "<input type=\"hidden\" name=\"make_anyway\" value=\"on\">\n"
            "<button type=\"submit\">Make it anyway</button>\n"
            "</form>\n"
            f"<p><a href=\"{cancel_href}\">Cancel</a></p>"
        )
        page = RenderPageHtml()
        return page.call(body=body)
