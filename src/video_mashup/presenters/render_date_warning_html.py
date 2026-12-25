from video_mashup.presenters.render_warning_html import RenderWarningHtml
from video_mashup.value_objects.make_request import MakeRequest


class RenderDateWarningHtml:
    def call(self, *, request: MakeRequest) -> str:
        name = request.topic
        if request.folder is not None:
            name = request.folder
        message = (
            f"All the {request.orientation} videos in {name} have the same date, "
            "so Different dates won't do anything."
        )
        warning = RenderWarningHtml()
        return warning.call(
            request=request, message=message, button="Make it anyway", confirm="make_anyway",
        )
