import html
from urllib.parse import urlencode

from video_mashup.presenters.render_page_html import RenderPageHtml
from video_mashup.value_objects.make_request import MakeRequest


class RenderWarningHtml:
    def call(self, *, request: MakeRequest, message: str, button: str, confirm: str) -> str:
        safe_message = html.escape(message, quote=False)
        safe_button = html.escape(button)
        choice = {"topic": request.topic}
        if request.folder is not None:
            choice["folder"] = request.folder
        encoded = urlencode(choice)
        safe_choice = html.escape(encoded, quote=True)
        safe_song = html.escape(request.song_name, quote=True)
        safe_orientation = html.escape(request.orientation, quote=True)
        dates_field = ""
        if request.different_dates is True:
            dates_field = "<input type=\"hidden\" name=\"different_dates\" value=\"on\">\n"
        confirm_fields = self._confirm_fields(request=request, confirm=confirm)
        cancel_href = self._cancel_href(request=request)
        body = (
            f"<p>{safe_message}</p>\n"
            "<form method=\"post\" action=\"/make\">\n"
            f"<input type=\"hidden\" name=\"topic\" value=\"{safe_choice}\">\n"
            f"<input type=\"hidden\" name=\"song\" value=\"{safe_song}\">\n"
            f"<input type=\"hidden\" name=\"orientation\" value=\"{safe_orientation}\">\n"
            f"{dates_field}"
            f"{confirm_fields}"
            f"<button type=\"submit\">{safe_button}</button>\n"
            "</form>\n"
            f"<p><a href=\"{cancel_href}\">Cancel</a></p>"
        )
        page = RenderPageHtml()
        return page.call(body=body)

    def _confirm_fields(self, *, request: MakeRequest, confirm: str) -> str:
        names = []
        if request.make_anyway is True:
            names.append("make_anyway")
        if confirm not in names:
            names.append(confirm)
        fields = ""
        for name in names:
            safe_name = html.escape(name, quote=True)
            fields = fields + f"<input type=\"hidden\" name=\"{safe_name}\" value=\"on\">\n"
        return fields

    def _cancel_href(self, *, request: MakeRequest) -> str:
        query = {"song": request.song_name, "orientation": request.orientation}
        if request.different_dates is True:
            query["different_dates"] = "on"
        encoded = urlencode(query)
        return html.escape("/?" + encoded, quote=True)
