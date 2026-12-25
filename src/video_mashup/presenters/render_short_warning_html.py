from video_mashup.presenters.format_length import FormatLength
from video_mashup.presenters.render_warning_html import RenderWarningHtml
from video_mashup.value_objects.make_request import MakeRequest


class RenderShortWarningHtml:
    def call(self, *, request: MakeRequest, length_seconds: float) -> str:
        formatter = FormatLength()
        length = formatter.call(seconds=length_seconds)
        message = f"There's not enough content for a full video. The shorter one would be {length}."
        warning = RenderWarningHtml()
        return warning.call(
            request=request, message=message, button="Make the shorter one", confirm="make_shorter",
        )
