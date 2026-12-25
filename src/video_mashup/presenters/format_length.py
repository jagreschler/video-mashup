class FormatLength:
    def call(self, *, seconds: float) -> str:
        whole = int(seconds)
        minutes = whole // 60
        rest = whole % 60
        return f"{minutes}:{rest:02d}"
