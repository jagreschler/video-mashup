class NotEnoughContentError(RuntimeError):
    def __init__(self, *, shots, length_seconds: float) -> None:
        self.shots = shots
        self.length_seconds = length_seconds
        super().__init__("There's not enough content for a full video")
