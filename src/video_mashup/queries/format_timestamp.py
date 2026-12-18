class FormatTimestamp:
    def call(self, *, time: float) -> str:
        minutes = int(time // 60)
        seconds = time - (minutes * 60)
        whole_seconds = int(seconds)
        hundredths = int(round((seconds - whole_seconds) * 100))
        if hundredths == 100:
            whole_seconds = whole_seconds + 1
            hundredths = 0
        if whole_seconds == 60:
            minutes = minutes + 1
            whole_seconds = 0
        return f"{minutes}:{whole_seconds:02d}.{hundredths:02d}"
