from html.parser import HTMLParser


class _FormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.checked: list[tuple[str, str]] = []
        self.hidden: list[tuple[str, str]] = []
        self.cancel_href: str | None = None
        self._link: str | None = None
        self._text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {}
        for name, value in attrs:
            values[name] = value
        if tag == "input" and "checked" in values:
            field = values.get("name")
            chosen = values.get("value")
            if field is not None and chosen is not None:
                self.checked.append((field, chosen))
        if tag == "input" and values.get("type") == "hidden":
            field = values.get("name")
            chosen = values.get("value")
            if field is not None and chosen is not None:
                self.hidden.append((field, chosen))
        if tag == "a":
            href = values.get("href")
            self._link = href
            self._text = ""

    def handle_data(self, data: str) -> None:
        if self._link is not None:
            self._text = self._text + data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._text == "Cancel":
            self.cancel_href = self._link
        if tag == "a":
            self._link = None
            self._text = ""


def checked_inputs(*, body: str) -> tuple[tuple[str, str], ...]:
    parser = _FormParser()
    parser.feed(body)
    return tuple(parser.checked)


def cancel_href(*, body: str) -> str:
    parser = _FormParser()
    parser.feed(body)
    href = parser.cancel_href
    if href is None:
        raise AssertionError("Cancel link is missing")
    return href


def hidden_fields(*, body: str) -> dict[str, str]:
    parser = _FormParser()
    parser.feed(body)
    fields = {}
    for name, value in parser.hidden:
        fields[name] = value
    return fields


def hidden_names(*, body: str) -> tuple[str, ...]:
    parser = _FormParser()
    parser.feed(body)
    names = []
    for name, _value in parser.hidden:
        names.append(name)
    return tuple(names)
