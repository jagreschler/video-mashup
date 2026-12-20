class FindVideoOrientation:
    def call(self, *, width: int | None, height: int | None) -> str | None:
        if width is None or height is None:
            return None
        if width <= 0 or height <= 0:
            return None
        if width > height:
            return "landscape"
        if height > width:
            return "portrait"
        return "square"
