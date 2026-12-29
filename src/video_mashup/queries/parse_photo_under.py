class ParsePhotoUnder:
    def call(self, *, text: str) -> float | None:
        stripped = text.strip()
        if stripped == "":
            return None
        try:
            value = float(stripped)
        except ValueError:
            return None
        if value <= 0:
            return None
        return value
