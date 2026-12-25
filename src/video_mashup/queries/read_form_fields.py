from urllib.parse import parse_qs

_FORM_LIMIT = 4096


class ReadFormFields:
    def call(self, *, headers, stream) -> dict[str, str] | None:
        raw_length = headers.get("Content-Length")
        if raw_length is None:
            return None
        try:
            length = int(raw_length)
        except ValueError:
            return None
        if length < 0 or length > _FORM_LIMIT:
            return None
        raw = stream.read(length)
        try:
            text = raw.decode()
        except UnicodeDecodeError:
            return None
        parsed = parse_qs(text, keep_blank_values=True)
        fields = {}
        for key, values in parsed.items():
            fields[key] = values[0]
        return fields
