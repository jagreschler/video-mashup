from html.parser import HTMLParser

from ui_form_helpers import cancel_href
from video_mashup.presenters.render_warning_html import RenderWarningHtml
from video_mashup.value_objects.make_request import MakeRequest


def test_dates_off_leaves_different_dates_out() -> None:
    request = MakeRequest(
        topic="beach", folder=None, song_name="sunset", orientation="landscape",
        different_dates=False, make_anyway=False,
    )
    body = _warning(request=request, confirm="make_anyway")
    names = _hidden_names(body=body)
    assert "different_dates" not in names
    href = cancel_href(body=body)
    assert "different_dates" not in href
    assert "song=sunset" in href
    assert "orientation=landscape" in href


def test_earlier_confirmation_is_kept_once() -> None:
    request = MakeRequest(
        topic="beach", folder="hike", song_name="sunset", orientation="portrait",
        different_dates=True, make_anyway=True,
    )
    body = _warning(request=request, confirm="make_anyway")
    names = _hidden_names(body=body)
    assert names.count("make_anyway") == 1
    assert "different_dates" in names
    other = _warning(request=request, confirm="make_shorter")
    other_names = _hidden_names(body=other)
    assert other_names.count("make_anyway") == 1
    assert other_names.count("make_shorter") == 1


def _warning(*, request: MakeRequest, confirm: str) -> str:
    renderer = RenderWarningHtml()
    return renderer.call(request=request, message="Not enough content.", button="Make the shorter one", confirm=confirm)


def _hidden_names(*, body: str) -> tuple[str, ...]:
    parser = _HiddenParser()
    parser.feed(body)
    return tuple(parser.names)


class _HiddenParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.names: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "input":
            return
        values = {}
        for name, value in attrs:
            values[name] = value
        if values.get("type") != "hidden":
            return
        field = values.get("name")
        if field is not None:
            self.names.append(field)
