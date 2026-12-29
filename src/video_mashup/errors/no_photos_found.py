class NoPhotosFound(ValueError):
    def __init__(self) -> None:
        super().__init__("No photos found in the given folders")
